"""
services/seed_local_db.py
Creates all 29 standardized DynamoDB tables in local Floci/LocalStack
and seeds a default demo tenant + SUPEROWNER admin user.
"""

import datetime
import sys
import time
from pathlib import Path

import bcrypt
from botocore.exceptions import ClientError

SERVICES_DIR = Path(__file__).resolve().parent
if str(SERVICES_DIR) not in sys.path:
    sys.path.insert(0, str(SERVICES_DIR))

from shared.aws_clients import (
    AWS_ENDPOINT_URL,
    DEFAULT_ADMIN_EMAIL,
    DEFAULT_INSTANCE_ID,
    DEFAULT_TENANT_ID,
    get_client,
    get_resource,
)


TABLE_DEFINITIONS = [
    {"TableName": "cg_users", "KeySchema": [{"AttributeName": "email", "KeyType": "HASH"}], "AttributeDefinitions": [{"AttributeName": "email", "AttributeType": "S"}]},
    {"TableName": "cg_settings", "KeySchema": [{"AttributeName": "email", "KeyType": "HASH"}], "AttributeDefinitions": [{"AttributeName": "email", "AttributeType": "S"}]},
    {
        "TableName": "cg_alerts",
        "KeySchema": [{"AttributeName": "email", "KeyType": "HASH"}, {"AttributeName": "timestamp", "KeyType": "RANGE"}],
        "AttributeDefinitions": [
            {"AttributeName": "email", "AttributeType": "S"},
            {"AttributeName": "timestamp", "AttributeType": "S"},
            {"AttributeName": "tenantId", "AttributeType": "S"},
        ],
        "GlobalSecondaryIndexes": [
            {
                "IndexName": "tenantId-index",
                "KeySchema": [{"AttributeName": "tenantId", "KeyType": "HASH"}],
                "Projection": {"ProjectionType": "ALL"},
            }
        ],
    },
    {"TableName": "cg_tenants", "KeySchema": [{"AttributeName": "tenantId", "KeyType": "HASH"}], "AttributeDefinitions": [{"AttributeName": "tenantId", "AttributeType": "S"}]},
    {
        "TableName": "cg_tenant_members",
        "KeySchema": [{"AttributeName": "tenantId", "KeyType": "HASH"}, {"AttributeName": "userId", "KeyType": "RANGE"}],
        "AttributeDefinitions": [{"AttributeName": "tenantId", "AttributeType": "S"}, {"AttributeName": "userId", "AttributeType": "S"}],
    },
    {"TableName": "cg_invites", "KeySchema": [{"AttributeName": "inviteToken", "KeyType": "HASH"}], "AttributeDefinitions": [{"AttributeName": "inviteToken", "AttributeType": "S"}]},
    {
        "TableName": "cg_api_keys",
        "KeySchema": [{"AttributeName": "keyId", "KeyType": "HASH"}],
        "AttributeDefinitions": [{"AttributeName": "keyId", "AttributeType": "S"}, {"AttributeName": "tenantId", "AttributeType": "S"}],
        "GlobalSecondaryIndexes": [
            {
                "IndexName": "tenantIndex",
                "KeySchema": [{"AttributeName": "tenantId", "KeyType": "HASH"}],
                "Projection": {"ProjectionType": "ALL"},
            }
        ],
    },
    {"TableName": "cg_refresh_tokens", "KeySchema": [{"AttributeName": "tokenId", "KeyType": "HASH"}], "AttributeDefinitions": [{"AttributeName": "tokenId", "AttributeType": "S"}]},
    {"TableName": "cg_organizations", "KeySchema": [{"AttributeName": "orgId", "KeyType": "HASH"}], "AttributeDefinitions": [{"AttributeName": "orgId", "AttributeType": "S"}]},
    {"TableName": "cg_rate_limits", "KeySchema": [{"AttributeName": "tenantMinuteId", "KeyType": "HASH"}], "AttributeDefinitions": [{"AttributeName": "tenantMinuteId", "AttributeType": "S"}]},
    {
        "TableName": "cg_aws_connections",
        "KeySchema": [{"AttributeName": "tenantId", "KeyType": "HASH"}, {"AttributeName": "accountId", "KeyType": "RANGE"}],
        "AttributeDefinitions": [{"AttributeName": "tenantId", "AttributeType": "S"}, {"AttributeName": "accountId", "AttributeType": "S"}],
    },
    {
        "TableName": "cg_audit_logs",
        "KeySchema": [{"AttributeName": "userId", "KeyType": "HASH"}, {"AttributeName": "timestamp", "KeyType": "RANGE"}],
        "AttributeDefinitions": [{"AttributeName": "userId", "AttributeType": "S"}, {"AttributeName": "timestamp", "AttributeType": "S"}],
    },
    {
        "TableName": "cg_audit_trail",
        "KeySchema": [{"AttributeName": "tenantId", "KeyType": "HASH"}, {"AttributeName": "timestamp", "KeyType": "RANGE"}],
        "AttributeDefinitions": [{"AttributeName": "tenantId", "AttributeType": "S"}, {"AttributeName": "timestamp", "AttributeType": "S"}],
    },
    {"TableName": "cg_sessions", "KeySchema": [{"AttributeName": "sessionId", "KeyType": "HASH"}], "AttributeDefinitions": [{"AttributeName": "sessionId", "AttributeType": "S"}]},
    {"TableName": "cg_device_sessions", "KeySchema": [{"AttributeName": "sessionId", "KeyType": "HASH"}], "AttributeDefinitions": [{"AttributeName": "sessionId", "AttributeType": "S"}]},
    {"TableName": "cg_otps", "KeySchema": [{"AttributeName": "email", "KeyType": "HASH"}], "AttributeDefinitions": [{"AttributeName": "email", "AttributeType": "S"}]},
    {"TableName": "cg_predictions", "KeySchema": [{"AttributeName": "recordId", "KeyType": "HASH"}], "AttributeDefinitions": [{"AttributeName": "recordId", "AttributeType": "S"}]},
    {"TableName": "cg_billing_history", "KeySchema": [{"AttributeName": "recordId", "KeyType": "HASH"}], "AttributeDefinitions": [{"AttributeName": "recordId", "AttributeType": "S"}]},
    {
        "TableName": "cg_free_tier_tracking",
        "KeySchema": [{"AttributeName": "tenantId", "KeyType": "HASH"}, {"AttributeName": "sk", "KeyType": "RANGE"}],
        "AttributeDefinitions": [{"AttributeName": "tenantId", "AttributeType": "S"}, {"AttributeName": "sk", "AttributeType": "S"}],
    },
    {
        "TableName": "cg_attack_paths",
        "KeySchema": [{"AttributeName": "tenantId", "KeyType": "HASH"}, {"AttributeName": "pathId", "KeyType": "RANGE"}],
        "AttributeDefinitions": [{"AttributeName": "tenantId", "AttributeType": "S"}, {"AttributeName": "pathId", "AttributeType": "S"}],
    },
    {
        "TableName": "cg_compliance_controls",
        "KeySchema": [{"AttributeName": "tenantId", "KeyType": "HASH"}, {"AttributeName": "controlId", "KeyType": "RANGE"}],
        "AttributeDefinitions": [{"AttributeName": "tenantId", "AttributeType": "S"}, {"AttributeName": "controlId", "AttributeType": "S"}],
    },
    {
        "TableName": "cg_security_timeline",
        "KeySchema": [{"AttributeName": "tenantId", "KeyType": "HASH"}, {"AttributeName": "timestamp", "KeyType": "RANGE"}],
        "AttributeDefinitions": [{"AttributeName": "tenantId", "AttributeType": "S"}, {"AttributeName": "timestamp", "AttributeType": "S"}],
    },
    {
        "TableName": "cg_notification_channels",
        "KeySchema": [{"AttributeName": "tenantId", "KeyType": "HASH"}, {"AttributeName": "channelId", "KeyType": "RANGE"}],
        "AttributeDefinitions": [{"AttributeName": "tenantId", "AttributeType": "S"}, {"AttributeName": "channelId", "AttributeType": "S"}],
    },
    {"TableName": "cg_resource_metadata", "KeySchema": [{"AttributeName": "resourceId", "KeyType": "HASH"}], "AttributeDefinitions": [{"AttributeName": "resourceId", "AttributeType": "S"}]},
    {"TableName": "cg_encryption_metadata", "KeySchema": [{"AttributeName": "tenantId", "KeyType": "HASH"}], "AttributeDefinitions": [{"AttributeName": "tenantId", "AttributeType": "S"}]},
    {"TableName": "cg_advisor_findings", "KeySchema": [{"AttributeName": "findingId", "KeyType": "HASH"}], "AttributeDefinitions": [{"AttributeName": "findingId", "AttributeType": "S"}]},
    {"TableName": "cg_skill_profiles", "KeySchema": [{"AttributeName": "userId", "KeyType": "HASH"}], "AttributeDefinitions": [{"AttributeName": "userId", "AttributeType": "S"}]},
    {"TableName": "cg_career_profiles", "KeySchema": [{"AttributeName": "userId", "KeyType": "HASH"}], "AttributeDefinitions": [{"AttributeName": "userId", "AttributeType": "S"}]},
    {"TableName": "CloudGuardian", "KeySchema": [{"AttributeName": "id", "KeyType": "HASH"}], "AttributeDefinitions": [{"AttributeName": "id", "AttributeType": "S"}]},
]


