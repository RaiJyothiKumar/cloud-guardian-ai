from rbac_utils import require_role
import json
import datetime
from shared.aws_clients import get_resource, DEFAULT_ADMIN_EMAIL, json_default

dynamodb = get_resource('dynamodb')
sessions_table = dynamodb.Table('cg_sessions')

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
        authorizer_email = event.get('requestContext', {}).get('authorizer', {}).get('email', DEFAULT_ADMIN_EMAIL)
        user_email = (event.get('queryStringParameters') or {}).get('email', authorizer_email) or authorizer_email

        sessions = []
        try:
            # Query/scan cg_sessions matching userId or email
            res = sessions_table.scan()
            for item in res.get('Items', []):
                if item.get('userId') == user_email or item.get('email') == user_email:
                    sessions.append(item)
        except Exception as e:
            print("DB Scan Error:", e)

        # Derive session from current request context if DB has no records (labeled per Rule 2)
        if not sessions:
            ip = event.get('requestContext', {}).get('identity', {}).get('sourceIp', 'Unknown')
            user_agent = event.get('requestContext', {}).get('identity', {}).get('userAgent', 'Unknown')
            
            # Parse user agent for device info
            device_type = "Desktop" if "Windows" in user_agent or "Macintosh" in user_agent else "Mobile" if "Mobile" in user_agent or "Android" in user_agent else "Unknown"
            browser = "Chrome" if "Chrome" in user_agent else "Firefox" if "Firefox" in user_agent else "Safari" if "Safari" in user_agent else "Unknown"
            
            sessions.append({
                "sessionId": "current-request",
                "ip": ip,
                "device": f"{device_type} ({browser})",
                "browser": browser,
                "location": "Current Request",
                "trust_score": 0,
                "status": "UNVERIFIED",
                "last_active": datetime.datetime.utcnow().isoformat(),
                "source": "current_request"
            })

        overall_trust = sum(float(s.get('trust_score', 0)) for s in sessions) / len(sessions) if sessions else 0
        overall_status = "SECURE" if overall_trust >= 80 else "WARNING" if overall_trust >= 50 else "CRITICAL"

        return {
            "statusCode": 200,
            "headers": {"Access-Control-Allow-Origin": "*"},
            "body": json.dumps({
                "overall_trust_score": round(overall_trust, 1),
                "status": overall_status,
                "active_sessions": sessions
            }, default=json_default)
        }
    except Exception as e:
        return {
            "statusCode": 500,
            "headers": {"Access-Control-Allow-Origin": "*"},
            "body": json.dumps({"error": str(e)})
        }

