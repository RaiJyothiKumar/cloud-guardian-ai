"""
services/tests/test_admin_2b1.py
Unit tests for Task 2B.1:
- B.8 Hierarchical tenants, quota overrides, and 1-click plan switching
- O.1-O.2 Platform health telemetry
- O.14 Tenant Kill Switch (SUSPENDED -> 403 Account Suspended, ACTIVE -> restored)
- cg_saas_admin_logs immutable audit emission with 90-day TTL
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
from shared.aws_clients import JWT_SECRET
from admin_service_code import lambda_function as admin_mod


class FakeAdminTable:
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

    def scan(self, **kwargs):
        return {"Items": [dict(v) for v in self.rows.values()]}

    def delete_item(self, Key):
        self.rows.pop(self._k(Key), None)

    def update_item(self, Key, UpdateExpression=None, ExpressionAttributeNames=None, ExpressionAttributeValues=None, **kwargs):
        k = self._k(Key)
        item = self.rows.get(k, dict(Key))
        vals = ExpressionAttributeValues or {}
        if ":q" in vals:
            item["quotas"] = vals[":q"]
        if ":p" in vals:
            item["plan"] = vals[":p"]
        if ":st" in vals:
            item["status"] = vals[":st"]
        if ":zero" in vals:
            item.setdefault("usage", {})["sessions"] = 0
        if ":inc" in vals:
            item["requestCount"] = item.get("requestCount", 0) + vals[":inc"]
        self.rows[k] = item
        return {"Attributes": dict(item)}


def _token(email, tid, role):
    return jwt.encode({"email": email, "tenantId": tid, "role": role}, JWT_SECRET, algorithm="HS256")


def _event(method, path, token, body=None):
    return {
        "httpMethod": method,
        "path": path,
        "headers": {"Authorization": f"Bearer {token}"},
        "body": json.dumps(body) if body is not None else "",
        "requestContext": {"identity": {"sourceIp": "127.0.0.1"}},
    }


def test_b8_command_center_and_kill_switch():
    tenants = FakeAdminTable(["tenantId"])
    members = FakeAdminTable(["tenantId", "userId"])
    users = FakeAdminTable(["email"])
    alerts = FakeAdminTable(["email", "timestamp"])
    sessions = FakeAdminTable(["sessionId"])
    conns = FakeAdminTable(["tenantId", "accountId"])
    admin_logs = FakeAdminTable(["actorEmail", "timestamp"])
    rate = FakeAdminTable(["tenantMinuteId"])

    tenants.put_item({"tenantId": "org-root", "name": "Root SaaS", "plan": "Enterprise", "status": "ACTIVE"})
    tenants.put_item({"tenantId": "org-cust", "name": "Acme Corp", "plan": "Free", "status": "ACTIVE"})
    members.put_item({"tenantId": "org-root", "userId": "super@cg.test", "role": "SUPEROWNER"})
    members.put_item({"tenantId": "org-cust", "userId": "alice@acme.test", "role": "ADMIN"})
    users.put_item({"email": "super@cg.test", "role": "SUPEROWNER", "mfaEnabled": True})
    users.put_item({"email": "alice@acme.test", "role": "ADMIN", "mfaEnabled": False})
    sessions.put_item({"sessionId": "sess-acme-1", "tenantId": "org-cust", "userId": "alice@acme.test"})

    super_tok = _token("super@cg.test", "org-root", "SUPEROWNER")
    acme_tok = _token("alice@acme.test", "org-cust", "ADMIN")

    with patch.object(rbac_utils, "members_table", members), \
         patch.object(rbac_utils, "tenants_table", tenants), \
         patch.object(rbac_utils, "rate_limits_table", rate), \
         patch.object(admin_mod, "tenants_table", tenants), \
         patch.object(admin_mod, "members_table", members), \
         patch.object(admin_mod, "users_table", users), \
         patch.object(admin_mod, "alerts_table", alerts), \
         patch.object(admin_mod, "sessions_table", sessions), \
         patch.object(admin_mod, "connections_table", conns), \
         patch.object(admin_mod, "saas_admin_logs_table", admin_logs), \
         patch.object(admin_mod, "write_audit_event", return_value="evt-2b1"):

        # 1. Platform health + hierarchical tenants
        r_health = admin_mod.lambda_handler(_event("GET", "/admin/platform-health", super_tok), {})
        assert r_health["statusCode"] == 200
        assert json.loads(r_health["body"])["tenantIsolationStatus"] == "PASSED"

        r_tenants = admin_mod.lambda_handler(_event("GET", "/admin/tenants", super_tok), {})
        assert r_tenants["statusCode"] == 200
        t_list = json.loads(r_tenants["body"])["tenants"]
        acme_row = next(t for t in t_list if t["tenantId"] == "org-cust")
        assert len(acme_row["users"]) == 1 and acme_row["users"][0]["email"] == "alice@acme.test"

        # 2. Plan upgrade + Quota override
        r_plan = admin_mod.lambda_handler(_event("POST", "/admin/tenant-plan", super_tok, {"tenantId": "org-cust", "plan": "Pro"}), {})
        assert r_plan["statusCode"] == 200 and json.loads(r_plan["body"])["plan"] == "Pro"

        r_quota = admin_mod.lambda_handler(
            _event("POST", "/admin/tenant-quota", super_tok, {"tenantId": "org-cust", "quotas": {"maxAlerts": 999}}), {}
        )
        assert r_quota["statusCode"] == 200 and json.loads(r_quota["body"])["quotas"]["maxAlerts"] == 999

        # 3. Non-superowner ADMIN cannot use Kill Switch
        r_deny = admin_mod.lambda_handler(
            _event("POST", "/admin/tenant-status", acme_tok, {"tenantId": "org-cust", "action": "suspend"}), {}
        )
        assert r_deny["statusCode"] == 403

        # 4. SUPEROWNER suspends org-cust -> session revoked & Alice receives 403 Account Suspended
        r_susp = admin_mod.lambda_handler(
            _event("POST", "/admin/tenant-status", super_tok, {"tenantId": "org-cust", "action": "suspend"}), {}
        )
        assert r_susp["statusCode"] == 200 and json.loads(r_susp["body"])["revokedSessions"] == 1
        assert len(sessions.rows) == 0

        r_blocked = admin_mod.lambda_handler(_event("GET", "/admin", acme_tok), {})
        assert r_blocked["statusCode"] == 403
        assert "Suspended" in json.loads(r_blocked["body"])["message"]

        # 5. Reactivate restores Alice's access & audit logs recorded with TTL
        r_act = admin_mod.lambda_handler(
            _event("POST", "/admin/tenant-status", super_tok, {"tenantId": "org-cust", "action": "activate"}), {}
        )
        assert r_act["statusCode"] == 200
        assert admin_mod.lambda_handler(_event("GET", "/admin", acme_tok), {})["statusCode"] == 200
        assert len(admin_logs.rows) >= 5
        assert all("expiresAt" in row for row in admin_logs.rows.values())
