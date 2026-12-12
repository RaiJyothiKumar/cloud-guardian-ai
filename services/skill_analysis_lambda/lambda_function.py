"""
services/skill_analysis_lambda/lambda_function.py
AWS CloudTrail Activity & Operational Maturity Analyzer (Tenant-Isolated).
"""

import datetime
import json

from rbac_utils import require_role
from shared.aws_clients import (
    DEFAULT_ADMIN_EMAIL,
    DEFAULT_TENANT_ID,
    get_client,
    get_resource,
    json_default,
)

dynamodb = get_resource("dynamodb")
table = dynamodb.Table("cg_skill_profiles")
settings_table = dynamodb.Table("cg_settings")
connections_table = dynamodb.Table("cg_aws_connections")

CORS_HEADERS = {
    "Content-Type": "application/json",
    "Access-Control-Allow-Origin": "*",
    "Access-Control-Allow-Headers": "*",
    "Access-Control-Allow-Methods": "OPTIONS,POST,GET",
}


def _response(code, body):
    return {
        "statusCode": code,
        "headers": dict(CORS_HEADERS),
        "body": json.dumps(body, default=json_default),
    }


def get_tenant_role(tenant_id, email):
    try:
        res = connections_table.query(
            KeyConditionExpression=boto3_key_eq("tenantId", tenant_id)
        )
        for item in res.get("Items", []):
            if item.get("roleArn"):
                return item.get("roleArn")
    except Exception:
        pass
    if email:
        try:
            res = settings_table.get_item(Key={"email": email})
            if "Item" in res:
                return res["Item"].get("tenant_role_arn")
        except Exception:
            pass
    return None


def boto3_key_eq(attr, val):
    from boto3.dynamodb.conditions import Key

    return Key(attr).eq(val)


def analyze_aws_activity(user_id, role_arn):
    ct = get_client("cloudtrail")

    if role_arn:
        try:
            sts_client = get_client("sts")
            safe_name = user_id.replace("@", "_").replace(":", "_")[:40]
            creds = sts_client.assume_role(
                RoleArn=role_arn,
                RoleSessionName=f"CloudGuardianSkills_{safe_name}",
            )["Credentials"]
            ct = get_client(
                "cloudtrail",
                aws_access_key_id=creds["AccessKeyId"],
                aws_secret_access_key=creds["SecretAccessKey"],
                aws_session_token=creds["SessionToken"],
            )
        except Exception as exc:
            print("STS error:", exc)

    end_time = datetime.datetime.now(datetime.timezone.utc)
    start_time = end_time - datetime.timedelta(days=7)

    events = []
    try:
        res = ct.lookup_events(StartTime=start_time, EndTime=end_time, MaxResults=200)
        events = res.get("Events", [])
    except Exception as exc:
        print("CloudTrail error:", exc)

    metrics = {
        "infrastructure": 0,
        "compute": 0,
        "storage": 0,
        "database": 0,
        "security": 0,
        "automation": 0,
        "network": 0,
        "monitoring": 0,
    }

    for ev in events:
        src = str(ev.get("EventSource", "")).lower()
        if "cloudformation" in src or "terraform" in src:
            metrics["infrastructure"] += 1
        elif "ec2" in src or "lambda" in src or "ecs" in src:
            metrics["compute"] += 1
        elif "s3" in src or "efs" in src:
            metrics["storage"] += 1
        elif "dynamodb" in src or "rds" in src or "elasticache" in src:
            metrics["database"] += 1
        elif "iam" in src or "kms" in src or "waf" in src or "guardduty" in src:
            metrics["security"] += 1
        elif "events" in src or "states" in src:
            metrics["automation"] += 1
        elif "vpc" in src or "route53" in src or "elasticloadbalancing" in src:
            metrics["network"] += 1
        elif "cloudwatch" in src or "xray" in src:
            metrics["monitoring"] += 1

    skills = []

    def add_skill(name, count, weight=3):
        if count > 0:
            level = "Expert" if count > 30 else "Intermediate" if count > 10 else "Beginner"
            score = min(100, 20 + (count * weight))
            skills.append({"skill": name, "level": level, "score": score})

    add_skill("Infrastructure as Code", metrics["infrastructure"], 5)
    add_skill("AWS Compute & Serverless", metrics["compute"], 2)
    add_skill("Cloud Storage", metrics["storage"], 3)
    add_skill("Cloud Databases", metrics["database"], 4)
    add_skill("IAM & Security", metrics["security"], 3)
    add_skill("Automation & Orchestration", metrics["automation"], 4)
    add_skill("VPC & Networking", metrics["network"], 5)
    add_skill("Monitoring & Observability", metrics["monitoring"], 3)

    if not skills:
        skills.append({"skill": "Cloud Foundation", "level": "Beginner", "score": 25})

    achievements = []
    if metrics["infrastructure"] > 10:
        achievements.append("Infrastructure Maestro")
    if metrics["security"] > 20:
        achievements.append("Security Champion")
    if metrics["automation"] > 5:
        achievements.append("Automation Expert")
    if metrics["compute"] > 50:
        achievements.append("Compute Heavyweight")
    if len(skills) >= 5:
        achievements.append("Full Stack Cloud Engineer")

    total_events = sum(metrics.values())
    maturity = "Advanced" if total_events > 150 else "Proficient" if total_events > 50 else "Novice"

    return skills, achievements, maturity


@require_role("VIEWER")
def lambda_handler(event, context):
    if str(event.get("httpMethod", "")).upper() == "OPTIONS":
        return _response(200, "OK")
    try:
        claims = event.get("requestContext", {}).get("authorizer", {})
        tenant_id = claims.get("tenantId", DEFAULT_TENANT_ID)
        caller_email = str(claims.get("email", DEFAULT_ADMIN_EMAIL)).lower().strip()
        caller_role = str(claims.get("role", "VIEWER")).upper()

        params = event.get("queryStringParameters") or {}
        requested_user = str(params.get("userId") or "").lower().strip()
        if requested_user and requested_user != caller_email:
            if caller_role not in ("ADMIN", "TEAMOWNER", "OWNER", "SUPEROWNER"):
                return _response(403, {"message": "Cross-user skill profile access denied"})
            existing = table.get_item(Key={"userId": requested_user}).get("Item")
            if existing and existing.get("tenantId") and existing.get("tenantId") != tenant_id:
                return _response(403, {"message": "Cross-tenant skill profile access denied"})
            user_id = requested_user
        else:
            user_id = caller_email

        existing_self = table.get_item(Key={"userId": user_id}).get("Item")
        if existing_self and existing_self.get("tenantId") and existing_self.get("tenantId") != tenant_id:
            return _response(403, {"message": "Tenant mismatch on skill profile"})

        role_arn = get_tenant_role(tenant_id, user_id)
        skills, achievements, maturity = analyze_aws_activity(user_id, role_arn)

        table.put_item(
            Item={
                "userId": user_id,
                "tenantId": tenant_id,
                "skills": skills,
                "achievements": achievements,
                "operational_maturity": maturity,
                "last_analyzed": datetime.datetime.now(datetime.timezone.utc).isoformat().replace("+00:00", "Z"),
            }
        )

        return _response(
            200,
            {
                "userId": user_id,
                "tenantId": tenant_id,
                "skills": skills,
                "achievements": achievements,
                "maturity": maturity,
            },
        )
    except Exception as exc:
        return _response(500, {"error": str(exc)})
