"""
services/tests/test_governance_service.py
Unit tests for Module M.1-M.6 Governance Engine, Policy History & Rollback (Task 2A.2).
"""

import json
import sys
from pathlib import Path
from unittest.mock import patch

import jwt

SERVICES_DIR = Path(__file__).resolve().parents[1]
if str(SERVICES_DIR) not in sys.path:
    sys.path.insert(0, str(SERVICES_DIR))

import rbac_utils
from shared import policy_store
from shared.aws_clients import JWT_SECRET
from governance_service_lambda import lambda_function as gov_mod


class FakeGovTable:
    def __init__(self, key_fields):
        self.key_fields = key_fields
        self.rows = {}

    def _k(self, d):
        return tuple(d[f] for f in self.key_fields)

    def put_item(self, Item):
        self.rows[self._k(Item)] = dict(Item)

    def get_item(self, Key):
        item = self.rows.get(self._k(Key))
        return {"Item": dict(item)} if item else {}

    def query(self, **kwargs):
        items = [dict(v) for v in self.rows.values()]
        items.sort(key=lambda x: x.get("timestamp", ""), reverse=True)
        return {"Items": items}

    def update_item(self, Key, **kwargs):
        k = self._k(Key)
        item = self.rows.get(k, dict(Key))
        vals = kwargs.get("ExpressionAttributeValues") or {}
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


def test_governance_save_history_and_rollback():
    fake_pol = FakeGovTable(["tenantId", "service"])
    fake_hist = FakeGovTable(["tenantId", "timestamp"])
    fake_members = FakeGovTable(["tenantId", "userId"])
    fake_tenants = FakeGovTable(["tenantId"])
    fake_rate = FakeGovTable(["tenantMinuteId"])

    tid = "tenant-gov-2a2"
    fake_tenants.put_item({"tenantId": tid, "plan": "Enterprise"})
    fake_members.put_item({"tenantId": tid, "userId": "viewer@acme.test", "role": "VIEWER"})
    fake_members.put_item({"tenantId": tid, "userId": "admin@acme.test", "role": "ADMIN"})

    viewer_tok = _token("viewer@acme.test", tid, "VIEWER")
    admin_tok = _token("admin@acme.test", tid, "ADMIN")

    with patch.object(rbac_utils, "members_table", fake_members), \
         patch.object(rbac_utils, "tenants_table", fake_tenants), \
         patch.object(rbac_utils, "rate_limits_table", fake_rate), \
         patch.object(policy_store, "_policies_table", return_value=fake_pol), \
         patch.object(policy_store, "_history_table", return_value=fake_hist), \
         patch.object(policy_store, "write_audit_event", return_value="evt-gov"):

        # 1. VIEWER blocked on POST /governance
        res_deny = gov_mod.lambda_handler(_event("POST", "/governance", viewer_tok, {"service": "ec2"}), {})
        assert res_deny["statusCode"] == 403

        # 2. ADMIN saves updated EC2 thresholds & compound rule
        save_res = gov_mod.lambda_handler(
            _event(
                "POST",
                "/governance",
                admin_tok,
                {
                    "service": "ec2",
                    "securityRiskThreshold": 55,
                    "costRiskThreshold": 60,
                    "performanceRiskThreshold": 70,
                    "availabilityRiskThreshold": 90,
                    "automationRules": [{"conditions": [{"metric": "CPU_PERCENT", "operator": "LESS_THAN", "value": 5}], "conditionLogic": "ALL", "action": "SUGGEST_STOP", "automationLevel": 2}],
                    "workingHoursPolicy": {"timezone": "UTC", "peakStart": "08:00", "peakEnd": "18:00", "weekdaysOnly": True},
                },
            ),
            {},
        )
        assert save_res["statusCode"] == 200
        snap_ts = json.loads(save_res["body"])["history"]["timestamp"]

        # 3. History query returns snapshot with timestampService
        hist_res = gov_mod.lambda_handler(_event("GET", "/governance/history", admin_tok, query={"service": "ec2"}), {})
        assert hist_res["statusCode"] == 200
        history_items = json.loads(hist_res["body"])["history"]
        assert len(history_items) == 1
        assert history_items[0]["timestampService"].startswith(snap_ts)

        # 4. Rollback reverts securityRiskThreshold back to baseline 80
        rb_res = gov_mod.lambda_handler(
            _event("POST", "/governance/rollback", admin_tok, query={"service": "ec2", "to": snap_ts}), {}
        )
        assert rb_res["statusCode"] == 200
        assert json.loads(rb_res["body"])["policy"]["securityRiskThreshold"] == 80
