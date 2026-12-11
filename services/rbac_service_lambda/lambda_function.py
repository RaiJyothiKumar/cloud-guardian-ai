import json
import boto3
from rbac_utils import require_min_role
from shared.aws_clients import get_resource

dynamodb = get_resource('dynamodb')
members_table = dynamodb.Table('cg_tenant_members')
users_table = dynamodb.Table('cg_users')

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

def lambda_handler(event, context):
    if event.get("httpMethod") == "OPTIONS":
        return response(200, {"message": "CORS OK"})

    method = event.get("httpMethod", "").upper()
    path = event.get("path", "").lower()
    
    # Example: GET /team requires ADMIN or OWNER
    if "team" in path:
        if method == "GET":
            authorized, claims, err = require_min_role(event, "ADMIN")
            if not authorized:
                return response(403, {"message": err})
                
            tenant_id = claims["tenantId"]
            
            try:
                res = members_table.query(
                    KeyConditionExpression=boto3.dynamodb.conditions.Key('tenantId').eq(tenant_id)
                )
                members = res.get('Items', [])
                
                # Fetch more user details (e.g. name, email) if necessary from cg_users
                # For now just return members
                return response(200, {"members": members})
            except Exception as e:
                return response(500, {"message": str(e)})

    return response(404, {"message": "Not Found"})
