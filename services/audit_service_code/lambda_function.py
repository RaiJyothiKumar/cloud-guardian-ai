from rbac_utils import require_role
import json
import boto3
from boto3.dynamodb.conditions import Key
import datetime
import uuid

dynamodb = boto3.resource('dynamodb')
audit_table = dynamodb.Table('cg_audit_trail')

@require_role("VIEWER") # All authenticated users can view their own tenant's audit logs, but POSTing might require higher if it was manual, though usually the system posts.
def lambda_handler(event, context):
    method = event.get("httpMethod")
    
    if method == "OPTIONS":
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
        user = event.get("requestContext", {}).get("authorizer", {}).get("email", "system")
        
        if method == "POST":
            # Immutable append-only
            body = json.loads(event.get("body", "{}"))
            
            event_id = str(uuid.uuid4())
            timestamp = datetime.datetime.utcnow().isoformat() + "Z"
            
            # {eventId, user, tenantId, eventType, resourceType, resourceId, sourceIP, device, region, timestamp, result, risk}
            item = {
                "tenantId": tenant_id,
                "timestamp": timestamp,
                "eventId": event_id,
                "user": body.get("user", user),
                "eventType": body.get("eventType", "UNKNOWN_EVENT"),
                "resourceType": body.get("resourceType", "UNKNOWN"),
                "resourceId": body.get("resourceId", "UNKNOWN"),
                "sourceIP": body.get("sourceIP", event.get("requestContext", {}).get("identity", {}).get("sourceIp", "Unknown")),
                "device": body.get("device", "Unknown"),
                "region": body.get("region", "us-east-1"),
                "result": body.get("result", "SUCCESS"),
                "risk": body.get("risk", "LOW")
            }
            
            audit_table.put_item(Item=item)
            
            return {
                "statusCode": 201,
                "headers": {"Access-Control-Allow-Origin": "*"},
                "body": json.dumps({"message": "Audit event recorded", "eventId": event_id})
            }
            
        elif method == "GET":
            # Tenant-scoped query
            res = audit_table.query(
                KeyConditionExpression=Key('tenantId').eq(tenant_id),
                ScanIndexForward=False, # Descending
                Limit=100
            )
            items = res.get('Items', [])
            
            return {
                "statusCode": 200,
                "headers": {"Access-Control-Allow-Origin": "*"},
                "body": json.dumps({"events": items})
            }
            
        elif method in ["PUT", "DELETE", "PATCH"]:
            # Enforce immutability at API layer
            return {
                "statusCode": 405,
                "headers": {"Access-Control-Allow-Origin": "*"},
                "body": json.dumps({"message": "Method Not Allowed: Audit trail is immutable."})
            }
            
    except Exception as e:
        return {"statusCode": 500, "headers": {"Access-Control-Allow-Origin": "*"}, "body": json.dumps({"error": str(e)})}
