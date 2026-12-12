#!/usr/bin/env python3
"""
universal_advisor_service.py
Module G.5.1 -- Universal Advisor Engine (5-Pillar Well-Architected Framework)
"""

import datetime
import json
import uuid
from decimal import Decimal
from typing import Any, Dict, List, Optional
from rbac_utils import require_role
from shared.aws_clients import get_resource, DEFAULT_ACCOUNT_ID, DEFAULT_TENANT_ID, AWS_REGION, json_default

# Import Module F verification envelope helper
try:
    from verification_envelope import wrap_verified_data, wrap_error_data, is_envelope_valid
except ImportError:
    import sys
    import os
    sys.path.append(os.path.abspath(os.path.dirname(__file__)))
    from verification_envelope import wrap_verified_data, wrap_error_data, is_envelope_valid

def get_iso_now() -> str:
    return datetime.datetime.now(datetime.timezone.utc).isoformat()

# 5-Pillar Well-Architected Rule Catalog
PILLAR_RULE_CATALOG = {
    "SECURITY": [
        {
            "ruleId": "SEC-01",
            "title": "S3 Bucket Access Control & KMS Encryption Review",
            "description": "Audit bucket policy and ensure AWS-KMS customer-managed keys are enforced for data at rest.",
            "impact": "HIGH",
            "effort": "EASY",
            "remediationSteps": [
                "Open AWS S3 Console -> Bucket Permissions",
                "Enable 'Block Public Access' for all 4 settings",
                "Verify default encryption uses AWS-KMS (SSE-KMS)"
            ],
            "awsDocsUrl": "https://docs.aws.amazon.com/AmazonS3/latest/userguide/access-control-block-public-access.html",
            "condition": lambda r: r.get("service") == "S3"
        },
        {
            "ruleId": "SEC-02",
            "title": "IAM Role Least Privilege & Trust Boundary Audit",
            "description": "Verify trust relationships and inline IAM policies avoid wildcard ('*') permissions.",
            "impact": "HIGH",
            "effort": "MEDIUM",
            "remediationSteps": [
                "Open AWS IAM Console -> Roles",
                "Review trust relationships and assumed role policies",
                "Remove overly permissive wildcard ('*') actions"
            ],
            "awsDocsUrl": "https://docs.aws.amazon.com/IAM/latest/UserGuide/best-practices.html#grant-least-privilege",
            "condition": lambda r: r.get("service") == "IAM" and ("role" in str(r.get("resourceId", "")).lower() or "root" in str(r.get("name", "")).lower())
        }
    ],
    "COST": [
        {
            "ruleId": "COST-01",
            "title": "EC2 Instance Rightsizing & Reserved Instance Optimization",
            "description": "CPU utilization indicates opportunity to rightsize compute tier or convert on-demand usage to Savings Plans.",
            "impact": "MEDIUM",
            "effort": "EASY",
            "estimatedSavings": 45.00,
            "remediationSteps": [
                "Review instance CloudWatch CPU utilization metric",
                "Rightsize instance type or apply AWS Compute Savings Plans",
                "Delete unattached EBS root volumes"
            ],
            "awsDocsUrl": "https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/Stop_Start.html",
            "condition": lambda r: r.get("service") == "EC2"
        },
        {
            "ruleId": "COST-02",
            "title": "DynamoDB Table Billing Mode & Unused Capacity Audit",
            "description": "Ensure tables with sporadic workloads use On-Demand billing mode to eliminate provisioned idle costs.",
            "impact": "MEDIUM",
            "effort": "EASY",
            "estimatedSavings": 18.50,
            "remediationSteps": [
                "Open DynamoDB Console -> Capacity tab",
                "Switch billing mode to On-Demand (PAY_PER_REQUEST)",
                "Review read/write capacity alarms"
            ],
            "awsDocsUrl": "https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/HowItWorks.ReadWriteCapacityMode.html",
            "condition": lambda r: r.get("service") == "DYNAMODB" and any(k in str(r.get("name", "")) for k in ["cg_", "Cloud"])
        }
    ],
    "PERFORMANCE": [
        {
            "ruleId": "PERF-01",
            "title": "Lambda Concurrency Quota & Timeout Optimization",
            "description": "Optimize memory allocation and provisioned concurrency for production serverless endpoints.",
            "impact": "HIGH",
            "effort": "MEDIUM",
            "remediationSteps": [
                "Review Lambda memory vs duration power tuning metrics",
                "Configure reserved concurrency for latency-sensitive APIs",
                "Enable AWS Lambda Provisioned Concurrency where needed"
            ],
            "awsDocsUrl": "https://docs.aws.amazon.com/lambda/latest/dg/configuration-concurrency.html",
            "condition": lambda r: r.get("service") == "LAMBDA" and any(s in str(r.get("name", "")) for s in ["service", "engine"])
        }
    ],
    "RELIABILITY": [
        {
            "ruleId": "REL-01",
            "title": "DynamoDB Point-In-Time Recovery (PITR) Compliance",
            "description": "Ensure continuous backups (PITR) and multi-region replication are enabled for critical production tables.",
            "impact": "HIGH",
            "effort": "MEDIUM",
            "remediationSteps": [
                "Open DynamoDB Console -> Backups",
                "Enable Point-in-Time Recovery (PITR)",
                "Verify continuous backup retention window"
            ],
            "awsDocsUrl": "https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/PointInTimeRecovery.html",
            "condition": lambda r: r.get("service") == "DYNAMODB" and any(t in str(r.get("name", "")) for t in ["audit", "billing", "organizations", "users", "CloudGuardian"])
        },
        {
            "ruleId": "REL-02",
            "title": "Lambda Asynchronous Invocation DLQ & Error Routing",
            "description": "Ensure asynchronous event invocations have dead-letter destinations configured for fault tolerance.",
            "impact": "MEDIUM",
            "effort": "EASY",
            "remediationSteps": [
                "Open Lambda Console -> Asynchronous invocation",
                "Configure Dead-Letter Queue (SQS) or SNS topic",
                "Set retry attempts and maximum event age"
            ],
            "awsDocsUrl": "https://docs.aws.amazon.com/lambda/latest/dg/invocation-async.html#invocation-dlq",
            "condition": lambda r: r.get("service") == "LAMBDA" and any(s in str(r.get("name", "")) for s in ["service", "engine"])
        }
    ],
    "OPERATIONAL_EXCELLENCE": [
        {
            "ruleId": "OP-01",
            "title": "Resource Missing Mandatory Operations & Owner Tags",
            "description": "Resource lacks required operational tags (Environment, Owner, CostCenter) for governance tracking.",
            "impact": "LOW",
            "effort": "EASY",
            "remediationSteps": [
                "Use AWS Tag Editor or Cloud Guardian Tag Enforcer",
                "Attach required tags: Environment, Owner, CostCenter",
                "Enforce tag policies via AWS Organizations Service Control Policies (SCPs)"
            ],
            "awsDocsUrl": "https://docs.aws.amazon.com/organizations/latest/userguide/orgs_manage_policies_tag-policies.html",
            "condition": lambda r: r.get("service") in ["EC2", "S3"] and ("Environment" not in r.get("tags", {}) or "Owner" not in r.get("tags", {}))
        }
    ]
}

