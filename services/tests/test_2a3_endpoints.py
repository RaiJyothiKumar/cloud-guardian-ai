"""
services/tests/test_2a3_endpoints.py
Unit tests for Task 2A.3:
- discovery_service.lambda_handler & universal_advisor_service.lambda_handler
- Deep Integrity Scan (M.7) 1-hour cooldown (429 retryAfter) + status progression
- Emergency Response (M.9) approval queue filing
- Audit Trail Export (A.10) CSV & JSON export with date filtering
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
import discovery_service
import universal_advisor_service
from shared.aws_clients import JWT_SECRET
from security_service_lambda import lambda_function as sec_mod
from audit_service_code import lambda_function as audit_mod


class FakeMemTable:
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
        return {"Items": [dict(v) for v in self.rows.values()]}

    def update_item(self, Key, **kwargs):
        k = self._k(Key)
        item = self.rows.get(k, dict(Key))
        vals = kwargs.get("ExpressionAttributeValues") or {}
        if ":st" in vals:
            item["status"] = vals[":st"]
        if ":p" in vals:
            item["progress"] = vals[":p"]
        if ":fc" in vals:
            item["findingsCount"] = vals[":fc"]
        if ":inc" in vals:
            item["requestCount"] = item.get("requestCount", 0) + vals[":inc"]
        self.rows[k] = item
        return {"Attributes": dict(item)}


def _token(email, tid, role):
    return jwt.encode({"email": email, "tenantId": tid, "role": role}, JWT_SECRET, algorithm="HS256")


def _event(method, path, token, body=None, query=None):
    return {
        "httpMethod": method,
        "path": path,
        "headers": {"Authorization": f"Bearer {token}"},
        "body": json.dumps(body) if body is not None else "",
        "queryStringParameters": query,
        "requestContext": {"identity": {"sourceIp": "127.0.0.1"}},
    }


def _rbac_tables(tid):
    members = FakeMemTable(["tenantId", "userId"])
    tenants = FakeMemTable(["tenantId"])
    rate = FakeMemTable(["tenantMinuteId"])
    tenants.put_item({"tenantId": tid, "plan": "Enterprise"})
    members.put_item({"tenantId": tid, "userId": "eng@acme.test", "role": "ENGINEER"})
    return members, tenants, rate


def test_discovery_and_advisor_lambda_handlers():
    tid = "tenant-2a3"
    members, tenants, rate = _rbac_tables(tid)
    tok = _token("eng@acme.test", tid, "ENGINEER")

    with patch.object(rbac_utils, "members_table", members), \
         patch.object(rbac_utils, "tenants_table", tenants), \
         patch.object(rbac_utils, "rate_limits_table", rate), \
         patch.object(universal_advisor_service, "get_dynamodb_findings_table", return_value=None):

        res_disc = discovery_service.lambda_handler(_event("GET", "/discovery", tok), {})
        assert res_disc["statusCode"] == 200
        body_disc = json.loads(res_disc["body"])
        assert body_disc["verified"] is True and len(body_disc["value"]) >= 1

        res_adv = universal_advisor_service.lambda_handler(_event("GET", "/advise", tok, query={"pillar": "all"}), {})
        assert res_adv["statusCode"] == 200
        body_adv = json.loads(res_adv["body"])
        assert body_adv["verified"] is True and len(body_adv["value"]) >= 1


def test_deep_scan_cooldown_and_emergency_action():
    tid = "tenant-2a3-scan"
    members, tenants, rate = _rbac_tables(tid)
    scan_jobs = FakeMemTable(["tenantId", "jobId"])
    approvals = FakeMemTable(["tenantId", "approvalId"])
    tok = _token("eng@acme.test", tid, "ENGINEER")

    with patch.object(rbac_utils, "members_table", members), \
         patch.object(rbac_utils, "tenants_table", tenants), \
         patch.object(rbac_utils, "rate_limits_table", rate), \
         patch.object(sec_mod, "scan_jobs_table", scan_jobs), \
         patch.object(sec_mod, "approvals_table", approvals), \
         patch.object(sec_mod, "write_audit_event", return_value="evt-scan"), \
         patch.object(sec_mod, "_evaluate_posture", return_value={"score": 90, "status": "SECURE", "vulnerabilities": [{"type": "X"}], "passed_checks": []}):

        # 1. Trigger scan -> QUEUED
        r1 = sec_mod.lambda_handler(_event("POST", "/security/scan", tok), {})
        assert r1["statusCode"] == 200
        job_id = json.loads(r1["body"])["jobId"]

        # 2. Immediate repeat -> 429 cooldown with retryAfter
        r_cd = sec_mod.lambda_handler(_event("POST", "/security/scan", tok), {})
        assert r_cd["statusCode"] == 429
        assert json.loads(r_cd["body"])["retryAfter"] > 0

        # 3. Poll job -> RUNNING -> COMPLETE
        p1 = sec_mod.lambda_handler(_event("GET", f"/security/scan/{job_id}", tok), {})
        assert json.loads(p1["body"])["status"] == "RUNNING"
        p2 = sec_mod.lambda_handler(_event("GET", f"/security/scan/{job_id}", tok), {})
        p2_body = json.loads(p2["body"])
        assert p2_body["status"] == "COMPLETE" and p2_body["findingsCount"] == 1

        # 4. Emergency action -> creates PENDING item in cg_approvals
        emg = sec_mod.lambda_handler(
            _event("POST", "/emergency/action", tok, {"action": "DISABLE_IAM_KEY", "resourceId": "AKIA_TEST"}), {}
        )
        assert emg["statusCode"] == 201
        app_id = json.loads(emg["body"])["approvalId"]
        assert approvals.get_item({"tenantId": tid, "approvalId": app_id})["Item"]["action"] == "EMERGENCY_ACTION"


def test_audit_csv_and_json_export():
    tid = "tenant-2a3-audit"
    members, tenants, rate = _rbac_tables(tid)
    audit_tbl = FakeMemTable(["tenantId", "timestamp"])
    audit_tbl.put_item(
        {
            "tenantId": tid,
            "timestamp": "2026-12-10T12:00:00Z",
            "eventId": "e1",
            "user": "eng@acme.test",
            "eventType": "LOGIN",
            "resourceType": "AUTH",
            "resourceId": "sess-1",
            "sourceIP": "127.0.0.1",
            "region": "us-east-1",
            "result": "SUCCESS",
            "risk": "LOW",
        }
    )
    tok = _token("eng@acme.test", tid, "ENGINEER")

    with patch.object(rbac_utils, "members_table", members), \
         patch.object(rbac_utils, "tenants_table", tenants), \
         patch.object(rbac_utils, "rate_limits_table", rate), \
         patch.object(audit_mod, "audit_table", audit_tbl):

        csv_res = audit_mod.lambda_handler(_event("GET", "/audit/export", tok, query={"format": "csv"}), {})
        assert csv_res["statusCode"] == 200
        assert "text/csv" in csv_res["headers"]["Content-Type"]
        assert "LOGIN" in csv_res["body"]

        json_res = audit_mod.lambda_handler(
            _event("GET", "/audit", tok, query={"export": "true", "format": "json", "from": "2026-12-11"}), {}
        )
        assert json_res["statusCode"] == 200
        assert len(json.loads(json_res["body"])["events"]) == 0
