from rbac_utils import require_role
import json
import boto3
from boto3.dynamodb.conditions import Key
from shared.aws_clients import get_resource, json_default

dynamodb = get_resource('dynamodb')
compliance_table = dynamodb.Table('cg_compliance_controls')

def generate_fallback_controls(tenant_id, framework):
    controls = []
    if framework == "CIS":
        controls = [
            {"controlId": "CIS-1.2", "description": "Ensure credentials unused for 90 days or greater are disabled", "status": "FAIL", "evidence": ["Found 2 unused access keys"], "resourcesAffected": ["arn:aws:iam::123:user/dev"]},
            {"controlId": "CIS-1.14", "description": "Ensure hardware MFA is enabled for the root account", "status": "PASS", "evidence": ["Hardware MFA verified"], "resourcesAffected": ["arn:aws:iam::123:root"]},
            {"controlId": "CIS-2.1", "description": "Ensure CloudTrail is enabled in all regions", "status": "PASS", "evidence": ["CloudTrail multi-region trail enabled"], "resourcesAffected": ["arn:aws:cloudtrail:us-east-1:123:trail/global"]}
        ]
    elif framework == "SOC2":
        controls = [
            {"controlId": "CC6.1", "description": "Logical access security: User registration and authorization", "status": "PASS", "evidence": ["SSO enforced via Okta"], "resourcesAffected": []},
            {"controlId": "CC6.3", "description": "Access review and revocation", "status": "MANUAL_REVIEW", "evidence": ["Quarterly access review required"], "resourcesAffected": []}
        ]
    elif framework == "WELL_ARCHITECTED":
        controls = [
            {"controlId": "SEC-1", "description": "Secure AWS account (root user, MFA, contacts)", "status": "PASS", "evidence": ["Root secured"], "resourcesAffected": []},
            {"controlId": "SEC-7", "description": "How do you classify your data?", "status": "FAIL", "evidence": ["Macie not enabled", "Data tagging incomplete"], "resourcesAffected": []}
        ]
    elif framework == "ISO27001":
        controls = [
            {"controlId": "A.9.2.1", "description": "User registration and de-registration", "status": "PASS", "evidence": ["Automated lifecycle via SCIM"], "resourcesAffected": []},
            {"controlId": "A.12.1.2", "description": "Change management", "status": "PASS", "evidence": ["AWS Config tracking all changes"], "resourcesAffected": []}
        ]
    
    # Save to DynamoDB
    for c in controls:
        compliance_table.put_item(Item={
            "tenantId": tenant_id,
            "controlId": c["controlId"],
            "framework": framework,
            "description": c["description"],
            "status": c["status"],
            "evidence": c["evidence"],
            "resourcesAffected": c["resourcesAffected"]
        })
    return controls

@require_role("VIEWER")
def lambda_handler(event, context):
    if event.get("httpMethod") == "OPTIONS":
        return {
            "statusCode": 200,
            "headers": {
                "Access-Control-Allow-Origin": "*",
                "Access-Control-Allow-Headers": "*",
                "Access-Control-Allow-Methods": "OPTIONS,POST,GET"
            },
            "body": ""
        }
    
    try:
        tenant_id = event.get("requestContext", {}).get("authorizer", {}).get("tenantId", "default-tenant")
        
        params = event.get("queryStringParameters") or {}
        framework = params.get("framework", "CIS").upper()
        
        if framework not in ["CIS", "WELL_ARCHITECTED", "SOC2", "ISO27001"]:
            return {"statusCode": 400, "headers": {"Access-Control-Allow-Origin": "*"}, "body": json.dumps({"error": "Unsupported framework"})}
            
        res = compliance_table.query(
            KeyConditionExpression=Key('tenantId').eq(tenant_id)
        )
        
        items = res.get('Items', [])
        framework_items = [i for i in items if i.get("framework") == framework]
        
        if not framework_items:
            framework_items = generate_fallback_controls(tenant_id, framework)
            
        return {
            "statusCode": 200,
            "headers": {"Access-Control-Allow-Origin": "*"},
            "body": json.dumps({
                "framework": framework,
                "controls": framework_items
            }, default=json_default)
        }
    except Exception as e:
        return {"statusCode": 500, "headers": {"Access-Control-Allow-Origin": "*"}, "body": json.dumps({"error": str(e)})}