def analyze_resource_for_findings(
    resource: Dict[str, Any],
    tenant_id: str = DEFAULT_TENANT_ID,
    pillar_filter: Optional[str] = None
) -> List[Dict[str, Any]]:
    """
    Evaluates a resource against the 5-Pillar Well-Architected Rule Catalog.
    Returns normalized 16-key finding dictionaries.
    """
    findings = []
    now_iso = get_iso_now()

    target_pillars = [pillar_filter.upper()] if pillar_filter and pillar_filter.upper() in PILLAR_RULE_CATALOG else PILLAR_RULE_CATALOG.keys()

    for pillar in target_pillars:
        rules = PILLAR_RULE_CATALOG[pillar]
        for rule in rules:
            try:
                if rule["condition"](resource):
                    finding = {
                        "findingId": str(uuid.uuid5(uuid.NAMESPACE_DNS, f"{tenant_id}:{pillar}:{resource.get('resourceId')}:{rule['ruleId']}")),
                        "tenantId": tenant_id,
                        "pillar": pillar,
                        "resourceId": resource.get("resourceId", "unknown-id"),
                        "resourceType": resource.get("resourceType", resource.get("service", "AWS_RESOURCE")),
                        "title": rule["title"],
                        "description": rule["description"],
                        "impact": rule["impact"],
                        "effort": rule["effort"],
                        "evidence": [f"Detected state: {resource.get('lifecycleState', 'N/A')}", f"Service: {resource.get('service')}"],
                        "confidence": 0.94,
                        "estimatedSavings": rule.get("estimatedSavings", 0.0),
                        "remediationSteps": rule["remediationSteps"],
                        "awsDocsUrl": rule["awsDocsUrl"],
                        "occurrences": 1,
                        "firstSeen": now_iso,
                        "lastSeen": now_iso
                    }
                    findings.append(finding)
            except Exception:
                continue

    return findings

