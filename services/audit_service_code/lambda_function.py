from rbac_utils import require_role
import json
from boto3.dynamodb.conditions import Key
import datetime
import uuid
from shared.aws_clients import get_resource, AWS_REGION, json_default

dynamodb = get_resource('dynamodb')
audit_table = dynamodb.Table('cg_audit_trail')


def _write_audit_item(tenant_id, user, body, event=None):
    event_id = str(uuid.uuid4())
    timestamp = body.get("timestamp") or (datetime.datetime.utcnow().isoformat() + "Z")
    source_ip = (
        body.get("sourceIP")
        or (event or {}).get("requestContext", {}).get("identity", {}).get("sourceIp", "Unknown")
    )
    item = {
        "tenantId": tenant_id,
        "timestamp": timestamp,
        "eventId": event_id,
        "user": body.get("user") or body.get("userId") or user,
        "eventType": body.get("eventType") or body.get("action") or "UNKNOWN_EVENT",
        "resourceType": body.get("resourceType", "UNKNOWN"),
        "resourceId": body.get("resourceId", "UNKNOWN"),
        "sourceIP": source_ip,
        "device": body.get("device", "Unknown"),
        "region": body.get("region", AWS_REGION),
        "result": str(body.get("result", "SUCCESS")).upper(),
        "risk": body.get("risk", "LOW"),
    }
    audit_table.put_item(Item=item)
    return event_id


@require_role("VIEWER") # All authenticated users can view their own tenant's audit logs, but POSTing might require higher if it was manual, though usually the system posts.
def _http_handler(event, context):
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
            event_id = _write_audit_item(tenant_id, user, body, event)
            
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
                "body": json.dumps({"events": items}, default=json_default)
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


def lambda_handler(event, context):
    """Handle both API Gateway proxy events and direct async dict payloads."""
    if isinstance(event, dict) and "httpMethod" not in event and "requestContext" not in event:
        try:
            tenant_id = event.get("tenantId", "default-tenant")
            user = event.get("userId") or event.get("user") or "system"
            event_id = _write_audit_item(tenant_id, user, event)
            return {"statusCode": 201, "body": json.dumps({"message": "Audit event recorded", "eventId": event_id})}
        except Exception as e:
            return {"statusCode": 500, "body": json.dumps({"error": str(e)})}
    return _http_handler(event, context)
