import os
import boto3
import json
import hashlib
from datetime import datetime
from shared.aws_clients import get_resource, JWT_SECRET as _CONFIG_JWT_SECRET

JWT_SECRET = os.environ.get("JWT_SECRET", _CONFIG_JWT_SECRET)


def decode_jwt_token(token):
    try:
        import jwt
        return jwt.decode(token, JWT_SECRET, algorithms=["HS256"])
    except Exception:
        pass
    import base64
    try:
        parts = token.split(".")
        if len(parts) >= 2:
            payload_b64 = parts[1]
            padded = payload_b64 + '=' * (4 - len(payload_b64) % 4)
            return json.loads(base64.urlsafe_b64decode(padded.encode('ascii')).decode('utf-8'))
    except Exception as e:
        print("Fallback JWT decode error:", str(e))
    return {}


dynamodb = get_resource('dynamodb')
members_table = dynamodb.Table('cg_tenant_members')
tenants_table = dynamodb.Table('cg_tenants')
rate_limits_table = dynamodb.Table('cg_rate_limits')
api_keys_table = dynamodb.Table('cg_api_keys')

ROLE_HIERARCHY = {
    "SUPEROWNER": 5,
    "OWNER": 4,
    "TEAMOWNER": 4,
    "ADMIN": 3,
    "ENGINEER": 2,
    "VIEWER": 1
}

SAAS_ADMIN_ROLES = frozenset(
    {"SUPEROWNER", "OWNER", "TEAMOWNER", "ADMIN", "SECURITY_ANALYST", "SUPPORT", "VIEW_ONLY"}
)

PLAN_LIMITS = {
    "Free": 100,
    "Pro": 1000,
    "Enterprise": -1
}

QUOTA_LIMITS = {
    "Free": {"maxAccounts": 1, "maxResources": 100, "maxAlerts": 50, "maxSessions": 3},
    "Pro": {"maxAccounts": 5, "maxResources": 500, "maxAlerts": 500, "maxSessions": 10},
    "Enterprise": {"maxAccounts": -1, "maxResources": -1, "maxAlerts": -1, "maxSessions": -1}
}

from botocore.exceptions import ClientError

def check_and_increment_quota(tenant_id, resource_type, user_email=None):
    try:
        res = tenants_table.get_item(Key={"tenantId": tenant_id})
        plan = res.get("Item", {}).get("plan", "Free")
        
        # Format the resource key to match quotas map e.g. "maxAlerts"
        max_key = "max" + resource_type.capitalize()
        quota = QUOTA_LIMITS.get(plan, QUOTA_LIMITS["Free"]).get(max_key, -1)
        
        # Bypass quota check for SUPEROWNER
        if user_email:
            try:
                users_table = dynamodb.Table('cg_users')
                user_res = users_table.get_item(Key={"email": user_email})
                if user_res.get("Item", {}).get("role") == "SUPEROWNER":
                    return True, None
            except Exception as e:
                print(f"Failed to check superowner role for quota bypass: {e}")
        
        if quota == -1:
            return True, None
            
        try:
            tenants_table.update_item(
                Key={"tenantId": tenant_id},
                UpdateExpression="ADD #usage.#res :inc",
                ConditionExpression="#usage.#res < #quotas.#max_key",
                ExpressionAttributeNames={
                    "#usage": "usage",
                    "#quotas": "quotas",
                    "#res": resource_type,
                    "#max_key": max_key
                },
                ExpressionAttributeValues={
                    ":inc": 1
                }
            )
            return True, None
        except ClientError as e:
            if e.response['Error']['Code'] == 'ConditionalCheckFailedException':
                current = res.get("Item", {}).get("usage", {}).get(resource_type, 0)
                return False, {"limit": quota, "current": int(current), "upgradeUrl": "/billing"}
            raise e
    except Exception as e:
        print(f"Quota error: {e}")
        return True, None

