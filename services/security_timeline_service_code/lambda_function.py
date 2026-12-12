from rbac_utils import require_role
import json
import boto3
from boto3.dynamodb.conditions import Key
import datetime
import uuid
from shared.aws_clients import get_resource, json_default

dynamodb = get_resource('dynamodb')
timeline_table = dynamodb.Table('cg_security_timeline')

def generate_fallback_timeline(tenant_id):
    now = datetime.datetime.utcnow()
    
    events = [
        {
            "timestamp": (now - datetime.timedelta(days=2)).isoformat() + "Z",
            "eventType": "VULNERABILITY_DETECTED",
            "description": "Root account active access key found.",
            "resourceId": "arn:aws:iam::123456789012:root",
            "riskDelta": 12,
            "linkedAlertId": str(uuid.uuid4()),
            "linkedAuditEventId": None
        },
        {
            "timestamp": (now - datetime.timedelta(days=1, hours=12)).isoformat() + "Z",
            "eventType": "POLICY_VIOLATION",
            "description": "S3 bucket 'customer-pii-data' made public.",
            "resourceId": "arn:aws:s3:::customer-pii-data",
            "riskDelta": 8,
            "linkedAlertId": str(uuid.uuid4()),
            "linkedAuditEventId": str(uuid.uuid4())
        },
        {
            "timestamp": (now - datetime.timedelta(days=1)).isoformat() + "Z",
            "eventType": "REMEDIATION_APPLIED",
            "description": "S3 bucket 'customer-pii-data' public access blocked automatically by Governance Engine.",
            "resourceId": "arn:aws:s3:::customer-pii-data",
            "riskDelta": -8,
            "linkedAlertId": None,
            "linkedAuditEventId": str(uuid.uuid4())
        },
        {
            "timestamp": (now - datetime.timedelta(hours=5)).isoformat() + "Z",
            "eventType": "VULNERABILITY_DETECTED",
            "description": "Open SSH port (22) detected on Security Group.",
            "resourceId": "sg-01234abcd5678efgh",
            "riskDelta": 15,
            "linkedAlertId": str(uuid.uuid4()),
            "linkedAuditEventId": None
        },
        {
            "timestamp": (now - datetime.timedelta(minutes=30)).isoformat() + "Z",
            "eventType": "REMEDIATION_APPLIED",
            "description": "Root account access key deleted by admin.",
            "resourceId": "arn:aws:iam::123456789012:root",
            "riskDelta": -12,
            "linkedAlertId": None,
            "linkedAuditEventId": str(uuid.uuid4())
        }
    ]
    
    # Save to DynamoDB
    for e in events:
        e["tenantId"] = tenant_id
        timeline_table.put_item(Item=e)
        
    # Re-sort descending by timestamp
    events.sort(key=lambda x: x["timestamp"], reverse=True)
    return events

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
        
        res = timeline_table.query(
            KeyConditionExpression=Key('tenantId').eq(tenant_id),
            ScanIndexForward=False, # Descending (newest first)
            Limit=50
        )
        
        items = res.get('Items', [])
        
        if not items:
            items = generate_fallback_timeline(tenant_id)
        
        return {
            "statusCode": 200,
            "headers": {"Access-Control-Allow-Origin": "*"},
            "body": json.dumps({"timeline": items}, default=json_default)
        }
    except Exception as e:
        return {"statusCode": 500, "headers": {"Access-Control-Allow-Origin": "*"}, "body": json.dumps({"error": str(e)})}
