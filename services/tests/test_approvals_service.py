"""
services/tests/test_approvals_service.py
Unit tests for Module M.8 Universal Change Approval Workflow Engine (Task 2A.1).
"""

import datetime
import json
import sys
from pathlib import Path
from unittest.mock import patch

import jwt

SERVICES_DIR = Path(__file__).resolve().parents[1]
if str(SERVICES_DIR) not in sys.path:
    sys.path.insert(0, str(SERVICES_DIR))

import rbac_utils
from shared.aws_clients import JWT_SECRET
from approvals_service_lambda import lambda_function as approvals_mod


class FakeTable:
    def __init__(self, key_fields):
        self.key_fields = key_fields
        self.rows = {}

    def _k(self, key_dict):
        return tuple(key_dict[f] for f in self.key_fields)

    def put_item(self, Item):
        self.rows[self._k(Item)] = dict(Item)

    def get_item(self, Key):
        item = self.rows.get(self._k(Key))
        return {"Item": dict(item)} if item else {}

    def query(self, **kwargs):
        return {"Items": [dict(v) for v in self.rows.values()]}

    def update_item(self, Key, UpdateExpression=None, ExpressionAttributeNames=None, ExpressionAttributeValues=None, **kwargs):
        k = self._k(Key)
        item = self.rows.get(k, dict(Key))
        vals = ExpressionAttributeValues or {}
        if ":st" in vals:
            item["status"] = vals[":st"]
        if ":expired" in vals:
            item["status"] = vals[":expired"]
        if ":apps" in vals:
            item["approvals"] = vals[":apps"]
        if ":ts" in vals:
            item["updatedAt"] = vals[":ts"]
        if ":exec_ts" in vals:
            item["executedAt"] = vals[":exec_ts"]
        if ":inc" in vals:
            item["requestCount"] = item.get("requestCount", 0) + vals[":inc"]
        self.rows[k] = item
        return {"Attributes": dict(item)}


def _token(email, tenant_id, role):
    return jwt.encode({"email": email, "tenantId": tenant_id, "role": role}, JWT_SECRET, algorithm="HS256")


def _event(method, path, token, body=None, query=None):
    return {
        "httpMethod": method,
        "path": path,
        "headers": {"Authorization": f"Bearer {token}"},
        "body": json.dumps(body) if body is not None else "",
        "queryStringParameters": query,
        "requestContext": {"identity": {"sourceIp": "127.0.0.1"}},
    }


def _setup_fakes():
    fake_approvals = FakeTable(["tenantId", "approvalId"])
    fake_members = FakeTable(["tenantId", "userId"])
    fake_tenants = FakeTable(["tenantId"])
    fake_rate = FakeTable(["tenantMinuteId"])

    tenant_id = "tenant-test-2a1"
    fake_tenants.put_item({"tenantId": tenant_id, "plan": "Enterprise"})
    fake_members.put_item({"tenantId": tenant_id, "userId": "viewer@acme.test", "role": "VIEWER"})
    fake_members.put_item({"tenantId": tenant_id, "userId": "eng@acme.test", "role": "ENGINEER"})
    fake_members.put_item({"tenantId": tenant_id, "userId": "admin1@acme.test", "role": "ADMIN"})
    fake_members.put_item({"tenantId": tenant_id, "userId": "admin2@acme.test", "role": "ADMIN"})
    fake_members.put_item({"tenantId": tenant_id, "userId": "owner@acme.test", "role": "SUPEROWNER"})

    return tenant_id, fake_approvals, fake_members, fake_tenants, fake_rate


