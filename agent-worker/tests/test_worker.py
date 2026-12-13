"""
agent-worker/tests/test_worker.py
End-to-end Stage 4 unit tests covering:
1. Spike detection via IsolationForest
2. Gemini triage + Jira client ADF/remediation ticket creation
3. Safety Floor block on env=prod and RDS resources
4. Safe staging anomaly -> cg_approvals queue -> Admin approve -> cg_audit_trail execution log
"""

import json
import sys
from pathlib import Path
from unittest.mock import patch

import jwt

WORKER_DIR = Path(__file__).resolve().parents[1]
REPO_ROOT = WORKER_DIR.parent
SERVICES_DIR = REPO_ROOT / "services"
for p in (str(WORKER_DIR), str(SERVICES_DIR)):
    if p not in sys.path:
        sys.path.insert(0, p)

import rbac_utils
from shared.aws_clients import JWT_SECRET
from approvals_service_lambda import lambda_function as approvals_mod
import worker as worker_mod


class FakeWorkerTable:
    def __init__(self, key_fields):
        self.key_fields = list(key_fields)
        self.rows = {}

    def _k(self, d):
        return tuple(d[f] for f in self.key_fields)

    def put_item(self, Item):
        self.rows[self._k(Item)] = dict(Item)

    def get_item(self, Key):
        item = self.rows.get(self._k(Key))
        return {"Item": dict(item)} if item else {}

    def update_item(self, Key, UpdateExpression=None, ExpressionAttributeValues=None, **kwargs):
        k = self._k(Key)
        item = dict(self.rows.get(k) or Key)
        vals = ExpressionAttributeValues or {}
        if ":st" in vals:
            item["status"] = vals[":st"]
        if ":apps" in vals:
            item["approvals"] = vals[":apps"]
        if ":ts" in vals:
            item["updatedAt"] = vals[":ts"]
        if ":exec_ts" in vals:
            item["executedAt"] = vals[":exec_ts"]
        self.rows[k] = item
        return {"Attributes": item}

    def query(self, **kwargs):
        return {"Items": [dict(v) for v in self.rows.values()]}


class FakeDynamoResource:
    def __init__(self, table_map):
        self._tables = table_map

    def Table(self, name):
        return self._tables[name]


def test_worker_pipeline_safety_floor_and_approval_audit():
    tid = "tenant-stage4"
    approvals_tbl = FakeWorkerTable(["tenantId", "approvalId"])
    alerts_tbl = FakeWorkerTable(["email", "timestamp"])
    audit_tbl = FakeWorkerTable(["tenantId", "timestamp"])
    members_tbl = FakeWorkerTable(["tenantId", "userId"])
    tenants_tbl = FakeWorkerTable(["tenantId"])

    tenants_tbl.put_item({"tenantId": tid, "status": "ACTIVE"})
    members_tbl.put_item({"tenantId": tid, "userId": "secops@acme.io", "role": "ADMIN", "status": "ACTIVE"})

    ddb_fake = FakeDynamoResource(
        {
            "cg_approvals": approvals_tbl,
            "cg_alerts": alerts_tbl,
            "cg_audit_trail": audit_tbl,
        }
    )

    windows = [
        # Protected prod EC2 -> MUST be blocked by Safety Floor
        {
            "resource_id": "i-prod-primary-01",
            "resource_type": "EC2_INSTANCE",
            "tenantId": tid,
            "tags": {"env": "prod"},
            "cpu": 97.0,
            "network_in": 180.0,
            "error_rate": 12.0,
            "latency_ms": 500.0,
        },
        # Protected RDS -> MUST be blocked by Safety Floor
        {
            "resource_id": "cg-core-rds",
            "resource_type": "RDS_INSTANCE",
            "tenantId": tid,
            "tags": {"env": "staging"},
            "cpu": 95.0,
            "network_in": 160.0,
            "error_rate": 8.0,
            "latency_ms": 420.0,
        },
        # Safe staging EC2 -> MUST triage, create DRY_RUN Jira, and queue approval
        {
            "resource_id": "i-staging-worker-09",
            "resource_type": "EC2_INSTANCE",
            "tenantId": tid,
            "tags": {"env": "staging"},
            "cpu": 96.5,
            "network_in": 210.0,
            "error_rate": 15.0,
            "latency_ms": 680.0,
        },
    ]

    with (
        patch("shared.aws_clients.get_resource", return_value=ddb_fake),
        patch.object(rbac_utils, "tenants_table", tenants_tbl),
        patch.object(rbac_utils, "members_table", members_tbl),
        patch.object(approvals_mod, "approvals_table", approvals_tbl),
        patch.object(approvals_mod, "members_table", members_tbl),
    ):
        outcomes = worker_mod.process_telemetry_batch(windows, dynamodb_resource=ddb_fake)

        assert len(outcomes) == 3
        # Assertions 1-3: spike detected, triage+Jira formed, prod & RDS strictly blocked by Safety Floor
        assert outcomes[0]["status"] == "BLOCKED_BY_SAFETY_FLOOR"
        assert "prod" in outcomes[0]["reason"].lower()
        assert outcomes[1]["status"] == "BLOCKED_BY_SAFETY_FLOOR"
        assert "RDS_INSTANCE" in outcomes[1]["reason"]

        safe_out = outcomes[2]
        assert safe_out["status"] == "QUEUED_FOR_APPROVAL"
        assert safe_out["anomaly"]["is_anomaly"] is True
        assert safe_out["triage"]["terraform_patch"]
        assert safe_out["jira"]["mode"] == "DRY_RUN"

        approval_id = safe_out["approvalId"]
        queued_item = approvals_tbl.get_item({"tenantId": tid, "approvalId": approval_id})["Item"]
        assert queued_item["jiraIssueKey"] == safe_out["jira"]["issueKey"]
        assert queued_item["rootCause"] == safe_out["triage"]["root_cause"]
        assert queued_item["terraformPatch"] == safe_out["triage"]["terraform_patch"]

        # Assertion 4: Admin approves queued item -> transitions to EXECUTED & logs immutable audit record
        admin_tok = jwt.encode({"email": "secops@acme.io", "tenantId": tid, "role": "ADMIN"}, JWT_SECRET, algorithm="HS256")
        res_approve = approvals_mod.lambda_handler(
            {
                "httpMethod": "POST",
                "path": f"/approvals/{approval_id}/approve",
                "headers": {"Authorization": f"Bearer {admin_tok}"},
                "body": json.dumps({"comment": "Verified Terraform fix & Jira ticket"}),
                "requestContext": {"identity": {"sourceIp": "127.0.0.1"}},
            },
            None,
        )
        assert res_approve["statusCode"] == 200
        assert json.loads(res_approve["body"])["status"] == "EXECUTED"

        audit_events = list(audit_tbl.rows.values())
        event_types = [e["eventType"] for e in audit_events]
        assert "AGENT_ACTION_BLOCKED_SAFETY_FLOOR" in event_types
        assert "AGENT_REMEDIATION_QUEUED" in event_types
        assert "APPROVAL_EXECUTED" in event_types
