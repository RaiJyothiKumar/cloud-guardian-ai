from rbac_utils import require_role, filter_items_by_tenant
import json
import uuid
from shared.aws_clients import get_resource

dynamodb = get_resource("dynamodb")
channels_table = dynamodb.Table("cg_notification_channels")

def response(code, body):
    return {
        "statusCode": code,
        "headers": {
            "Content-Type": "application/json",
            "Access-Control-Allow-Origin": "*",
            "Access-Control-Allow-Headers": "*",
            "Access-Control-Allow-Methods": "OPTIONS,GET,POST,PUT,DELETE"
        },
        "body": json.dumps(body)
    }

def process_internal_notify(event):
    body = json.loads(event.get("body", "{}"))
    alert = body.get("alert", {})
    
    tenant_id = event.get("requestContext", {}).get("authorizer", {}).get("tenantId")
    if not tenant_id:
        tenant_id = alert.get("tenantId")
        
    if not tenant_id:
        return response(400, {"message": "Tenant ID required"})
    
    # Fetch channels for this tenant
    response_data = channels_table.query(
        KeyConditionExpression="tenantId = :tid",
        ExpressionAttributeValues={":tid": tenant_id}
    )
    channels = response_data.get("Items", [])
    pushed_to = []
    import urllib.request
    for ch in channels:
        alert_sev = str(alert.get("severity", alert.get("Severity", ""))).upper()
        if ch.get("enabled") and alert_sev in ch.get("severityFilter", []):
            # Actual HTTP Push
            webhook_url = ch['config'].get('webhookUrl')
            if webhook_url and ch['type'] in ['WEBHOOK', 'SLACK']:
                payload = {
                    "text": f"🚨 Cloud Guardian Alert [{alert_sev}]",
                    "blocks": [
                        {
                            "type": "section",
                            "text": {
                                "type": "mrkdwn",
                                "text": f"*Cloud Guardian Alert [{alert_sev}]*\n*Root Cause:* {alert.get('rootCause')}\n*Affected Resources:* {', '.join(alert.get('affectedResources', []))}"
                            }
                        }
                    ]
                }
                try:
                    req = urllib.request.Request(webhook_url, data=json.dumps(payload).encode('utf-8'), headers={'Content-Type': 'application/json'})
                    urllib.request.urlopen(req, timeout=5)
                    print(f"Successfully pushed to {webhook_url}")
                    pushed_to.append(ch['channelId'])
                except Exception as e:
                    print(f"Failed to push to {webhook_url}: {str(e)}")
            else:
                print(f"Mock push to EMAIL: {ch['config'].get('email')}")
                pushed_to.append(ch['channelId'])
            
    return response(200, {"message": "Notifications dispatched", "channels": pushed_to})

@require_role("VIEWER")
def protected_handler(event, context):
    method = event.get("httpMethod", "GET")
    try:
        authorizer = event.get("requestContext", {}).get("authorizer", {})
        tenant_id = authorizer.get("tenantId")
        user_role = authorizer.get("role")
        email = authorizer.get("email")

        if not tenant_id:
            return response(400, {"message": "Tenant ID required"})

        path = event.get("path", "")
        
        # CRUD for Notification Channels
        if method == "GET":
            # List channels for tenant
            res = channels_table.query(
                KeyConditionExpression="tenantId = :tid",
                ExpressionAttributeValues={":tid": tenant_id}
            )
            return response(200, res.get("Items", []))

        # Only ADMIN or TEAMOWNER can manage channels
        if user_role not in ["ADMIN", "TEAMOWNER", "SUPEROWNER"]:
            return response(403, {"message": "Requires ADMIN role to configure notifications"})

        if method == "POST":
            body = json.loads(event.get("body", "{}"))
            channel = {
                "tenantId": tenant_id,
                "channelId": str(uuid.uuid4()),
                "type": body.get("type", "WEBHOOK"), # SLACK|TEAMS|WEBHOOK|EMAIL
                "config": body.get("config", {}),
                "severityFilter": body.get("severityFilter", ["CRITICAL", "HIGH"]),
                "digestMode": body.get("digestMode", "IMMEDIATE"),
                "enabled": body.get("enabled", True)
            }
            channels_table.put_item(Item=channel)
            return response(201, channel)
            
        if method == "PUT":
            body = json.loads(event.get("body", "{}"))
            channel_id = body.get("channelId")
            if not channel_id:
                return response(400, {"message": "channelId required"})
                
            channels_table.update_item(
                Key={"tenantId": tenant_id, "channelId": channel_id},
                UpdateExpression="SET #t = :type, config = :config, severityFilter = :sev, digestMode = :digest, enabled = :enabled",
                ExpressionAttributeNames={"#t": "type"},
                ExpressionAttributeValues={
                    ":type": body.get("type", "WEBHOOK"),
                    ":config": body.get("config", {}),
                    ":sev": body.get("severityFilter", ["CRITICAL", "HIGH"]),
                    ":digest": body.get("digestMode", "IMMEDIATE"),
                    ":enabled": body.get("enabled", True)
                }
            )
            return response(200, {"message": "Channel updated"})
            
        if method == "DELETE":
            channel_id = event.get("queryStringParameters", {}).get("channelId")
            if not channel_id:
                return response(400, {"message": "channelId required"})
                
            channels_table.delete_item(Key={"tenantId": tenant_id, "channelId": channel_id})
            return response(200, {"message": "Channel deleted"})

    except Exception as e:
        print("NOTIFICATION ERROR:", str(e))
        return response(500, {"message": "Internal server error", "error": str(e)})

def lambda_handler(event, context):
    print("NOTIFICATION EVENT:", json.dumps(event))
    method = event.get("httpMethod", "GET")
    if method == "OPTIONS":
        return response(200, {"message": "CORS OK"})
        
    path = event.get("path", "")
    
    # Internal Call: /internal/notify (Used by alert-service, not exposed to users)
    if "/internal/notify" in path and method == "POST":
        return process_internal_notify(event)
        
    # All other calls require JWT Auth
    return protected_handler(event, context)
