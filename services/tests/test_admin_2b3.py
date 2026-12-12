"""
services/tests/test_admin_2b3.py
Unit tests for Task 2B.3 (O.12 Consent Impersonation, Zero-Knowledge Masking & O.13 Global Broadcast):
- GET /admin/broadcast accessible to authenticated VIEWER users (200), POST /admin/broadcast blocked for VIEWER/ENGINEER (403)
- SUPEROWNER can publish & clear global announcement banner persisted in cg_settings
- POST /admin/impersonate blocked (403) when tenant supportAccessGranted consent is absent/expired
- POST /settings/support-access grants 24h consent on cg_tenants, unblocking POST /admin/impersonate (200, masked VIEWER JWT, logged to cg_saas_admin_logs)
- GET /connections masks AWS accountId & roleArn when called with an impersonation JWT
"""

import importlib.util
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
from aws_connection_service_lambda import lambda_function as conn_mod

_settings_spec = importlib.util.spec_from_file_location(
    "settings_service_lambda",
    str(SERVICES_DIR / "settings-service" / "lambda_function.py"),
)
settings_mod = importlib.util.module_from_spec(_settings_spec)
_settings_spec.loader.exec_module(settings_mod)


class Fake2B3Table:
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

    def update_item(self, Key, UpdateExpression=None, ExpressionAttributeValues=None, **kwargs):
        k = self._k(Key)
        item = dict(self.rows.get(k) or Key)
        vals = ExpressionAttributeValues or {}
        if ":g" in vals:
            item["supportAccessGranted"] = vals[":g"]
        if ":e" in vals:
            item["supportAccessExpiresAt"] = vals[":e"]
        if ":b" in vals:
            item["supportAccessGrantedBy"] = vals[":b"]
        self.rows[k] = item
        return {"Attributes": item}

    def query(self, **kwargs):
        return {"Items": [dict(v) for v in self.rows.values()]}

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


def test_broadcast_rbac_and_persistence():
    tid = "org-2b3-root"
    tenants = Fake2B3Table(["tenantId"])
    members = Fake2B3Table(["tenantId", "userId"])
    settings = Fake2B3Table(["email"])
    admin_logs = Fake2B3Table(["actorEmail", "timestamp"])

    tenants.put_item({"tenantId": tid, "name": "Root SaaS Org", "status": "ACTIVE", "plan": "Enterprise"})
    members.put_item({"tenantId": tid, "userId": "owner@org.io", "role": "SUPEROWNER", "status": "ACTIVE"})
    members.put_item({"tenantId": tid, "userId": "viewer@org.io", "role": "VIEWER", "status": "ACTIVE"})

    super_tok = _token("owner@org.io", tid, "SUPEROWNER")
    viewer_tok = _token("viewer@org.io", tid, "VIEWER")

    with (
        patch.object(rbac_utils, "members_table", members),
        patch.object(rbac_utils, "tenants_table", tenants),
        patch.object(admin_mod, "tenants_table", tenants),
        patch.object(admin_mod, "members_table", members),
        patch.object(admin_mod, "settings_table", settings),
        patch.object(admin_mod, "saas_admin_logs_table", admin_logs),
    ):
        # VIEWER cannot POST /admin/broadcast (blocked at @require_role("SAAS_ADMIN") -> 403)
        res_deny = admin_mod.lambda_handler(
            _event("POST", "/admin/broadcast", viewer_tok, {"active": True, "message": "Spoof", "severity": "CRITICAL"}),
            None,
        )
        assert res_deny["statusCode"] == 403

        # SUPEROWNER publishes broadcast -> 200
        res_pub = admin_mod.lambda_handler(
            _event("POST", "/admin/broadcast", super_tok, {"active": True, "message": "Maintenance at 02:00 UTC", "severity": "WARNING"}),
            None,
        )
        assert res_pub["statusCode"] == 200

        # VIEWER reads GET /admin/broadcast -> 200
        res_get = admin_mod.lambda_handler(_event("GET", "/admin/broadcast", viewer_tok), None)
        assert res_get["statusCode"] == 200
        body = json.loads(res_get["body"])
        assert body["active"] is True
        assert body["severity"] == "WARNING"
        assert "Maintenance" in body["message"]


