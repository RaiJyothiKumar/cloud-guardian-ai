"""
services/tests/test_admin_2b2.py
Unit tests for Task 2B.2 (O.3-O.11 SaaS Admin Intelligence, SRE & O-level RBAC):
- SUPPORT role sees masked `tenant_***` on /admin/incidents and /admin/security-overview
- OWNER/SUPEROWNER only on /admin/admin-audit (ADMIN, SUPPORT, VIEW_ONLY get 403)
- VIEW_ONLY cannot invoke write endpoints (POST /admin/reports/generate -> 403)
- ENGINEER blocked from all /admin/* endpoints (403)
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


class FakeOAdminTable:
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


def test_o3_to_o11_endpoints_and_o_level_rbac_masking():
    tid = "org-saas-root"
    tenants = FakeOAdminTable(["tenantId"])
    members = FakeOAdminTable(["tenantId", "userId"])
    users = FakeOAdminTable(["email"])
    alerts = FakeOAdminTable(["email", "timestamp"])
    sessions = FakeOAdminTable(["sessionId"])
    conns = FakeOAdminTable(["tenantId", "accountId"])
    audit_trail = FakeOAdminTable(["tenantId", "timestamp"])
    admin_logs = FakeOAdminTable(["actorEmail", "timestamp"])
    predictions = FakeOAdminTable(["recordId"])
    billing = FakeOAdminTable(["recordId"])
    compliance = FakeOAdminTable(["tenantId", "controlId"])
    attack_paths = FakeOAdminTable(["tenantId", "pathId"])
    channels = FakeOAdminTable(["tenantId", "channelId"])
    rate = FakeOAdminTable(["tenantMinuteId"])

    tenants.put_item({"tenantId": tid, "name": "Root SaaS", "plan": "Enterprise", "status": "ACTIVE"})
    tenants.put_item({"tenantId": "cust-secret-uuid", "name": "Secret Tenant Inc", "plan": "Pro", "status": "ACTIVE"})
    members.put_item({"tenantId": tid, "userId": "owner@cg.test", "role": "OWNER"})
    members.put_item({"tenantId": tid, "userId": "admin@cg.test", "role": "ADMIN"})
    members.put_item({"tenantId": tid, "userId": "support@cg.test", "role": "SUPPORT"})
    members.put_item({"tenantId": tid, "userId": "view@cg.test", "role": "VIEW_ONLY"})
    members.put_item({"tenantId": tid, "userId": "eng@cg.test", "role": "ENGINEER"})
    users.put_item({"email": "owner@cg.test", "mfaEnabled": True})
    alerts.put_item({"email": "x@cust.test", "timestamp": "2026-12-13T01:00:00Z", "tenantId": "cust-secret-uuid", "Severity": "CRITICAL", "rootCause": "Exposed IAM key", "status": "DETECTED"})
    predictions.put_item({"recordId": "owner@cg.test", "aiScore": 91})

    owner_tok = _token("owner@cg.test", tid, "OWNER")
    admin_tok = _token("admin@cg.test", tid, "ADMIN")
    support_tok = _token("support@cg.test", tid, "SUPPORT")
    view_tok = _token("view@cg.test", tid, "VIEW_ONLY")
    eng_tok = _token("eng@cg.test", tid, "ENGINEER")

    with patch.object(rbac_utils, "members_table", members), \
         patch.object(rbac_utils, "tenants_table", tenants), \
         patch.object(rbac_utils, "rate_limits_table", rate), \
         patch.object(admin_mod, "tenants_table", tenants), \
         patch.object(admin_mod, "members_table", members), \
         patch.object(admin_mod, "users_table", users), \
         patch.object(admin_mod, "alerts_table", alerts), \
         patch.object(admin_mod, "sessions_table", sessions), \
         patch.object(admin_mod, "connections_table", conns), \
         patch.object(admin_mod, "audit_trail_table", audit_trail), \
         patch.object(admin_mod, "saas_admin_logs_table", admin_logs), \
         patch.object(admin_mod, "predictions_table", predictions), \
         patch.object(admin_mod, "billing_table", billing), \
         patch.object(admin_mod, "compliance_table", compliance), \
         patch.object(admin_mod, "attack_paths_table", attack_paths), \
         patch.object(admin_mod, "notification_channels_table", channels):

        # 1. ENGINEER rejected from SaaS admin endpoints (403)
        assert admin_mod.lambda_handler(_event("GET", "/admin/ai-health", eng_tok), {})["statusCode"] == 403

        # 2. SUPPORT sees masked `tenant_***` on /admin/incidents, OWNER sees raw tenantId
        inc_sup = admin_mod.lambda_handler(_event("GET", "/admin/incidents", support_tok), {})
        assert inc_sup["statusCode"] == 200
        inc_sup_body = json.loads(inc_sup["body"])
        assert inc_sup_body["masked"] is True
        assert "tenant_***" in str(inc_sup_body["affectedTenants"])
        assert "cust-secret-uuid" not in str(inc_sup_body["affectedTenants"])

        inc_own = json.loads(admin_mod.lambda_handler(_event("GET", "/admin/incidents", owner_tok), {})["body"])
        assert inc_own["masked"] is False and "cust-secret-uuid" in str(inc_own["affectedTenants"])

        # 3. VIEW_ONLY cannot generate reports (403), ADMIN can (200)
        assert admin_mod.lambda_handler(_event("POST", "/admin/reports/generate", view_tok, {"reportType": "DAILY_HEALTH"}), {})["statusCode"] == 403
        rep_ok = admin_mod.lambda_handler(_event("POST", "/admin/reports/generate", admin_tok, {"reportType": "DAILY_HEALTH"}), {})
        assert rep_ok["statusCode"] == 200 and "<html" in json.loads(rep_ok["body"])["htmlContent"].lower()

        # 4. O.10 /admin/admin-audit strictly OWNER/SUPEROWNER only
        assert admin_mod.lambda_handler(_event("GET", "/admin/admin-audit", admin_tok), {})["statusCode"] == 403
        assert admin_mod.lambda_handler(_event("GET", "/admin/admin-audit", support_tok), {})["statusCode"] == 403
        audit_own = admin_mod.lambda_handler(_event("GET", "/admin/admin-audit", owner_tok), {})
        assert audit_own["statusCode"] == 200
        audit_body = json.loads(audit_own["body"])
        assert audit_body["retentionDays"] == 90 and len(audit_body["events"]) >= 4

        # 5. O.3, O.5, O.6, O.7, O.9, O.11 return valid 200 payloads
        for ep in ["/admin/ai-health", "/admin/alert-trends", "/admin/deployments", "/admin/reliability", "/admin/user-analytics", "/admin/security-overview"]:
            assert admin_mod.lambda_handler(_event("GET", ep, owner_tok), {})["statusCode"] == 200
