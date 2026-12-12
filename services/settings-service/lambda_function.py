import datetime
import json
import jwt
from decimal import Decimal
from shared.aws_clients import get_resource, JWT_SECRET, DEFAULT_TENANT_ID, json_default, write_audit_event
from shared.policy_store import rollback_governance_policy
from rbac_utils import require_min_role

# =========================
# CONFIG
# =========================

dynamodb = get_resource("dynamodb")

table = dynamodb.Table("cg_settings")
tenants_table = dynamodb.Table("cg_tenants")


# =========================
# RESPONSE
# =========================

def response(code, body):

    return {
        "statusCode": code,
        "headers": {
            "Content-Type": "application/json",
            "Access-Control-Allow-Origin": "*",
            "Access-Control-Allow-Headers": "*",
            "Access-Control-Allow-Methods": "OPTIONS,GET,POST"
        },
        "body": json.dumps(body)
    }


# =========================
# DECIMAL FIX
# =========================

class DecimalEncoder(json.JSONEncoder):

    def default(self, obj):

        if isinstance(obj, Decimal):

            return float(obj)

        return super().default(obj)


# =========================
# JWT VERIFY
# =========================

def verify_token(event):

    headers = event.get("headers", {})

    auth_header = headers.get(
        "Authorization",
        headers.get("authorization", "")
    )

    if not auth_header:

        return None

    try:

        token = auth_header.replace(
            "Bearer ",
            ""
        )

        decoded = jwt.decode(
            token,
            JWT_SECRET,
            algorithms=["HS256"]
        )

        return decoded

    except Exception as e:

        print("JWT ERROR:", str(e))

        return None


# =========================
# MAIN
# =========================

