"""
services/approvals_service_lambda/lambda_function.py
Module M.8 — Universal Change Approval Workflow Engine.
Handles GET/POST /approvals and POST /approvals/{id}/{approve|reject}
backed by DynamoDB table cg_approvals (PK=tenantId, SK=approvalId).
"""

import datetime
import json
import re
import uuid

from boto3.dynamodb.conditions import Key

from rbac_utils import require_role
from shared.aws_clients import DEFAULT_TENANT_ID, get_resource, json_default, write_audit_event

dynamodb = get_resource("dynamodb")
approvals_table = dynamodb.Table("cg_approvals")
members_table = dynamodb.Table("cg_tenant_members")

CORS_HEADERS = {
    "Content-Type": "application/json",
    "Access-Control-Allow-Origin": "*",
    "Access-Control-Allow-Headers": "*",
    "Access-Control-Allow-Methods": "OPTIONS,GET,POST",
}

ALLOWED_TRANSITIONS = {
    "approve": ("APPROVED", "EXECUTED"),
    "reject": ("REJECTED",),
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


def _now_utc():
    return datetime.datetime.now(datetime.timezone.utc)


def _iso_utc(dt):
    return dt.isoformat().replace("+00:00", "Z")


def _parse_iso(ts):
    if not ts:
        return None
    try:
        cleaned = str(ts).replace("Z", "+00:00")
        parsed = datetime.datetime.fromisoformat(cleaned)
        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=datetime.timezone.utc)
        return parsed
    except Exception:
        return None


def _resolve_caller_role(tenant_id, email, claims):
    try:
        res = members_table.get_item(Key={"tenantId": tenant_id, "userId": email})
        if "Item" in res and res["Item"].get("role"):
            return str(res["Item"]["role"]).upper()
    except Exception:
        pass
    return str(claims.get("role", "VIEWER")).upper()


def _expire_if_needed(item):
    if item.get("status") != "PENDING":
        return item
    exp = _parse_iso(item.get("expiresAt"))
    if exp and _now_utc() > exp:
        try:
            approvals_table.update_item(
                Key={"tenantId": item["tenantId"], "approvalId": item["approvalId"]},
                UpdateExpression="SET #st = :expired",
                ExpressionAttributeNames={"#st": "status"},
                ExpressionAttributeValues={":expired": "EXPIRED"},
            )
        except Exception as exc:
            print(f"[approvals] Failed marking expired: {exc}")
        updated = dict(item)
        updated["status"] = "EXPIRED"
        return updated
    return item


@require_role("VIEWER")
def _handle_get_approvals(event, context):
    claims = event.get("requestContext", {}).get("authorizer", {})
    tenant_id = claims.get("tenantId", DEFAULT_TENANT_ID)
    caller_email = str(claims.get("email", "")).lower().strip()
    caller_role = _resolve_caller_role(tenant_id, caller_email, claims)

    params = event.get("queryStringParameters") or {}
    status_filter = str(params.get("status", "ALL")).upper().strip()

    res = approvals_table.query(KeyConditionExpression=Key("tenantId").eq(tenant_id))
    items = [_expire_if_needed(it) for it in res.get("Items", [])]

    # Normalize requestId/approvalId parity for UI and API consumers
    for it in items:
        it.setdefault("requestId", it.get("approvalId"))
        it.setdefault("approvalId", it.get("requestId"))
        it.setdefault("approvals", [])

    # ENGINEER and VIEWER only see their own submitted requests
    if caller_role in ("VIEWER", "ENGINEER"):
        items = [it for it in items if str(it.get("requestedBy", "")).lower().strip() == caller_email]

    if status_filter and status_filter != "ALL":
        items = [it for it in items if str(it.get("status", "")).upper() == status_filter]

    items.sort(key=lambda x: x.get("createdAt", ""), reverse=True)
    return _response(200, items)


@require_role("ENGINEER")
def _handle_create_approval(event, context):
    claims = event.get("requestContext", {}).get("authorizer", {})
    tenant_id = claims.get("tenantId", DEFAULT_TENANT_ID)
    caller_email = str(claims.get("email", "system")).lower().strip()
    caller_role = _resolve_caller_role(tenant_id, caller_email, claims)

    body = _parse_body(event)
    action = str(body.get("action", "")).strip()
    if not action:
        return _response(400, {"message": "action is required", "error": "action is required"})

    action_payload = body.get("actionPayload")
    if action_payload is None:
        action_payload = {k: v for k, v in body.items() if k not in ("action", "approversRequired")}
    if not isinstance(action_payload, dict):
        action_payload = {"details": str(action_payload)}

    now_dt = _now_utc()
    created_at = _iso_utc(now_dt)
    expires_at = _iso_utc(now_dt + datetime.timedelta(hours=48))
    approval_id = body.get("approvalId") or body.get("requestId") or f"REQ-{uuid.uuid4().hex[:8].upper()}"

    item = {
        "tenantId": tenant_id,
        "approvalId": approval_id,
        "requestId": approval_id,
        "requestedBy": caller_email,
        "requestedByRole": caller_role,
        "action": action,
        "actionPayload": action_payload,
        "approversRequired": body.get("approversRequired") or ["ADMIN", "OWNER"],
        "approvals": [],
        "status": "PENDING",
        "createdAt": created_at,
        "expiresAt": expires_at,
    }
    if body.get("jiraIssueKey"):
        item["jiraIssueKey"] = body["jiraIssueKey"]
    if body.get("jiraIssueUrl"):
        item["jiraIssueUrl"] = body["jiraIssueUrl"]
    if body.get("rootCause"):
        item["rootCause"] = body["rootCause"]
    if body.get("terraformPatch"):
        item["terraformPatch"] = body["terraformPatch"]
    if body.get("awsCliFix"):
        item["awsCliFix"] = body["awsCliFix"]
    if body.get("severity"):
        item["severity"] = str(body["severity"]).upper()
    if body.get("aiConfidence") is not None:
        item["aiConfidence"] = str(body["aiConfidence"])

    approvals_table.put_item(Item=item)

    source_ip = event.get("requestContext", {}).get("identity", {}).get("sourceIp", "Unknown")
    write_audit_event(
        tenant_id=tenant_id,
        user=caller_email,
        event_type="APPROVAL_REQUEST_CREATED",
        resource_type="APPROVAL_REQUEST",
        resource_id=approval_id,
        result="SUCCESS",
        risk="MEDIUM",
        source_ip=source_ip,
        extra={"action": action},
    )

    return _response(
        201,
        {
            "message": "Approval request created",
            "approvalId": approval_id,
            "requestId": approval_id,
            "status": "PENDING",
            "expiresAt": expires_at,
            "item": item,
        },
    )


