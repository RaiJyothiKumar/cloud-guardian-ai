"""
services/tests/test_optimization_safety.py
Unit tests for Task 2A.4:
- Production Safety Floor (N.2) hard-coded guardrails (env=prod/production, RDS, DynamoDB, S3, protected=true, customerData)
- control-service /stop Safety Floor integration
- Optimization Engine (N.1, N.3, N.4) Level 1/2/3, compound ALL rules, M.5 working-hours guard, and all 5 extended action targets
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
import safety_floor
from shared import policy_store
from shared.aws_clients import JWT_SECRET
from optimization_engine_lambda import lambda_function as opt_mod


def _load_control_service():
    spec = importlib.util.spec_from_file_location(
        "control_service_mod",
        str(SERVICES_DIR / "control-service" / "lambda_function.py"),
    )
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class FakeTable:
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


def _setup_rbac(tid):
    members = FakeTable(["tenantId", "userId"])
    tenants = FakeTable(["tenantId"])
    rate = FakeTable(["tenantMinuteId"])
    tenants.put_item({"tenantId": tid, "plan": "Enterprise"})
    members.put_item({"tenantId": tid, "userId": "eng@acme.test", "role": "ENGINEER"})
    return members, tenants, rate


def test_safety_floor_blocks_all_protected_classes():
    assert safety_floor.is_safe_for_level3({"resourceId": "i-1", "resourceType": "EC2_INSTANCE", "tags": {"env": "prod"}}) is False
    assert safety_floor.is_safe_for_level3({"resourceId": "i-2", "resourceType": "EC2_INSTANCE", "tags": {"Environment": "production"}}) is False
    assert safety_floor.is_safe_for_level3({"resourceId": "db-1", "resourceType": "RDS_INSTANCE", "tags": {"env": "dev"}}) is False
    assert safety_floor.is_safe_for_level3({"resourceId": "db-2", "resourceType": "RDS_CLUSTER", "tags": {}}) is False
    assert safety_floor.is_safe_for_level3({"resourceId": "tbl-1", "resourceType": "DYNAMODB_TABLE", "tags": {}}) is False
    assert safety_floor.is_safe_for_level3({"resourceId": "bkt-1", "resourceType": "S3_BUCKET", "tags": {}}) is False
    assert safety_floor.is_safe_for_level3({"resourceId": "i-3", "resourceType": "EC2_INSTANCE", "hasCustomerData": True}) is False
    assert safety_floor.is_safe_for_level3({"resourceId": "i-4", "resourceType": "EC2_INSTANCE", "tags": {"protected": "true"}}) is False

    ok, msg = safety_floor.validate_action({"resourceId": "i-5", "resourceType": "EC2_INSTANCE", "tags": {"env": "staging"}}, "EC2_STOP")
    assert ok is True and "permitted" in msg


def test_control_service_blocks_protected_stop():
    ctrl = _load_control_service()
    res = ctrl.lambda_handler(
        {
            "httpMethod": "POST",
            "body": json.dumps({"instanceId": "i-prod-99", "tags": {"env": "production"}}),
        },
        {},
    )
    assert res["statusCode"] == 403
    assert json.loads(res["body"])["blockedBy"] == "SAFETY_FLOOR"


def test_optimization_levels_compound_rules_working_hours_and_targets():
    tid = "tenant-opt-2a4"
    members, tenants, rate = _setup_rbac(tid)
    approvals = FakeTable(["tenantId", "approvalId"])
    alerts = FakeTable(["email", "timestamp"])
    fake_pol = FakeTable(["tenantId", "service"])
    tok = _token("eng@acme.test", tid, "ENGINEER")

    with patch.object(rbac_utils, "members_table", members), \
         patch.object(rbac_utils, "tenants_table", tenants), \
         patch.object(rbac_utils, "rate_limits_table", rate), \
         patch.object(opt_mod, "approvals_table", approvals), \
         patch.object(opt_mod, "alerts_table", alerts), \
         patch.object(policy_store, "_policies_table", return_value=fake_pol), \
         patch.object(opt_mod, "write_audit_event", return_value="evt-opt"), \
         patch.object(opt_mod, "_execute_target_action", side_effect=lambda r, a: {"executed": True, "sdkCall": a, "resourceId": r.get("resourceId")}):

        # 1. Level 1 Observe Only -> alert logged, not executed
        r1 = opt_mod.lambda_handler(
            _event("POST", "/optimize/evaluate", tok, {"automationLevel": "LEVEL_1_NOTIFY", "action": "EC2_STOP", "resource": {"resourceId": "i-dev-1", "resourceType": "EC2_INSTANCE", "tags": {"env": "dev"}}}),
            {},
        )
        b1 = json.loads(r1["body"])
        assert r1["statusCode"] == 200 and b1["status"] == "OBSERVED_ONLY"

        # 2. Level 2 Approval -> creates item in cg_approvals (N.4 Lambda target)
        r2 = opt_mod.lambda_handler(
            _event("POST", "/optimize/evaluate", tok, {"automationLevel": "LEVEL_2_APPROVAL", "action": "LAMBDA_CONCURRENCY_REDUCE", "resource": {"resourceId": "fn-worker", "resourceType": "LAMBDA_FUNCTION", "tags": {"env": "staging"}}}),
            {},
        )
        b2 = json.loads(r2["body"])
        assert b2["status"] == "PENDING_APPROVAL" and b2["queuedCount"] == 1
        assert len(approvals.rows) == 1

        # 3. Level 3 blocked on env=prod AND RDS_INSTANCE
        for bad_res in [
            {"resourceId": "i-prod-1", "resourceType": "EC2_INSTANCE", "tags": {"env": "prod"}},
            {"resourceId": "db-stg-1", "resourceType": "RDS_INSTANCE", "tags": {"env": "staging"}},
        ]:
            r_blk = opt_mod.lambda_handler(
                _event("POST", "/optimize/evaluate", tok, {"automationLevel": "LEVEL_3_AUTO", "action": "RDS_STOP_START", "resource": bad_res}),
                {},
            )
            b_blk = json.loads(r_blk["body"])
            assert b_blk["blocked"] is True and b_blk["status"] == "BLOCKED_BY_SAFETY_FLOOR"

        # 4. Level 3 allowed on safe dev EBS/EIP targets
        for tgt_action, rid, rtype in [
            ("EBS_SNAPSHOT_FLAG", "vol-dev-1", "EBS_VOLUME"),
            ("UNUSED_EIP_FLAG", "eipalloc-1", "ELASTIC_IP"),
        ]:
            r_ok = opt_mod.lambda_handler(
                _event("POST", "/optimize/evaluate", tok, {"automationLevel": "LEVEL_3_AUTO", "action": tgt_action, "resource": {"resourceId": rid, "resourceType": rtype, "tags": {"env": "dev"}}}),
                {},
            )
            b_ok = json.loads(r_ok["body"])
            assert b_ok["executedCount"] == 1 and b_ok["status"] == "EXECUTED"

        # 5. Compound ALL rule fails when one metric doesn't match
        r_comp = opt_mod.lambda_handler(
            _event(
                "POST",
                "/optimize/evaluate",
                tok,
                {
                    "automationLevel": "LEVEL_3_AUTO",
                    "action": "EC2_STOP",
                    "rule": {
                        "conditionLogic": "ALL",
                        "conditions": [
                            {"metric": "CPU_PERCENT", "operator": "LESS_THAN", "value": 5},
                            {"metric": "ACTIVE_CONNECTIONS", "operator": "EQUALS", "value": 0},
                        ],
                    },
                    "resource": {"resourceId": "i-dev-2", "resourceType": "EC2_INSTANCE", "tags": {"env": "dev"}, "metrics": {"CPU_PERCENT": 2, "ACTIVE_CONNECTIONS": 4}},
                },
            ),
            {},
        )
        assert json.loads(r_comp["body"])["status"] == "NO_TRIGGER"

        # 6. M.5 Working-hours window defers Level 2/3 during peak hours (Monday 12:00 UTC)
        r_wh = opt_mod.lambda_handler(
            _event(
                "POST",
                "/optimize/evaluate",
                tok,
                {
                    "automationLevel": "LEVEL_3_AUTO",
                    "action": "EC2_STOP",
                    "nowIso": "2026-12-14T12:00:00Z",
                    "enforceWorkingHours": True,
                    "resource": {"resourceId": "i-dev-3", "resourceType": "EC2_INSTANCE", "tags": {"env": "dev"}},
                },
            ),
            {},
        )
        assert json.loads(r_wh["body"])["status"] == "DEFERRED_WORKING_HOURS"