def lambda_handler(event, context):

    try:

        print("EVENT:", json.dumps(event))

        # =========================
        # VERIFY JWT
        # =========================

        user = verify_token(event)

        if not user:

            return response(401, {
                "message": "Unauthorized"
            })

        # =========================
        # METHOD + PATH
        # =========================

        method = event.get(
            "httpMethod",
            ""
        )

        path = event.get(
            "path",
            ""
        )

        # =========================
        # CORS
        # =========================

        if method == "OPTIONS":

            return response(200, {
                "message": "CORS OK"
            })

        # =========================
        # SAVE SETTINGS
        # =========================

        if path.endswith("/settings") and method == "POST":

            body = {}

            if event.get("body"):

                if isinstance(event["body"], str):

                    body = json.loads(
                        event["body"]
                    )

                else:

                    body = event["body"]

            email = body.get(
                "email",
                ""
            ).lower().strip()

            if not email:

                return response(400, {
                    "message": "Email required"
                })

            item = {

                "email": email,

                "threshold": int(
                    body.get("threshold", 80)
                ),

                "autoStop": bool(
                    body.get("autoStop", True)
                ),

                "safeMode": bool(
                    body.get("safeMode", True)
                )
            }

            print("SAVING:", item)

            table.update_item(
                Key={"email": email},
                UpdateExpression="SET threshold = :t, autoStop = :a, safeMode = :s",
                ExpressionAttributeValues={
                    ":t": item["threshold"],
                    ":a": item["autoStop"],
                    ":s": item["safeMode"],
                },
            )

            return response(200, {
                "message": "Settings saved",
                "data": item
            })

        # =========================
        # GET SETTINGS
        # =========================

        if path.endswith("/settings") and method == "GET":

            params = event.get(
                "queryStringParameters"
            ) or {}

            email = params.get(
                "email",
                ""
            ).lower().strip()

            if not email:

                return response(400, {
                    "message": "Email required"
                })

            result = table.get_item(
                Key={
                    "email": email
                }
            )

            print("RESULT:", result)

            if "Item" in result:

                return {
                    "statusCode": 200,
                    "headers": {
                        "Content-Type": "application/json",
                        "Access-Control-Allow-Origin": "*"
                    },
                    "body": json.dumps(
                        result["Item"],
                        cls=DecimalEncoder
                    )
                }

            # DEFAULT SETTINGS

            return response(200, {

                "email": email,
                "threshold": 80,
                "autoStop": True,
                "safeMode": True
            })

        # =========================
        # POLICY ROLLBACK (Module M.4)
        # =========================

        if path.rstrip("/").endswith("/settings/rollback") and method == "POST":
            ok, claims, err = require_min_role(event, "ADMIN")
            if not ok:
                return response(403, {"message": err})
            params = event.get("queryStringParameters") or {}
            body = {}
            if event.get("body"):
                body = json.loads(event["body"]) if isinstance(event["body"], str) else event["body"]
            service = params.get("service") or body.get("service")
            target_ts = params.get("to") or body.get("to")
            tenant_id = claims.get("tenantId", DEFAULT_TENANT_ID)
            actor = claims.get("email", user.get("email", "admin"))
            source_ip = event.get("requestContext", {}).get("identity", {}).get("sourceIp", "Unknown")
            try:
                restored = rollback_governance_policy(tenant_id, service, target_ts, actor, source_ip)
            except ValueError as exc:
                return response(400, {"message": str(exc)})
            if not restored:
                return response(404, {"message": "Policy snapshot not found"})
            return {
                "statusCode": 200,
                "headers": {
                    "Content-Type": "application/json",
                    "Access-Control-Allow-Origin": "*",
                },
                "body": json.dumps({"message": "Settings policy rolled back.", "policy": restored}, default=json_default),
            }

        # =========================
        # SUPPORT ACCESS CONSENT (Module O.12)
        # =========================

        if path.rstrip("/").endswith("/settings/support-access") and method == "GET":
            ok, claims, err = require_min_role(event, "VIEWER")
            if not ok:
                return response(401, {"message": err})
            tenant_id = claims.get("tenantId", DEFAULT_TENANT_ID)
            item = tenants_table.get_item(Key={"tenantId": tenant_id}).get("Item") or {}
            granted = bool(item.get("supportAccessGranted", False))
            expires_at = str(item.get("supportAccessExpiresAt", ""))
            active = False
            if granted and expires_at:
                try:
                    exp_dt = datetime.datetime.fromisoformat(expires_at.replace("Z", "+00:00"))
                    active = exp_dt > datetime.datetime.now(datetime.timezone.utc)
                except Exception:
                    active = False
            return response(
                200,
                {
                    "tenantId": tenant_id,
                    "supportAccessGranted": active,
                    "supportAccessExpiresAt": expires_at if active else "",
                    "supportAccessGrantedBy": str(item.get("supportAccessGrantedBy", "")) if active else "",
                },
            )

        if path.rstrip("/").endswith("/settings/support-access") and method == "POST":
            ok, claims, err = require_min_role(event, "ADMIN")
            if not ok:
                return response(403, {"message": err})
            body = {}
            if event.get("body"):
                body = json.loads(event["body"]) if isinstance(event["body"], str) else event["body"]
            granted = bool(body.get("granted", True))
            tenant_id = claims.get("tenantId", DEFAULT_TENANT_ID)
            actor = claims.get("email", user.get("email", "admin"))
            now_utc = datetime.datetime.now(datetime.timezone.utc)
            expires_at = (now_utc + datetime.timedelta(hours=24)).isoformat().replace("+00:00", "Z") if granted else ""
            tenants_table.update_item(
                Key={"tenantId": tenant_id},
                UpdateExpression="SET supportAccessGranted = :g, supportAccessExpiresAt = :e, supportAccessGrantedBy = :b",
                ExpressionAttributeValues={
                    ":g": granted,
                    ":e": expires_at,
                    ":b": actor if granted else "",
                },
            )
            write_audit_event(
                tenant_id=tenant_id,
                user=actor,
                event_type="SUPPORT_ACCESS_GRANTED" if granted else "SUPPORT_ACCESS_REVOKED",
                resource_type="TENANT",
                resource_id=tenant_id,
                risk="MEDIUM",
                extra={"expiresAt": expires_at},
            )
            return response(
                200,
                {
                    "message": "24-hour Support Access consent granted." if granted else "Support Access consent revoked.",
                    "tenantId": tenant_id,
                    "supportAccessGranted": granted,
                    "supportAccessExpiresAt": expires_at,
                    "supportAccessGrantedBy": actor if granted else "",
                },
            )

        # =========================
        # UNKNOWN ROUTE
        # =========================

        return response(404, {
            "message": "Route not found"
        })

    except Exception as e:

        print("SETTINGS ERROR:", str(e))

        return response(500, {
            "message": "Internal server error",
            "error": str(e)
        })