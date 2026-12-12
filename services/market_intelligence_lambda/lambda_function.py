"""
services/market_intelligence_lambda/lambda_function.py
Module P.6 Market Intelligence Benchmark Query Handler (cg_market_data).
"""

import json

from rbac_utils import require_role
from shared.aws_clients import get_resource, json_default

dynamodb = get_resource("dynamodb")
market_table = dynamodb.Table("cg_market_data")

CORS_HEADERS = {
    "Content-Type": "application/json",
    "Access-Control-Allow-Origin": "*",
    "Access-Control-Allow-Headers": "*",
    "Access-Control-Allow-Methods": "OPTIONS,GET",
}

ROLE_ALIASES = {
    "senior devops": "senior-devops",
    "senior devops engineer": "senior-devops",
    "devops": "senior-devops",
    "cloud security architect": "cloud-security-architect",
    "security architect": "cloud-security-architect",
    "cloud architect": "cloud-security-architect",
    "platform engineer": "platform-engineer",
    "sre": "sre-lead",
    "sre lead": "sre-lead",
    "site reliability engineer": "sre-lead",
}


def _response(code, body):
    return {
        "statusCode": code,
        "headers": dict(CORS_HEADERS),
        "body": json.dumps(body, default=json_default),
    }


def _normalize_role(raw_role):
    cleaned = str(raw_role or "senior-devops").strip().lower()
    if cleaned in ROLE_ALIASES:
        return ROLE_ALIASES[cleaned]
    return cleaned.replace(" ", "-")


@require_role("VIEWER")
def lambda_handler(event, context):
    method = str(event.get("httpMethod", "GET")).upper()
    if method == "OPTIONS":
        return _response(200, "OK")

    try:
        params = event.get("queryStringParameters") or {}
        role_id = _normalize_role(params.get("targetRole") or params.get("role") or "senior-devops")
        location = str(params.get("location") or "US").upper().strip()

        res = market_table.get_item(Key={"roleId": role_id, "location": location})
        item = res.get("Item")

        all_items = market_table.scan().get("Items", [])
        if not item and all_items:
            item = next((i for i in all_items if i.get("roleId") == role_id), all_items[0])

        roles = sorted({i.get("roleId") for i in all_items if i.get("roleId")})
        locations = sorted({i.get("location") for i in all_items if i.get("location")})

        return _response(
            200,
            {
                "roleId": role_id,
                "location": location,
                "market": item or {},
                "benchmarks": [i for i in all_items if i.get("location") == location] or all_items,
                "availableRoles": roles,
                "availableLocations": locations,
            },
        )
    except Exception as exc:
        return _response(500, {"error": str(exc)})
