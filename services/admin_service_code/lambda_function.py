from rbac_utils import require_role
import json
from decimal import Decimal
from shared.aws_clients import get_resource, get_client, SES_SENDER_EMAIL, APP_BASE_URL

class DecimalEncoder(json.JSONEncoder):
    def default(self, obj):
        if isinstance(obj, Decimal):
            if obj % 1 == 0:
                return int(obj)
            return float(obj)
        return super(DecimalEncoder, self).default(obj)

dynamodb = get_resource('dynamodb')

alerts_table = dynamodb.Table('cg_alerts')
users_table = dynamodb.Table('cg_users')

@require_role("ADMIN")
def lambda_handler(event, context):
    try:
        path = event.get("path", "")
        method = event.get("httpMethod", "")

        if method == "OPTIONS":
            return {
                "statusCode": 200,
                "headers": {
                    "Access-Control-Allow-Origin": "*",
                    "Access-Control-Allow-Headers": "*",
                    "Access-Control-Allow-Methods": "*"
                },
                "body": json.dumps("OK")
            }

        # =========================
        # POST /recover-account
        # =========================
        if "recover-account" in path and method == "POST":
            body = json.loads(event.get("body", "{}"))
            target_email = body.get("email", "").strip()
            if not target_email:
                return {"statusCode": 400, "headers": {"Access-Control-Allow-Origin": "*"}, "body": json.dumps({"message": "Email required"})}

            # Check if user exists
            existing = users_table.get_item(Key={"email": target_email})
            if "Item" not in existing:
                return {"statusCode": 404, "headers": {"Access-Control-Allow-Origin": "*"}, "body": json.dumps({"message": "User not found"})}

            import uuid
            from datetime import datetime, timedelta
            recovery_token = str(uuid.uuid4())
            expiry = str(datetime.utcnow() + timedelta(minutes=15))

            # Store in cg_invites for now, treating it as a general token table
            dynamodb.Table('cg_invites').put_item(
                Item={
                    "inviteToken": recovery_token,
                    "email": target_email,
                    "type": "recovery",
                    "expiresAt": expiry
                }
            )

            # Audit log
            dynamodb.Table('cg_audit_logs').put_item(
                Item={
                    "userId": target_email,
                    "timestamp": str(datetime.utcnow()),
                    "action": "EMERGENCY_RECOVERY_INITIATED",
                    "details": f"Support generated recovery link. Expires: {expiry}"
                }
            )

            # Send Email
            ses = get_client('ses')
            link = f"{APP_BASE_URL}/recover?token={recovery_token}"
            try:
                ses.send_email(
                    Source=SES_SENDER_EMAIL,
                    Destination={"ToAddresses": [target_email]},
                    Message={
                        "Subject": {"Data": "Emergency Account Recovery"},
                        "Body": {"Text": {"Data": f"Support has initiated an emergency recovery for your account.\n\nClick here to reset your password (expires in 15 mins):\n{link}\n\nIf you did not request this, please ignore."}}
                    }
                )
                email_sent = True
            except Exception as e:
                print("SES failed:", str(e))
                email_sent = False

            return {
                "statusCode": 200,
                "headers": {"Access-Control-Allow-Origin": "*"},
                "body": json.dumps({
                    "message": "Recovery token generated",
                    "token": recovery_token,
                    "emailSent": email_sent
                })
            }

        # =========================
        # GET /admin
        # =========================
        alerts = alerts_table.scan().get('Items', [])
        users = users_table.scan().get('Items', [])

        total_alerts = len(alerts)
        total_users = len(users)

        high_risk = len([a for a in alerts if a.get('level') == 'HIGH' or a.get('Severity') == 'HIGH'])

        response = {
            "total_alerts": total_alerts,
            "total_users": total_users,
            "high_risk_alerts": high_risk,
            "latest_alert": alerts[-1] if alerts else {}
        }

        return {
            "statusCode": 200,
            "headers": {
                "Access-Control-Allow-Origin": "*"
            },
            "body": json.dumps(response, cls=DecimalEncoder)
        }

    except Exception as e:
        return {
            "statusCode": 500,
            "headers": {"Access-Control-Allow-Origin": "*"},
            "body": json.dumps({"error": str(e)})
        }
