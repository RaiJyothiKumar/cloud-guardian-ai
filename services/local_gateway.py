"""
services/local_gateway.py
Local-First FastAPI API Gateway translating HTTP requests into AWS API Gateway
Lambda proxy events and routing them to canonical services/*/lambda_function.py handlers.
"""

import importlib.util
import json
import os
import sys
from pathlib import Path
from typing import Any, Dict, Optional

from fastapi import FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware

SERVICES_DIR = Path(__file__).resolve().parent
if str(SERVICES_DIR) not in sys.path:
    sys.path.insert(0, str(SERVICES_DIR))

from shared.aws_clients import AWS_ENDPOINT_URL, AWS_REGION, DEFAULT_ACCOUNT_ID, DEFAULT_TENANT_ID, json_default

app = FastAPI(title="Cloud Guardian AI Local Gateway", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

_HANDLER_CACHE: Dict[str, Any] = {}


def _load_lambda_handler(service_folder: str):
    if service_folder in _HANDLER_CACHE:
        return _HANDLER_CACHE[service_folder]
    lambda_path = SERVICES_DIR / service_folder / "lambda_function.py"
    if not lambda_path.exists():
        raise FileNotFoundError(f"Lambda handler not found: {lambda_path}")
    module_name = f"cg_svc_{service_folder.replace('-', '_')}"
    spec = importlib.util.spec_from_file_location(module_name, str(lambda_path))
    module = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    spec.loader.exec_module(module)
    handler = getattr(module, "lambda_handler")
    _HANDLER_CACHE[service_folder] = handler
    return handler


def _resolve_service_folder(path: str) -> Optional[str]:
    clean = "/" + path.strip("/")

    auth_prefixes = (
        "/signup",
        "/send-otp",
        "/verify-otp",
        "/forgot-password",
        "/reset-password",
        "/login",
        "/login-mfa",
        "/refresh",
        "/admin/sessions",
        "/sessions",
        "/revoke-session",
        "/revoke-all-sessions",
        "/invite",
        "/accept-invite",
        "/transfer-ownership",
        "/accept-recovery",
        "/team",
        "/api-keys",
        "/mfa-setup",
        "/mfa-verify",
        "/mfa-disable",
    )
    if any(clean == p or clean.startswith(p + "/") for p in auth_prefixes):
        return "auth_service_code"

    if clean.startswith("/admin") or clean.startswith("/recover-account"):
        return "admin_service_code"
    if clean.startswith("/alerts"):
        return "alert_service_lambda"
    if clean.startswith("/approvals"):
        return "approvals_service_lambda"
    if clean.startswith("/audit"):
        return "audit_service_code"
    if clean.startswith("/connections"):
        return "aws_connection_service_lambda"
    if clean.startswith("/billing") or clean.startswith("/free-tier"):
        return "billing_service_lambda"
    if clean.startswith("/stop"):
        return "control-service"
    if clean.startswith("/device-trust"):
        return "device_trust_service_lambda"
    if clean.startswith("/governance"):
        return "governance_service_lambda"
    if clean.startswith("/notifications") or clean.startswith("/internal/notify"):
        return "notification-service"
    if clean.startswith("/optimize"):
        return "optimization_engine_lambda"
    if clean.startswith("/predict"):
        return "prediction_engine_code"
    if clean.startswith("/advisor"):
        return "advisor_engine_lambda"
    if clean.startswith("/compliance"):
        return "compliance_service_code"
    if clean.startswith("/security/attack-paths"):
        return "attack_path_service_code"
    if clean.startswith("/security/timeline"):
        return "security_timeline_service_code"
    if clean.startswith("/security") or clean.startswith("/emergency"):
        return "security_service_lambda"
    if clean.startswith("/settings"):
        return "settings-service"
    if clean == "/skills" or clean.startswith("/skills/"):
        return "skill_analysis_lambda"
    if clean == "/career" or clean.startswith("/career/"):
        return "career_intelligence_lambda"
    if clean == "/roadmap" or clean.startswith("/roadmap/") or clean.startswith("/profile/roadmap"):
        return "course_recommendation_lambda"
    if clean.startswith("/profile"):
        return "profile_intelligence_lambda"
    if clean.startswith("/market"):
        return "market_intelligence_lambda"
    if clean.startswith("/status") or clean.startswith("/dashboard-summary"):
        return "usage_service_lambda"
    return None


def _build_proxy_event(request: Request, body_text: str) -> Dict[str, Any]:
    headers = {k: v for k, v in request.headers.items()}
    if "authorization" in headers and "Authorization" not in headers:
        headers["Authorization"] = headers["authorization"]
    query_params = dict(request.query_params) if request.query_params else None
    return {
        "httpMethod": request.method,
        "path": request.url.path,
        "rawPath": request.url.path,
        "resource": request.url.path,
        "headers": headers,
        "queryStringParameters": query_params,
        "body": body_text,
        "isBase64Encoded": False,
        "requestContext": {
            "http": {"method": request.method, "path": request.url.path},
            "identity": {
                "sourceIp": request.client.host if request.client else "127.0.0.1",
                "userAgent": headers.get("user-agent", "CloudGuardianLocalGateway"),
            },
        },
    }


@app.get("/health")
def health_check():
    return {
        "status": "ok",
        "service": "cloud-guardian-local-gateway",
        "region": AWS_REGION,
        "awsEndpointUrl": AWS_ENDPOINT_URL or "default-aws",
    }


@app.get("/discovery")
def discovery_route(request: Request):
    from discovery_service import discover_aws_resources
    from rbac_utils import require_min_role

    event = _build_proxy_event(request, "")
    ok, claims, err = require_min_role(event, "VIEWER")
    if not ok:
        status_code = 403 if ("suspended" in err.lower() or "insufficient" in err.lower() or "role" in err.lower()) else 401
        return Response(content=json.dumps({"message": err}), status_code=status_code, media_type="application/json")
    envelope = discover_aws_resources(
        account_id=DEFAULT_ACCOUNT_ID,
        region=AWS_REGION,
        tenant_id=claims.get("tenantId", DEFAULT_TENANT_ID),
    )
    return Response(content=json.dumps(envelope, default=json_default), status_code=200, media_type="application/json")


@app.get("/advise")
def advise_route(request: Request):
    from discovery_service import discover_aws_resources
    from universal_advisor_service import generate_advisor_findings
    from rbac_utils import require_min_role

    event = _build_proxy_event(request, "")
    ok, claims, err = require_min_role(event, "VIEWER")
    if not ok:
        status_code = 403 if ("suspended" in err.lower() or "insufficient" in err.lower() or "role" in err.lower()) else 401
        return Response(content=json.dumps({"message": err}), status_code=status_code, media_type="application/json")
    tenant_id = claims.get("tenantId", DEFAULT_TENANT_ID)
    pillar = request.query_params.get("pillar", "all")
    pillar_filter = None if pillar.lower() == "all" else pillar.upper()
    inv = discover_aws_resources(account_id=DEFAULT_ACCOUNT_ID, region=AWS_REGION, tenant_id=tenant_id)
    envelope = generate_advisor_findings(
        inventory_items=inv.get("value", []),
        tenant_id=tenant_id,
        pillar_filter=pillar_filter,
    )
    return Response(content=json.dumps(envelope, default=json_default), status_code=200, media_type="application/json")


@app.api_route("/{full_path:path}", methods=["GET", "POST", "PUT", "DELETE", "PATCH", "OPTIONS"])
async def dispatch_lambda(full_path: str, request: Request):
    service_folder = _resolve_service_folder("/" + full_path)
    if not service_folder:
        return Response(
            content=json.dumps({"message": f"Route /{full_path} is not mapped in local_gateway.py"}),
            status_code=404,
            media_type="application/json",
        )

    body_bytes = await request.body()
    body_text = body_bytes.decode("utf-8", errors="ignore") if body_bytes else ""
    event = _build_proxy_event(request, body_text)

    handler = _load_lambda_handler(service_folder)
    result = handler(event, {})

    if not isinstance(result, dict):
        return Response(content=json.dumps(result), status_code=200, media_type="application/json")

    status_code = int(result.get("statusCode", 200))
    resp_headers = {
        str(k): str(v)
        for k, v in (result.get("headers") or {}).items()
        if str(k).lower() not in ("content-length", "transfer-encoding")
    }
    resp_body = result.get("body", "")
    if not isinstance(resp_body, str):
        resp_body = json.dumps(resp_body)

    return Response(
        content=resp_body,
        status_code=status_code,
        headers=resp_headers,
        media_type=resp_headers.get("Content-Type", "application/json"),
    )