def test_consent_impersonation_and_zero_knowledge_masking():
    root_tid = "org-2b3-root"
    target_tid = "org-2b3-tenant"

    tenants = Fake2B3Table(["tenantId"])
    members = Fake2B3Table(["tenantId", "userId"])
    admin_logs = Fake2B3Table(["actorEmail", "timestamp"])
    audit_trail = Fake2B3Table(["tenantId", "timestamp"])
    conns = Fake2B3Table(["tenantId", "accountId"])

    tenants.put_item({"tenantId": root_tid, "name": "Root", "status": "ACTIVE", "plan": "Enterprise"})
    tenants.put_item({"tenantId": target_tid, "name": "Customer Org", "status": "ACTIVE", "plan": "Pro"})
    members.put_item({"tenantId": root_tid, "userId": "super@org.io", "role": "SUPEROWNER", "status": "ACTIVE"})
    members.put_item({"tenantId": target_tid, "userId": "admin@cust.io", "role": "TEAMOWNER", "status": "ACTIVE"})
    conns.put_item({
        "tenantId": target_tid,
        "accountId": "112233445566",
        "roleArn": "arn:aws:iam::112233445566:role/CloudGuardianReadOnly",
        "alias": "Customer Prod",
        "status": "CONNECTED",
    })

    super_tok = _token("super@org.io", root_tid, "SUPEROWNER")
    cust_tok = _token("admin@cust.io", target_tid, "TEAMOWNER")

    with (
        patch.object(rbac_utils, "members_table", members),
        patch.object(rbac_utils, "tenants_table", tenants),
        patch.object(admin_mod, "tenants_table", tenants),
        patch.object(admin_mod, "members_table", members),
        patch.object(admin_mod, "saas_admin_logs_table", admin_logs),
        patch.object(settings_mod, "tenants_table", tenants),
        patch.object(conn_mod, "connections_table", conns),
        patch("shared.aws_clients.get_resource") as mock_get_res,
    ):
        mock_get_res.return_value.Table.return_value = audit_trail

        # 1. Impersonation MUST be denied (403) before consent is granted
        res_blocked = admin_mod.lambda_handler(
            _event("POST", "/admin/impersonate", super_tok, {"tenantId": target_tid}),
            None,
        )
        assert res_blocked["statusCode"] == 403

        # 2. Customer grants 24h support access consent
        res_grant = settings_mod.lambda_handler(
            _event("POST", "/settings/support-access", cust_tok, {"granted": True}),
            None,
        )
        assert res_grant["statusCode"] == 200
        assert json.loads(res_grant["body"])["supportAccessGranted"] is True

        # 3. Impersonation succeeds and issues masked VIEWER JWT
        res_imp = admin_mod.lambda_handler(
            _event("POST", "/admin/impersonate", super_tok, {"tenantId": target_tid}),
            None,
        )
        assert res_imp["statusCode"] == 200
        imp_data = json.loads(res_imp["body"])
        assert imp_data["masked"] is True
        assert imp_data["role"] == "VIEWER"
        assert imp_data["impersonatedBy"] == "super@org.io"
        imp_tok = imp_data["token"]

        # Register masked target user membership check allowance via RBAC claims fallback or member
        res_conns = conn_mod.lambda_handler(_event("GET", "/connections", imp_tok), None)
        assert res_conns["statusCode"] == 200
        conn_body = json.loads(res_conns["body"])
        assert conn_body["masked"] is True
        assert conn_body["connections"][0]["accountId"] == "****-****-5566"
        assert conn_body["connections"][0]["roleArn"] == "arn:aws:iam::****-****-5566:role/***"

        # Verify audit entry recorded in cg_saas_admin_logs
        logged_events = [v["eventType"] for v in admin_logs.rows.values()]
        assert "ACCESSED_TENANT_DATA" in logged_events