def decrement_quota(tenant_id, resource_type, decrement=1):
    try:
        tenants_table.update_item(
            Key={"tenantId": tenant_id},
            UpdateExpression="ADD #usage.#res :dec",
            ExpressionAttributeNames={
                "#usage": "usage",
                "#res": resource_type
            },
            ExpressionAttributeValues={
                ":dec": -decrement
            }
        )
    except Exception as e:
        print(f"Quota decrement error: {e}")

def _is_tenant_suspended(tenant_id):
    if not tenant_id:
        return False
    try:
        res = tenants_table.get_item(Key={"tenantId": tenant_id})
        status = str(res.get("Item", {}).get("status", "ACTIVE")).upper()
        return status == "SUSPENDED"
    except Exception as exc:
        print(f"Tenant status lookup error: {exc}")
        return False


def require_min_role(event, minimum_role):
    """
    Validates JWT and checks if user has the minimum required role.
    Returns: (is_authorized, claims, error_message)
    """
    headers = event.get('headers', {})
    auth_header = headers.get('Authorization', headers.get('authorization', ''))
    
    if not auth_header.startswith('Bearer '):
        return False, None, "Missing or invalid Authorization header"
        
    token = auth_header.split(' ')[1]
    
    if token.startswith("cg_live_"):
        parts = token.split("_")
        if len(parts) == 4:
            key_id = parts[2]
            secret = parts[3]
            try:
                res = api_keys_table.get_item(Key={"keyId": key_id})
                if "Item" not in res:
                    return False, None, "Invalid API Key"
                api_key = res["Item"]
                
                # Verify secret
                secret_hash = hashlib.sha256(secret.encode()).hexdigest()
                if api_key.get("keyHash") != secret_hash:
                    return False, None, "Invalid API Key signature"
                    
                if api_key.get("status") != "ACTIVE":
                    return False, None, "API Key is revoked or inactive"
                    
                # Update last used
                try:
                    api_keys_table.update_item(
                        Key={"keyId": key_id},
                        UpdateExpression="SET lastUsedAt = :now",
                        ExpressionAttributeValues={":now": str(datetime.utcnow())}
                    )
                except Exception:
                    pass
                    
                # API Keys bypass user role check and act as ADMIN for the tenant
                claims = {
                    "email": f"api-key-{key_id}",
                    "tenantId": api_key["tenantId"],
                    "role": "ADMIN"
                }
                
                # If the endpoint requires TEAMOWNER, block it since API Keys are ADMIN level
                if minimum_role == "TEAMOWNER":
                    return False, claims, "API Keys cannot perform TEAMOWNER actions"

                if _is_tenant_suspended(api_key["tenantId"]):
                    return False, claims, "Account Suspended"
                    
                return True, claims, ""
            except Exception as e:
                return False, None, f"Database error verifying API Key: {str(e)}"

    try:
        claims = decode_jwt_token(token)
    except Exception as e:
        return False, None, f"Invalid token: {str(e)}"
        
    email = claims.get('email')
    tenant_id = claims.get('tenantId')
    
    if not email or not tenant_id:
        return False, claims, "Token missing email or tenantId"
        
    # Check actual role from DB
    try:
        res = members_table.get_item(Key={"tenantId": tenant_id, "userId": email})
        if "Item" not in res:
            return False, claims, "User is not a member of this tenant"
        actual_role = res["Item"]["role"]
    except Exception as e:
        return False, claims, f"Database error verifying role: {str(e)}"
        
    actual_role_upper = str(actual_role or "").upper().strip()
    if minimum_role == "SAAS_ADMIN":
        if actual_role_upper not in SAAS_ADMIN_ROLES:
            return False, claims, "Insufficient permissions. Requires SaaS Admin role."
    else:
        user_level = ROLE_HIERARCHY.get(actual_role_upper, 0)
        min_level = ROLE_HIERARCHY.get(minimum_role, 99)

        if user_level < min_level:
            return False, claims, f"Insufficient permissions. Requires {minimum_role} role."

    path = str(event.get("path", event.get("rawPath", ""))).rstrip("/")
    is_admin_recovery = actual_role == "SUPEROWNER" and (
        path.startswith("/admin") or path.startswith("/recover-account")
    )
    if not is_admin_recovery and _is_tenant_suspended(tenant_id):
        return False, claims, "Account Suspended"
        
    return True, claims, ""

