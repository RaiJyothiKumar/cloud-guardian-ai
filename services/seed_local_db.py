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
    {
        "TableName": "cg_approvals",
        "KeySchema": [{"AttributeName": "tenantId", "KeyType": "HASH"}, {"AttributeName": "approvalId", "KeyType": "RANGE"}],
        "AttributeDefinitions": [{"AttributeName": "tenantId", "AttributeType": "S"}, {"AttributeName": "approvalId", "AttributeType": "S"}],
    },
    {
        "TableName": "cg_governance_policies",
        "KeySchema": [{"AttributeName": "tenantId", "KeyType": "HASH"}, {"AttributeName": "service", "KeyType": "RANGE"}],
        "AttributeDefinitions": [{"AttributeName": "tenantId", "AttributeType": "S"}, {"AttributeName": "service", "AttributeType": "S"}],
    },
    {
        "TableName": "cg_policy_history",
        "KeySchema": [{"AttributeName": "tenantId", "KeyType": "HASH"}, {"AttributeName": "timestamp", "KeyType": "RANGE"}],
        "AttributeDefinitions": [{"AttributeName": "tenantId", "AttributeType": "S"}, {"AttributeName": "timestamp", "AttributeType": "S"}],
    },
    {
        "TableName": "cg_scan_jobs",
        "KeySchema": [{"AttributeName": "tenantId", "KeyType": "HASH"}, {"AttributeName": "jobId", "KeyType": "RANGE"}],
        "AttributeDefinitions": [{"AttributeName": "tenantId", "AttributeType": "S"}, {"AttributeName": "jobId", "AttributeType": "S"}],
    },
    {
        "TableName": "cg_saas_admin_logs",
        "KeySchema": [{"AttributeName": "actorEmail", "KeyType": "HASH"}, {"AttributeName": "timestamp", "KeyType": "RANGE"}],
        "AttributeDefinitions": [{"AttributeName": "actorEmail", "AttributeType": "S"}, {"AttributeName": "timestamp", "AttributeType": "S"}],
    },
    {
        "TableName": "cg_market_data",
        "KeySchema": [{"AttributeName": "roleId", "KeyType": "HASH"}, {"AttributeName": "location", "KeyType": "RANGE"}],
        "AttributeDefinitions": [{"AttributeName": "roleId", "AttributeType": "S"}, {"AttributeName": "location", "AttributeType": "S"}],
    },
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
            "status": "ACTIVE",
            "quotas": {"maxAccounts": -1, "maxResources": -1, "maxAlerts": -1, "maxSessions": -1},
            "usage": {"accounts": 1, "resources": 5, "alerts": 0, "sessions": 0},
            "createdAt": now_iso,
        }
    )

    # Seed secondary non-prod sandbox tenant for multi-tenant B.8 & Kill Switch verification
    sec_tid = "sandbox-org-002"
    sec_email = "sandbox-user@cloudguardian.local"
    tenants_tbl = dynamodb.Table("cg_tenants")
    if "Item" not in tenants_tbl.get_item(Key={"tenantId": sec_tid}):
        tenants_tbl.put_item(
            Item={
                "tenantId": sec_tid,
                "name": "Acme Staging Org",
                "plan": "Free",
                "status": "ACTIVE",
                "quotas": {"maxAccounts": 1, "maxResources": 100, "maxAlerts": 50, "maxSessions": 3},
                "usage": {"accounts": 0, "resources": 2, "alerts": 1, "sessions": 0},
                "createdAt": now_iso,
            }
        )
    users_tbl = dynamodb.Table("cg_users")
    if "Item" not in users_tbl.get_item(Key={"email": sec_email}):
        users_tbl.put_item(
            Item={
                "email": sec_email,
                "password": password_hash,
                "role": "TEAMOWNER",
                "tenantId": sec_tid,
                "orgId": "org-sandbox-002",
                "mfaEnabled": False,
                "verified": True,
                "email_verified": True,
                "createdAt": now_iso,
            }
        )
    members_tbl = dynamodb.Table("cg_tenant_members")
    if "Item" not in members_tbl.get_item(Key={"tenantId": sec_tid, "userId": sec_email}):
        members_tbl.put_item(
            Item={
                "tenantId": sec_tid,
                "userId": sec_email,
                "role": "TEAMOWNER",
                "status": "ACTIVE",
                "joinedAt": now_iso,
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

    expires_iso = (datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(hours=48)).isoformat().replace("+00:00", "Z")
    approvals_table = dynamodb.Table("cg_approvals")
    seed_approvals = [
        {
            "tenantId": DEFAULT_TENANT_ID,
            "approvalId": "REQ-401",
            "requestId": "REQ-401",
            "requestedBy": "secops-engineer@cloudguardian.local",
            "requestedByRole": "ENGINEER",
            "action": "AUTOMATION_EXECUTE",
            "actionPayload": {
                "instanceId": DEFAULT_INSTANCE_ID,
                "action": "STOP_IDLE_INSTANCE",
                "reason": "Sustained CPU < 3% for 72h in sandbox",
            },
            "approversRequired": ["ADMIN", "OWNER"],
            "approvals": [],
            "status": "PENDING",
            "createdAt": now_iso,
            "expiresAt": expires_iso,
        },
        {
            "tenantId": DEFAULT_TENANT_ID,
            "approvalId": "REQ-398",
            "requestId": "REQ-398",
            "requestedBy": "devops-bot@cloudguardian.local",
            "requestedByRole": "ADMIN",
            "action": "CHANGE_POLICY",
            "actionPayload": {"policy": "enforceExternalId", "enabled": True},
            "approversRequired": ["ADMIN", "OWNER"],
            "approvals": [{"approvedBy": DEFAULT_ADMIN_EMAIL, "approvedAt": now_iso, "decision": "APPROVED"}],
            "status": "EXECUTED",
            "createdAt": now_iso,
            "expiresAt": expires_iso,
        },
    ]
    for app_item in seed_approvals:
        existing_app = approvals_table.get_item(
            Key={"tenantId": app_item["tenantId"], "approvalId": app_item["approvalId"]}
        )
        if "Item" not in existing_app:
            approvals_table.put_item(Item=app_item)

    from shared.policy_store import DEFAULT_POLICIES, _to_dynamo_safe

    gov_table = dynamodb.Table("cg_governance_policies")
    hist_table = dynamodb.Table("cg_policy_history")
    for svc_key, pol_doc in DEFAULT_POLICIES.items():
        existing_pol = gov_table.get_item(Key={"tenantId": DEFAULT_TENANT_ID, "service": svc_key})
        if "Item" not in existing_pol:
            gov_table.put_item(Item=_to_dynamo_safe({"tenantId": DEFAULT_TENANT_ID, "updatedAt": now_iso, "updatedBy": DEFAULT_ADMIN_EMAIL, **pol_doc}))
    existing_hist = hist_table.scan(Limit=1)
    if not existing_hist.get("Items"):
        baseline_ts = (datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(hours=12)).isoformat().replace("+00:00", "Z")
        hist_table.put_item(
            Item=_to_dynamo_safe(
                {
                    "tenantId": DEFAULT_TENANT_ID,
                    "timestamp": baseline_ts,
                    "timestampService": f"{baseline_ts}#ec2",
                    "service": "ec2",
                    "previousValue": DEFAULT_POLICIES["ec2"],
                    "newValue": DEFAULT_POLICIES["ec2"],
                    "changedBy": DEFAULT_ADMIN_EMAIL,
                    "reason": "Initial baseline EC2 governance policy",
                }
            )
        )

    market_table = dynamodb.Table("cg_market_data")
    market_seeds = [
        ("senior-devops", "US", "Senior DevOps Engineer", 145000, 188000, "USD", "+22% YoY", ["Infrastructure as Code", "CI/CD & DevOps", "Kubernetes", "Docker", "AWS"], 18400),
        ("senior-devops", "IN", "Senior DevOps Engineer", 2800000, 4400000, "INR", "+26% YoY", ["Infrastructure as Code", "CI/CD & DevOps", "Kubernetes", "Docker", "AWS"], 12200),
        ("senior-devops", "EU", "Senior DevOps Engineer", 95000, 130000, "EUR", "+19% YoY", ["Infrastructure as Code", "CI/CD & DevOps", "Kubernetes", "Docker", "AWS"], 9600),
        ("cloud-security-architect", "US", "Cloud Security Architect", 168000, 222000, "USD", "+31% YoY", ["IAM & Security", "Infrastructure as Code", "VPC & Networking", "Monitoring & Observability", "AWS"], 9400),
        ("cloud-security-architect", "IN", "Cloud Security Architect", 3400000, 5600000, "INR", "+34% YoY", ["IAM & Security", "Infrastructure as Code", "VPC & Networking", "Monitoring & Observability", "AWS"], 5200),
        ("cloud-security-architect", "EU", "Cloud Security Architect", 112000, 152000, "EUR", "+27% YoY", ["IAM & Security", "Infrastructure as Code", "VPC & Networking", "Monitoring & Observability", "AWS"], 4800),
        ("platform-engineer", "US", "Platform Engineer", 150000, 198000, "USD", "+25% YoY", ["Kubernetes", "Docker", "Infrastructure as Code", "Python", "CI/CD & DevOps"], 11500),
        ("platform-engineer", "IN", "Platform Engineer", 3000000, 4800000, "INR", "+29% YoY", ["Kubernetes", "Docker", "Infrastructure as Code", "Python", "CI/CD & DevOps"], 7800),
        ("platform-engineer", "EU", "Platform Engineer", 98000, 138000, "EUR", "+23% YoY", ["Kubernetes", "Docker", "Infrastructure as Code", "Python", "CI/CD & DevOps"], 6700),
        ("sre-lead", "US", "Site Reliability Engineer Lead", 160000, 212000, "USD", "+21% YoY", ["Monitoring & Observability", "AWS Compute & Serverless", "Python", "Kubernetes", "CI/CD & DevOps"], 8300),
        ("sre-lead", "IN", "Site Reliability Engineer Lead", 3300000, 5200000, "INR", "+24% YoY", ["Monitoring & Observability", "AWS Compute & Serverless", "Python", "Kubernetes", "CI/CD & DevOps"], 4900),
        ("sre-lead", "EU", "Site Reliability Engineer Lead", 105000, 146000, "EUR", "+18% YoY", ["Monitoring & Observability", "AWS Compute & Serverless", "Python", "Kubernetes", "CI/CD & DevOps"], 4200),
    ]
    for r_id, loc, title, s_min, s_max, curr, trend, req_sk, open_roles in market_seeds:
        if "Item" not in market_table.get_item(Key={"roleId": r_id, "location": loc}):
            sym = "$" if curr == "USD" else "₹" if curr == "INR" else "€"
            market_table.put_item(
                Item={
                    "roleId": r_id,
                    "location": loc,
                    "title": title,
                    "salaryMin": s_min,
                    "salaryMax": s_max,
                    "currency": curr,
                    "salaryRange": f"{sym}{s_min:,} - {sym}{s_max:,} {curr}",
                    "demandTrendYoY": trend,
                    "topRequiredSkills": req_sk,
                    "certificationROI": [
                        {"cert": "AWS Certified Security - Specialty", "avgLift": "+18%", "demandIndex": 96},
                        {"cert": "AWS Certified Solutions Architect - Associate", "avgLift": "+14%", "demandIndex": 94},
                        {"cert": "HashiCorp Terraform Associate", "avgLift": "+11%", "demandIndex": 89},
                    ],
                    "openRolesEstimate": open_roles,
                    "updatedAt": now_iso,
                }
            )

    skill_profiles_table = dynamodb.Table("cg_skill_profiles")
    if "Item" not in skill_profiles_table.get_item(Key={"userId": DEFAULT_ADMIN_EMAIL}):
        skill_profiles_table.put_item(
            Item={
                "userId": DEFAULT_ADMIN_EMAIL,
                "tenantId": DEFAULT_TENANT_ID,
                "skills": [
                    {"skill": "IAM & Security", "level": "Expert", "score": 88},
                    {"skill": "Monitoring & Observability", "level": "Intermediate", "score": 80},
                    {"skill": "AWS Compute & Serverless", "level": "Intermediate", "score": 78},
                    {"skill": "Cloud Storage", "level": "Intermediate", "score": 75},
                ],
                "achievements": ["Security Champion"],
                "operational_maturity": "Proficient",
                "last_analyzed": now_iso,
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