@require_role("ADMIN")
def _handle_decide_approval(event, context):
    claims = event.get("requestContext", {}).get("authorizer", {})
    tenant_id = claims.get("tenantId", DEFAULT_TENANT_ID)
    caller_email = str(claims.get("email", "system")).lower().strip()
    caller_role = _resolve_caller_role(tenant_id, caller_email, claims)

    path = str(event.get("path", event.get("rawPath", ""))).rstrip("/")
    match = re.match(r"^.*/approvals/([^/]+)/([^/]+)$", path)
    if not match:
        return _response(400, {"message": "Invalid approval decision path", "error": "Invalid path"})
    approval_id, decision_action = match.group(1), match.group(2).lower().strip()

    if decision_action not in ALLOWED_TRANSITIONS:
        return _response(
            400,
            {"message": f"Unsupported action '{decision_action}'", "error": f"Unsupported action '{decision_action}'"},
        )

    res = approvals_table.get_item(Key={"tenantId": tenant_id, "approvalId": approval_id})
    item = res.get("Item")
    if not item:
        return _response(404, {"message": "Approval request not found", "error": "Approval request not found"})

    item = _expire_if_needed(item)
    current_status = str(item.get("status", "")).upper()
    if current_status == "EXPIRED":
        return _response(409, {"message": "Approval request has expired", "error": "Approval request has expired"})
    if current_status != "PENDING":
        msg = f"Cannot {decision_action} request in status {current_status}"
        return _response(409, {"message": msg, "error": msg})

    requested_by = str(item.get("requestedBy", "")).lower().strip()
    if requested_by and requested_by == caller_email and caller_role != "SUPEROWNER":
        msg = "Self-approval is not permitted (requires another admin or SUPEROWNER)"
        return _response(403, {"message": msg, "error": msg})

    body = _parse_body(event)
    comment = str(body.get("comment", "")).strip() or f"{decision_action.title()}d via API"
    now_iso = _iso_utc(_now_utc())

    approvals_list = list(item.get("approvals") or [])
    approvals_list.append(
        {
            "approvedBy": caller_email,
            "approvedAt": now_iso,
            "role": caller_role,
            "decision": "APPROVED" if decision_action == "approve" else "REJECTED",
            "comment": comment,
        }
    )

    if decision_action == "approve":
        # Transition PENDING -> APPROVED -> EXECUTED (unless caller explicitly requests APPROVED hold)
        next_status = "APPROVED" if body.get("markOnlyApproved") else "EXECUTED"
    else:
        next_status = "REJECTED"

    approvals_table.update_item(
        Key={"tenantId": tenant_id, "approvalId": approval_id},
        UpdateExpression="SET #st = :st, approvals = :apps, updatedAt = :ts, executedAt = :exec_ts",
        ExpressionAttributeNames={"#st": "status"},
        ExpressionAttributeValues={
            ":st": next_status,
            ":apps": approvals_list,
            ":ts": now_iso,
            ":exec_ts": now_iso if next_status == "EXECUTED" else None,
        },
    )

    source_ip = event.get("requestContext", {}).get("identity", {}).get("sourceIp", "Unknown")
    write_audit_event(
        tenant_id=tenant_id,
        user=caller_email,
        event_type=f"APPROVAL_{next_status}",
        resource_type="APPROVAL_REQUEST",
        resource_id=approval_id,
        result="SUCCESS",
        risk="MEDIUM" if next_status in ("APPROVED", "EXECUTED") else "LOW",
        source_ip=source_ip,
        extra={
            "action": item.get("action"),
            "jiraIssueKey": item.get("jiraIssueKey"),
            "comment": comment,
        },
    )

    return _response(
        200,
        {
            "message": f"Approval {decision_action}d",
            "approvalId": approval_id,
            "requestId": approval_id,
            "status": next_status,
            "approvals": approvals_list,
        },
    )


def lambda_handler(event, context):
    method = str(event.get("httpMethod", "GET")).upper()
    if method == "OPTIONS":
        return _response(200, {"message": "CORS OK"})

    path = str(event.get("path", event.get("rawPath", "/approvals"))).rstrip("/")

    try:
        # POST /approvals/{id}/{approve|reject}
        match = re.match(r"^.*/approvals/([^/]+)/([^/]+)$", path)
        if match and method == "POST":
            return _handle_decide_approval(event, context)

        if path.endswith("/approvals"):
            if method == "GET":
                return _handle_get_approvals(event, context)
            if method == "POST":
                return _handle_create_approval(event, context)

        return _response(404, {"message": f"Route {path} not found", "error": f"Route {path} not found"})
    except Exception as exc:
        print(f"[approvals_service_lambda] Error: {exc}")
        return _response(500, {"message": "Internal server error", "error": str(exc)})
