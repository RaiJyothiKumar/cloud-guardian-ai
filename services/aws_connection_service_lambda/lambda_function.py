import json
import boto3
from datetime import datetime
import os
from rbac_utils import require_min_role, check_and_increment_quota, decrement_quota
from shared.aws_clients import get_resource, get_client

dynamodb = get_resource('dynamodb')
connections_table = dynamodb.Table('cg_aws_connections')

def _mask_account_id(value):
    s = str(value or "").strip()
    if len(s) <= 4:
        return "****"
    return f"****-****-{s[-4:]}"


def _mask_role_arn(value):
    s = str(value or "").strip()
    if not s:
        return ""
    digits = "".join(ch for ch in s if ch.isdigit())
    suffix = digits[-4:] if len(digits) >= 4 else "****"
    return f"arn:aws:iam::****-****-{suffix}:role/***"


def response(status_code, body):
    return {
        "statusCode": status_code,
        "headers": {
            "Content-Type": "application/json",
            "Access-Control-Allow-Origin": "*",
            "Access-Control-Allow-Methods": "OPTIONS,POST,GET,DELETE",
            "Access-Control-Allow-Headers": "Content-Type,Authorization"
        },
        "body": json.dumps(body)
    }

def lambda_handler(event, context):
    path = event.get('requestContext', {}).get('http', {}).get('path', event.get('path', ''))
    method = event.get('requestContext', {}).get('http', {}).get('method', event.get('httpMethod', ''))

    # Handle CORS Preflight
    if method == "OPTIONS":
        return response(200, {"message": "CORS preflight successful"})

    # GET /connections
    if method == "GET" and (path == "/connections" or path.endswith("/connections")):
        is_auth, claims, err = require_min_role(event, "VIEWER")
        if not is_auth:
            return response(401, {"message": err})

        tenant_id = claims["tenantId"]

        try:
            res = connections_table.query(
                KeyConditionExpression=boto3.dynamodb.conditions.Key('tenantId').eq(tenant_id)
            )
            items = res.get('Items', [])
            if claims.get("impersonation") or claims.get("masked"):
                masked_items = []
                for item in items:
                    copy_item = dict(item)
                    copy_item["accountId"] = _mask_account_id(item.get("accountId"))
                    if "roleArn" in copy_item:
                        copy_item["roleArn"] = _mask_role_arn(item.get("roleArn"))
                    copy_item["masked"] = True
                    masked_items.append(copy_item)
                items = masked_items
            return response(200, {"connections": items, "masked": bool(claims.get("impersonation") or claims.get("masked"))})
        except Exception as e:
            return response(500, {"message": str(e)})

    # POST /connections
    if method == "POST" and (path == "/connections" or path.endswith("/connections")):
        is_auth, claims, err = require_min_role(event, "ADMIN")
        if not is_auth:
            return response(401, {"message": err})

        tenant_id = claims["tenantId"]
        email = claims["email"]
        body_str = event.get('body', '{}')
        try:
            body = json.loads(body_str)
        except:
            return response(400, {"message": "Invalid JSON body"})

        account_id = body.get("accountId")
        role_arn = body.get("roleArn")
        alias = body.get("alias", "")

        if not account_id or not role_arn:
            return response(400, {"message": "accountId and roleArn are required"})

        # Check quota
        success, quota_err = check_and_increment_quota(tenant_id, "accounts", email)
        if not success:
            return response(429, {"message": "Quota Exceeded", **quota_err})

        # Validate Role via STS
        sts_client = get_client('sts')
        status = "PENDING_VERIFICATION"
        error_msg = None
        try:
            sts_client.assume_role(
                RoleArn=role_arn,
                RoleSessionName="CloudGuardianValidation"
            )
            status = "CONNECTED"
        except Exception as e:
            error_msg = str(e)
            
            # Since the connection failed validation, we shouldn't consume the quota.
            decrement_quota(tenant_id, "accounts")
            
            return response(400, {
                "message": "IAM Role validation failed. Please ensure the Trust Policy is correct and grants Cloud Guardian access.",
                "error": error_msg,
                "status": status
            })

        # Save connection
        try:
            connections_table.put_item(
                Item={
                    "tenantId": tenant_id,
                    "accountId": account_id,
                    "roleArn": role_arn,
                    "alias": alias,
                    "status": status,
                    "createdAt": str(datetime.utcnow()),
                    "lastVerifiedAt": str(datetime.utcnow())
                }
            )
            return response(201, {"message": "AWS connection added successfully", "status": status})
        except Exception as e:
            decrement_quota(tenant_id, "accounts")
            return response(500, {"message": str(e)})

    # DELETE /connections/{accountId}
    if method == "DELETE" and "/connections/" in path:
        is_auth, claims, err = require_min_role(event, "ADMIN")
        if not is_auth:
            return response(401, {"message": err})

        tenant_id = claims["tenantId"]
        account_id = path.split("/")[-1]

        try:
            connections_table.delete_item(
                Key={
                    "tenantId": tenant_id,
                    "accountId": account_id
                }
            )
            decrement_quota(tenant_id, "accounts")
            return response(200, {"message": "Connection removed successfully"})
        except Exception as e:
            return response(500, {"message": str(e)})

    return response(404, {"message": "Not Found"})
