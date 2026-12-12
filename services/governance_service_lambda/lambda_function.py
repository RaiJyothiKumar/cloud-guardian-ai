"""
services/governance_service_lambda/lambda_function.py
Module M.1-M.6 — Per-Service Governance Policy Engine, Multi-Condition Rules,
Working Hours Policy, Policy Change History & Rollback.
"""

import json

from rbac_utils import require_role
from shared.aws_clients import DEFAULT_TENANT_ID, json_default
from shared.policy_store import (
    get_policy_history,
    list_tenant_policies,
    rollback_governance_policy,
    save_governance_policy,
)

CORS_HEADERS = {
    "Content-Type": "application/json",
    "Access-Control-Allow-Origin": "*",
    "Access-Control-Allow-Headers": "*",
    "Access-Control-Allow-Methods": "OPTIONS,GET,POST",
}


def _response(code, body):
    return {
        "statusCode": code,
        "headers": dict(CORS_HEADERS),
        "body": json.dumps(body, default=json_default),
    }


def _parse_body(event):
    raw = event.get("body")
    if not raw:
        return {}
    if isinstance(raw, dict):
        return raw
    try:
        return json.loads(raw)
    except Exception:
        return {}


@require_role("VIEWER")
def _handle_get_governance(event, context):
    claims = event.get("requestContext", {}).get("authorizer", {})
    tenant_id = claims.get("tenantId", DEFAULT_TENANT_ID)
    policies = list_tenant_policies(tenant_id)
    return _response(200, {"policies": policies})


@require_role("ADMIN")
def _handle_save_governance(event, context):
    claims = event.get("requestContext", {}).get("authorizer", {})
    tenant_id = claims.get("tenantId", DEFAULT_TENANT_ID)
    email = claims.get("email", "admin")
    source_ip = event.get("requestContext", {}).get("identity", {}).get("sourceIp", "Unknown")

    body = _parse_body(event)
    try:
        policy, history_item = save_governance_policy(tenant_id, body, email, source_ip)
        return _response(200, {"message": "Governance policy saved.", "policy": policy, "history": history_item})
    except ValueError as exc:
        return _response(400, {"message": str(exc), "error": str(exc)})


@require_role("VIEWER")
def _handle_get_history(event, context):
    claims = event.get("requestContext", {}).get("authorizer", {})
    tenant_id = claims.get("tenantId", DEFAULT_TENANT_ID)
    params = event.get("queryStringParameters") or {}
    service = params.get("service")
    history = get_policy_history(tenant_id, service)
    return _response(200, {"history": history})


@require_role("ADMIN")
def _handle_rollback(event, context):
    claims = event.get("requestContext", {}).get("authorizer", {})
    tenant_id = claims.get("tenantId", DEFAULT_TENANT_ID)
    email = claims.get("email", "admin")
    source_ip = event.get("requestContext", {}).get("identity", {}).get("sourceIp", "Unknown")

    params = event.get("queryStringParameters") or {}
    body = _parse_body(event)
    service = params.get("service") or body.get("service")
    target_ts = params.get("to") or body.get("to")

    try:
        restored = rollback_governance_policy(tenant_id, service, target_ts, email, source_ip)
    except ValueError as exc:
        return _response(400, {"message": str(exc), "error": str(exc)})

    if not restored:
        return _response(404, {"message": "Policy snapshot not found", "error": "Policy snapshot not found"})
    return _response(200, {"message": "Governance policy rolled back.", "policy": restored})


def lambda_handler(event, context):
    method = str(event.get("httpMethod", "GET")).upper()
    if method == "OPTIONS":
        return _response(200, {"message": "CORS OK"})

    path = str(event.get("path", event.get("rawPath", "/governance"))).rstrip("/")

    try:
        if path.endswith("/governance/history") and method == "GET":
            return _handle_get_history(event, context)
        if path.endswith("/governance/rollback") and method == "POST":
            return _handle_rollback(event, context)
        if path.endswith("/governance"):
            if method == "GET":
                return _handle_get_governance(event, context)
            if method == "POST":
                return _handle_save_governance(event, context)

        return _response(404, {"message": f"Route {path} not found", "error": f"Route {path} not found"})
    except Exception as exc:
        print(f"[governance_service_lambda] Error: {exc}")
        return _response(500, {"message": "Internal server error", "error": str(exc)})