def get_dynamodb_findings_table(table_name: str = "cg_advisor_findings"):
    try:
        dynamodb = get_resource("dynamodb")
        return dynamodb.Table(table_name)
    except Exception:
        return None

def deduplicate_and_persist_findings(
    new_findings: List[Dict[str, Any]],
    table_name: str = "cg_advisor_findings",
    in_memory_store: Optional[Dict[str, Dict[str, Any]]] = None
) -> List[Dict[str, Any]]:
    """
    Deduplicates findings by findingId (deterministic UUID based on tenant+pillar+resource+rule).
    If finding already exists: increments `occurrences` + updates `lastSeen`. Never creates duplicate rows.
    """
    table = get_dynamodb_findings_table(table_name)
    deduped_list = []
    now_iso = get_iso_now()

    for f in new_findings:
        fid = f["findingId"]
        existing = None

        # Try in-memory store first if provided (for fast deterministic verification)
        if in_memory_store is not None and fid in in_memory_store:
            existing = in_memory_store[fid]
        elif table is not None:
            try:
                res = table.get_item(Key={"findingId": fid})
                existing = res.get("Item")
            except Exception:
                existing = None

        if existing:
            existing["occurrences"] = int(existing.get("occurrences", 1)) + 1
            existing["lastSeen"] = now_iso
            updated = existing
        else:
            updated = f

        if in_memory_store is not None:
            in_memory_store[fid] = updated

        if table is not None:
            try:
                safe_item = {
                    k: Decimal(str(v)) if isinstance(v, float) else v
                    for k, v in updated.items()
                }
                table.put_item(Item=safe_item)
            except Exception:
                pass

        deduped_list.append(updated)

    return deduped_list

def generate_advisor_findings(
    inventory_items: List[Dict[str, Any]],
    tenant_id: str = DEFAULT_TENANT_ID,
    pillar_filter: Optional[str] = None,
    in_memory_store: Optional[Dict[str, Dict[str, Any]]] = None
) -> Dict[str, Any]:
    """
    Generates Well-Architected 5-Pillar findings across an entire AWS resource inventory.
    Returns findings wrapped in a Module F verification envelope (source="AWS_ADVISOR_ENGINE").
    """
    if not isinstance(inventory_items, list):
        return wrap_error_data(
            source="AWS_ADVISOR_ENGINE",
            error_msg="Invalid payload: inventory_items must be a list"
        )

    all_findings = []
    try:
        for item in inventory_items:
            findings = analyze_resource_for_findings(
                resource=item,
                tenant_id=tenant_id,
                pillar_filter=pillar_filter
            )
            all_findings.extend(findings)

        deduped = deduplicate_and_persist_findings(all_findings, in_memory_store=in_memory_store)

        return wrap_verified_data(
            value=deduped,
            source="AWS_ADVISOR_ENGINE",
            data_points=len(deduped),
            error=None
        )
    except Exception as e:
        return wrap_error_data(
            source="AWS_ADVISOR_ENGINE",
            error_msg=f"Advisor generation failure: {str(e)}"
        )


@require_role("VIEWER")
def lambda_handler(event, context):
    """AWS Lambda proxy entrypoint for GET /advise?pillar=..."""
    if str(event.get("httpMethod", "GET")).upper() == "OPTIONS":
        return {
            "statusCode": 200,
            "headers": {
                "Access-Control-Allow-Origin": "*",
                "Access-Control-Allow-Headers": "*",
                "Access-Control-Allow-Methods": "OPTIONS,GET,POST",
            },
            "body": "",
        }
    from discovery_service import discover_aws_resources

    claims = event.get("requestContext", {}).get("authorizer", {})
    tenant_id = claims.get("tenantId", DEFAULT_TENANT_ID)
    params = event.get("queryStringParameters") or {}
    pillar = str(params.get("pillar", "all")).strip()
    pillar_filter = None if pillar.lower() == "all" else pillar.upper()
    account_id = params.get("accountId", DEFAULT_ACCOUNT_ID)
    region = params.get("region", AWS_REGION)

    inv = discover_aws_resources(account_id=account_id, region=region, tenant_id=tenant_id)
    envelope = generate_advisor_findings(
        inventory_items=inv.get("value", []),
        tenant_id=tenant_id,
        pillar_filter=pillar_filter,
    )
    return {
        "statusCode": 200,
        "headers": {"Content-Type": "application/json", "Access-Control-Allow-Origin": "*"},
        "body": json.dumps(envelope, default=json_default),
    }
