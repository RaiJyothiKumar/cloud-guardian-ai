"""
services/shared/aws_clients.py
Centralized AWS SDK client/resource factory and environment-driven configuration.
Supports seamless local Floci/LocalStack emulation via AWS_ENDPOINT_URL.
"""

from decimal import Decimal
import os
import boto3


def json_default(obj):
    """Serialize DynamoDB Decimal values cleanly to int or float for JSON output."""
    if isinstance(obj, Decimal):
        return int(obj) if obj == obj.to_integral_value() else float(obj)
    raise TypeError(f"Object of type {type(obj).__name__} is not JSON serializable")

AWS_ENDPOINT_URL = os.environ.get("AWS_ENDPOINT_URL") or None
AWS_REGION = os.environ.get("AWS_REGION", "us-east-1")

JWT_SECRET = os.environ.get("JWT_SECRET", "cloudguardian-secret-key")
SES_SENDER_EMAIL = os.environ.get("SES_SENDER_EMAIL", "noreply@cloudguardian.local")
APP_BASE_URL = os.environ.get("APP_BASE_URL", "http://localhost:3000").rstrip("/")
SNS_TOPIC_ARN = os.environ.get("SNS_TOPIC_ARN", "")
DEFAULT_INSTANCE_ID = os.environ.get("DEFAULT_INSTANCE_ID", "i-localdemo00000001")
DEFAULT_ACCOUNT_ID = os.environ.get("DEFAULT_ACCOUNT_ID", "demo-account-001")
DEFAULT_ADMIN_EMAIL = os.environ.get("DEFAULT_ADMIN_EMAIL", "admin@cloudguardian.local")
DEFAULT_TENANT_ID = os.environ.get("DEFAULT_TENANT_ID", "demo-org-001")
DEFAULT_ENVELOPE_KEY = os.environ.get(
    "DEFAULT_ENVELOPE_KEY",
    "cloudguardian-enterprise-kms-managed-master-key-256",
).encode("utf-8")


def _build_boto_kwargs(region_name=None, kwargs=None):
    params = dict(kwargs or {})
    params.setdefault("region_name", region_name or AWS_REGION)
    if AWS_ENDPOINT_URL and "endpoint_url" not in params:
        params["endpoint_url"] = AWS_ENDPOINT_URL
        if "aws_access_key_id" not in params and not os.environ.get("AWS_ACCESS_KEY_ID"):
            params["aws_access_key_id"] = "test"
        if "aws_secret_access_key" not in params and not os.environ.get("AWS_SECRET_ACCESS_KEY"):
            params["aws_secret_access_key"] = "test"
    return params


def get_client(service_name: str, region_name: str = None, **kwargs):
    """Return a configured boto3 client honoring AWS_ENDPOINT_URL & AWS_REGION."""
    return boto3.client(service_name, **_build_boto_kwargs(region_name, kwargs))


def get_resource(service_name: str, region_name: str = None, **kwargs):
    """Return a configured boto3 resource honoring AWS_ENDPOINT_URL & AWS_REGION."""
    return boto3.resource(service_name, **_build_boto_kwargs(region_name, kwargs))


def write_audit_event(
    tenant_id: str,
    user: str,
    event_type: str,
    resource_type: str = "SYSTEM",
    resource_id: str = "N/A",
    result: str = "SUCCESS",
    risk: str = "LOW",
    source_ip: str = "Internal",
    extra: dict = None,
) -> str:
    """Append an immutable audit record to cg_audit_trail."""
    import datetime
    import uuid

    event_id = str(uuid.uuid4())
    timestamp = datetime.datetime.now(datetime.timezone.utc).isoformat().replace("+00:00", "Z")
    item = {
        "tenantId": tenant_id or DEFAULT_TENANT_ID,
        "timestamp": timestamp,
        "eventId": event_id,
        "user": user or "system",
        "eventType": event_type,
        "resourceType": resource_type,
        "resourceId": resource_id,
        "sourceIP": source_ip,
        "device": "CloudGuardianAPI",
        "region": AWS_REGION,
        "result": str(result).upper(),
        "risk": risk,
    }
    if isinstance(extra, dict):
        for k, v in extra.items():
            if k not in item and v is not None:
                item[k] = v
    try:
        table = get_resource("dynamodb").Table("cg_audit_trail")
        table.put_item(Item=item)
    except Exception as exc:
        print(f"[write_audit_event] Failed writing audit log: {exc}")
    return event_id