def test_rbac_visibility_and_self_approval_block():
    tenant_id, fake_approvals, fake_members, fake_tenants, fake_rate = _setup_fakes()
    audit_calls = []

    with patch.object(rbac_utils, "members_table", fake_members), \
         patch.object(rbac_utils, "tenants_table", fake_tenants), \
         patch.object(rbac_utils, "rate_limits_table", fake_rate), \
         patch.object(approvals_mod, "approvals_table", fake_approvals), \
         patch.object(approvals_mod, "members_table", fake_members), \
         patch.object(approvals_mod, "write_audit_event", side_effect=lambda **kw: audit_calls.append(kw) or "evt-1"):

        viewer_tok = _token("viewer@acme.test", tenant_id, "VIEWER")
        eng_tok = _token("eng@acme.test", tenant_id, "ENGINEER")
        admin1_tok = _token("admin1@acme.test", tenant_id, "ADMIN")
        admin2_tok = _token("admin2@acme.test", tenant_id, "ADMIN")
        super_tok = _token("owner@acme.test", tenant_id, "SUPEROWNER")

        # 1. VIEWER cannot POST /approvals
        res = approvals_mod.lambda_handler(_event("POST", "/approvals", viewer_tok, {"action": "DELETE_RESOURCE"}), {})
        assert res["statusCode"] == 403

        # 2. ENGINEER creates request -> 201
        res = approvals_mod.lambda_handler(
            _event("POST", "/approvals", eng_tok, {"action": "DELETE_RESOURCE", "actionPayload": {"id": "vol-1"}}), {}
        )
        assert res["statusCode"] == 201
        req_id = json.loads(res["body"])["approvalId"]

        # 3. ADMIN1 creates own request, ADMIN1 self-approve MUST be blocked (403)
        res_self = approvals_mod.lambda_handler(
            _event("POST", "/approvals", admin1_tok, {"action": "CHANGE_POLICY"}), {}
        )
        assert res_self["statusCode"] == 201
        self_id = json.loads(res_self["body"])["approvalId"]

        res_block = approvals_mod.lambda_handler(
            _event("POST", f"/approvals/{self_id}/approve", admin1_tok, {"comment": "self"}), {}
        )
        assert res_block["statusCode"] == 403

        # 4. ENGINEER only sees their own 1 request, ADMIN sees both
        eng_list = json.loads(approvals_mod.lambda_handler(_event("GET", "/approvals", eng_tok), {})["body"])
        assert len(eng_list) == 1 and eng_list[0]["approvalId"] == req_id
        admin_list = json.loads(approvals_mod.lambda_handler(_event("GET", "/approvals", admin1_tok), {})["body"])
        assert len(admin_list) == 2

        # 5. ADMIN2 approves ENGINEER's request -> EXECUTED (200), repeat approve -> 409
        ok_res = approvals_mod.lambda_handler(
            _event("POST", f"/approvals/{req_id}/approve", admin2_tok, {"comment": "LGTM"}), {}
        )
        assert ok_res["statusCode"] == 200
        assert json.loads(ok_res["body"])["status"] == "EXECUTED"

        dup_res = approvals_mod.lambda_handler(
            _event("POST", f"/approvals/{req_id}/reject", admin2_tok, {"comment": "too late"}), {}
        )
        assert dup_res["statusCode"] == 409

        # 6. SUPEROWNER self-approval allowed for bootstrap/emergency flows
        res_super_create = approvals_mod.lambda_handler(
            _event("POST", "/approvals", super_tok, {"action": "EMERGENCY_ACTION"}), {}
        )
        super_req = json.loads(res_super_create["body"])["approvalId"]
        res_super_app = approvals_mod.lambda_handler(
            _event("POST", f"/approvals/{super_req}/approve", super_tok, {"comment": "override"}), {}
        )
        assert res_super_app["statusCode"] == 200

        # 7. Audit events emitted for creates & approvals
        assert len(audit_calls) >= 4


def test_expired_approval_returns_409():
    tenant_id, fake_approvals, fake_members, fake_tenants, fake_rate = _setup_fakes()
    past = (datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(hours=1)).isoformat().replace("+00:00", "Z")
    fake_approvals.put_item(
        {
            "tenantId": tenant_id,
            "approvalId": "REQ-OLD-1",
            "requestId": "REQ-OLD-1",
            "requestedBy": "eng@acme.test",
            "requestedByRole": "ENGINEER",
            "action": "DELETE_RESOURCE",
            "actionPayload": {},
            "status": "PENDING",
            "createdAt": past,
            "expiresAt": past,
        }
    )

    with patch.object(rbac_utils, "members_table", fake_members), \
         patch.object(rbac_utils, "tenants_table", fake_tenants), \
         patch.object(rbac_utils, "rate_limits_table", fake_rate), \
         patch.object(approvals_mod, "approvals_table", fake_approvals), \
         patch.object(approvals_mod, "members_table", fake_members):

        admin2_tok = _token("admin2@acme.test", tenant_id, "ADMIN")
        res = approvals_mod.lambda_handler(
            _event("POST", "/approvals/REQ-OLD-1/approve", admin2_tok, {"comment": "late"}), {}
        )
        assert res["statusCode"] == 409
        assert fake_approvals.rows[(tenant_id, "REQ-OLD-1")]["status"] == "EXPIRED"