def wait_for_dynamodb(client, retries: int = 20, delay: float = 1.5):
    for attempt in range(1, retries + 1):
        try:
            client.list_tables()
            return
        except Exception as exc:
            print(f"[seed_local_db] Waiting for DynamoDB ({attempt}/{retries}): {exc}")
            time.sleep(delay)
    raise RuntimeError("DynamoDB endpoint did not become ready in time.")


def ensure_tables(client):
    existing = set(client.list_tables().get("TableNames", []))
    created = 0
    for spec in TABLE_DEFINITIONS:
        name = spec["TableName"]
        if name in existing:
            continue
        try:
            client.create_table(BillingMode="PAY_PER_REQUEST", **spec)
            created += 1
            print(f"[seed_local_db] Created table: {name}")
        except ClientError as exc:
            if exc.response.get("Error", {}).get("Code") != "ResourceInUseException":
                raise
    print(f"[seed_local_db] Tables verified ({len(TABLE_DEFINITIONS)} total, {created} newly created).")


def seed_defaults(dynamodb):
    now_iso = datetime.datetime.now(datetime.timezone.utc).isoformat()
    admin_password = b"Admin@12345"
    password_hash = bcrypt.hashpw(admin_password, bcrypt.gensalt()).decode("utf-8")

    dynamodb.Table("cg_tenants").put_item(
        Item={
            "tenantId": DEFAULT_TENANT_ID,
            "name": "Cloud Guardian Demo Org",
            "plan": "Enterprise",
            "quotas": {"maxAccounts": -1, "maxResources": -1, "maxAlerts": -1, "maxSessions": -1},
            "usage": {"accounts": 1, "resources": 5, "alerts": 0, "sessions": 0},
            "createdAt": now_iso,
        }
    )

    dynamodb.Table("cg_organizations").put_item(
        Item={
            "orgId": "org-demo-001",
            "name": "Cloud Guardian Demo Org",
            "tenantId": DEFAULT_TENANT_ID,
            "ownerId": DEFAULT_ADMIN_EMAIL,
            "createdAt": now_iso,
        }
    )

    dynamodb.Table("cg_users").put_item(
        Item={
            "email": DEFAULT_ADMIN_EMAIL,
            "password": password_hash,
            "role": "SUPEROWNER",
            "tenantId": DEFAULT_TENANT_ID,
            "orgId": "org-demo-001",
            "mfaEnabled": False,
            "verified": True,
            "createdAt": now_iso,
        }
    )

    dynamodb.Table("cg_tenant_members").put_item(
        Item={
            "tenantId": DEFAULT_TENANT_ID,
            "userId": DEFAULT_ADMIN_EMAIL,
            "role": "SUPEROWNER",
            "status": "ACTIVE",
            "joinedAt": now_iso,
        }
    )

    dynamodb.Table("cg_settings").put_item(
        Item={
            "email": DEFAULT_ADMIN_EMAIL,
            "threshold": 80,
            "autoStop": True,
            "safeMode": True,
            "instance_id": DEFAULT_INSTANCE_ID,
        }
    )

    dynamodb.Table("cg_predictions").put_item(
        Item={
            "recordId": DEFAULT_ADMIN_EMAIL,
            "aiScore": 94,
            "score": 94,
            "risk": "SAFE",
            "usage": 24,
            "prediction": "Workload stable across local sandbox fleet",
            "advisor": "All 5 Well-Architected pillars operating within thresholds.",
            "updatedAt": now_iso,
        }
    )

    print("=================================================================")
    print(f"[seed_local_db] Local Seeded Tenant : {DEFAULT_TENANT_ID}")
    print(f"[seed_local_db] Local Admin Email   : {DEFAULT_ADMIN_EMAIL}")
    print(f"[seed_local_db] Local Admin Password: {admin_password.decode('utf-8')}")
    print("=================================================================")


def main():
    print(f"[seed_local_db] Connecting to DynamoDB at {AWS_ENDPOINT_URL or 'default AWS'}...")
    client = get_client("dynamodb")
    dynamodb = get_resource("dynamodb")
    wait_for_dynamodb(client)
    ensure_tables(client)
    seed_defaults(dynamodb)


if __name__ == "__main__":
    main()
