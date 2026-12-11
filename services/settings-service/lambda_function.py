import json
import jwt
from decimal import Decimal
from shared.aws_clients import get_resource, JWT_SECRET

# =========================
# CONFIG
# =========================

dynamodb = get_resource("dynamodb")

table = dynamodb.Table("cg_settings")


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