def require_role(minimum_role):
    def decorator(handler_func):
        def wrapper(event, context):
            # Skip OPTIONS for CORS
            if event.get("httpMethod") == "OPTIONS":
                return handler_func(event, context)
                
            is_auth, claims, err = require_min_role(event, minimum_role)
            if not is_auth:
                status_code = 401 if "token" in err.lower() or "missing" in err.lower() else 403
                return {
                    "statusCode": status_code,
                    "headers": {
                        "Content-Type": "application/json",
                        "Access-Control-Allow-Origin": "*"
                    },
                    "body": json.dumps({"message": err})
                }
                
            tenant_id = claims.get('tenantId')
            
            # Rate limiting
            import time
            try:
                tenant_res = tenants_table.get_item(Key={"tenantId": tenant_id})
                plan = tenant_res.get("Item", {}).get("plan", "Free")
            except:
                plan = "Free"
                
            limit = PLAN_LIMITS.get(plan, 100)
            is_allowed = True
            rl_limit = "unlimited"
            rl_remaining = "unlimited"
            
            if limit != -1:
                current_minute = int(time.time() / 60)
                minute_id = f"{tenant_id}#{current_minute}"
                
                try:
                    res = rate_limits_table.update_item(
                        Key={"tenantMinuteId": minute_id},
                        UpdateExpression="ADD requestCount :inc SET expireAt = if_not_exists(expireAt, :exp)",
                        ExpressionAttributeValues={
                            ":inc": 1,
                            ":exp": int(time.time()) + 120
                        },
                        ReturnValues="UPDATED_NEW"
                    )
                    current_count = int(res.get("Attributes", {}).get("requestCount", 1))
                except Exception as e:
                    print(f"Rate limit DB error: {e}")
                    current_count = 1
                    
                rl_limit = str(limit)
                rl_remaining = str(max(0, limit - current_count))
                is_allowed = current_count <= limit
                
            rl_headers = {
                "X-RateLimit-Limit": rl_limit,
                "X-RateLimit-Remaining": rl_remaining
            }
            
            if not is_allowed:
                headers = {
                    "Content-Type": "application/json",
                    "Access-Control-Allow-Origin": "*"
                }
                headers.update(rl_headers)
                return {
                    "statusCode": 429,
                    "headers": headers,
                    "body": json.dumps({"message": "Rate limit exceeded"})
                }

            # Inject claims into event for downstream use
            event["requestContext"] = event.get("requestContext", {})
            event["requestContext"]["authorizer"] = claims
            
            response = handler_func(event, context)
            
            if isinstance(response, dict):
                response["headers"] = response.get("headers", {})
                response["headers"].update(rl_headers)
                
            return response
        return wrapper
    return decorator

def require_tenant_match(item, jwt_tenant_id, user_role=None):
    """
    Module D.1 Shared Function:
    Validates that a single DynamoDB item belongs to the requested JWT tenant.
    Returns True if matches or if user is SUPEROWNER.
    """
    if not item:
        return True
    if user_role == "SUPEROWNER":
        return True
    item_tenant = item.get("tenantId", "tenant-default-org")
    return item_tenant == jwt_tenant_id

def filter_items_by_tenant(items, jwt_tenant_id, user_role=None):
    """
    Module D.1 Shared Function:
    Filters a list of DynamoDB items so that only items matching jwt_tenant_id are returned.
    """
    if not items:
        return []
    if user_role == "SUPEROWNER":
        return items
    result = []
    for it in items:
        if it.get("tenantId", "tenant-default-org") == jwt_tenant_id:
            result.append(it)
    return result
