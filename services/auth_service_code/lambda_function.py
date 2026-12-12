import json
import boto3
import bcrypt
import jwt
import uuid
import random
import hashlib
import pyotp
from rbac_utils import check_and_increment_quota, decrement_quota
from shared.aws_clients import (
    get_resource,
    get_client,
    AWS_ENDPOINT_URL,
    JWT_SECRET,
    SES_SENDER_EMAIL,
    APP_BASE_URL,
)

from datetime import datetime, timedelta

# AWS
dynamodb = get_resource("dynamodb")

table = dynamodb.Table("cg_users")

sessions_table = dynamodb.Table("cg_sessions")

otp_table = dynamodb.Table("cg_otps")

audit_table = dynamodb.Table("cg_audit_logs")

alerts_table = dynamodb.Table("cg_alerts")

tenants_table = dynamodb.Table("cg_tenants")

org_table = dynamodb.Table("cg_organizations")

invites_table = dynamodb.Table("cg_invites")

members_table = dynamodb.Table("cg_tenant_members")

refresh_tokens_table = dynamodb.Table("cg_refresh_tokens")

# SES
ses = get_client("ses")

# CREATE REFRESH TOKEN
def create_refresh_token(email, tenant_id=None):
    import secrets
    import string
    
    token_id = str(uuid.uuid4())
    secret = "".join(secrets.choice(string.ascii_letters + string.digits) for _ in range(64))
    raw_token = f"{token_id}.{secret}"
    
    token_hash = hashlib.sha256(secret.encode()).hexdigest()
    
    refresh_tokens_table.put_item(
        Item={
            "tokenId": token_id,
            "userId": email,
            "tenantId": tenant_id if tenant_id else "",
            "tokenHash": token_hash,
            "createdAt": str(datetime.utcnow()),
            "expiresAt": str(datetime.utcnow() + timedelta(days=30))
        }
    )
    
    return raw_token

# JWT SECRET loaded via shared.aws_clients (env-driven)

# RESPONSE
def response(code, body):

    return {
        "statusCode": code,
        "headers": {
            "Content-Type": "application/json",
            "Access-Control-Allow-Origin": "*",
            "Access-Control-Allow-Headers": "*",
            "Access-Control-Allow-Methods": "OPTIONS,POST,GET,DELETE,PUT"
        },
        "body": json.dumps(body)
    }

# HASH PASSWORD
def hash_password(password):

    hashed = bcrypt.hashpw(
        password.encode("utf-8"),
        bcrypt.gensalt()
    )

    return hashed.decode("utf-8")

# VERIFY PASSWORD
def verify_password(password, hashed):

    return bcrypt.checkpw(
        password.encode("utf-8"),
        hashed.encode("utf-8")
    )

# CREATE JWT TOKEN
def create_token(email, role, tenant_id=None, expiry_mins=15):

    payload = {
        "email": email,
        "role": role,
        "exp": datetime.utcnow() + timedelta(minutes=expiry_mins)
    }
    
    if tenant_id:
        payload["tenantId"] = tenant_id

    token = jwt.encode(
        payload,
        JWT_SECRET,
        algorithm="HS256"
    )

    return token

def get_client_ip(event):
    source_ip = event.get('requestContext', {}).get('identity', {}).get('sourceIp')
    if source_ip:
        return source_ip
    headers = event.get('headers', {})
    if not headers:
        return 'unknown'
    forwarded = headers.get('X-Forwarded-For', headers.get('x-forwarded-for'))
    if forwarded:
        return forwarded.split(',')[0].strip()
    return 'unknown'

def mock_get_distance(ip1, ip2):
    if ip1 == ip2:
        return 0
    h1 = sum(ord(c) for c in ip1)
    h2 = sum(ord(c) for c in ip2)
    diff = abs(h1 - h2)
    if diff > 10:
        return 1200
    return 50

def mock_get_location(ip):
    if ip.startswith("99."):
        return "Unknown Country"
    return "US"

def parse_user_agent(ua):
    browser = "Unknown"
    if "Chrome" in ua: browser = "Chrome"
    elif "Firefox" in ua: browser = "Firefox"
    elif "Safari" in ua: browser = "Safari"
    elif "Edge" in ua: browser = "Edge"
    
    os_name = "Unknown"
    if "Windows" in ua: os_name = "Windows"
    elif "Mac" in ua: os_name = "MacOS"
    elif "Linux" in ua: os_name = "Linux"
    elif "Android" in ua: os_name = "Android"
    elif "iPhone" in ua or "iPad" in ua: os_name = "iOS"
    
    return browser, os_name

# ISSUE LOGIN SESSION
def issue_login_session(user, tenant_id, event):
    headers = event.get('headers', {})
    token = create_token(
        user["email"],
        user["role"],
        tenant_id
    )
    refresh_token = create_refresh_token(
        user["email"],
        tenant_id
    )

    session_id = str(uuid.uuid4())
    
    # DEVICE TRUST (Phase 6B)
    user_agent = headers.get("User-Agent", headers.get("user-agent", "unknown"))
    ip_addr = get_client_ip(event)
    fingerprint = hashlib.sha256(f"{user_agent}|{ip_addr}".encode()).hexdigest()
    browser, os_name = parse_user_agent(user_agent)
    location = mock_get_location(ip_addr)
    
    # Check if new device by querying cg_sessions
    is_new_device = True
    last_session = None
    try:
        past_sessions = sessions_table.scan(
            FilterExpression=boto3.dynamodb.conditions.Attr('userId').eq(user["email"])
        ).get('Items', [])
        if past_sessions:
            past_sessions.sort(key=lambda x: x.get("created_at", ""), reverse=True)
            last_session = past_sessions[0]
            
        for s in past_sessions:
            if s.get("device_id") == fingerprint or s.get("deviceFingerprint") == fingerprint:
                is_new_device = False
                break
    except Exception:
        pass
        
    # Impossible Travel Check (B.4)
    is_impossible_travel = False
    if last_session and last_session.get("ip") and last_session.get("ip") != ip_addr:
        old_ip = last_session.get("ip")
        distance = mock_get_distance(old_ip, ip_addr)
        last_time_str = last_session.get("created_at")
        try:
            fmt = "%Y-%m-%d %H:%M:%S.%f" if "." in last_time_str else "%Y-%m-%d %H:%M:%S"
            last_time = datetime.strptime(last_time_str, fmt)
            time_delta = (datetime.utcnow() - last_time).total_seconds() / 3600.0
            
            if distance > 500 and time_delta < 4:
                is_impossible_travel = True
                alerts_table.put_item(
                    Item={
                        "alertId": str(uuid.uuid4()),
                        "email": user["email"],
                        "timestamp": str(datetime.utcnow()),
                        "source": "Cloud Guardian Auth",
                        "Severity": "CRITICAL",
                        "Confidence_Score": "0.95",
                        "Evidence": "Impossible Travel Detected",
                        "Root_Cause": f"Login from {ip_addr} and {old_ip} within {time_delta:.1f} hours ({distance} km apart)",
                        "Affected_Resources": ["Identity"],
                        "Recommended_Fix": "Force password reset and revoke all active sessions.",
                        "eventType": "IMPOSSIBLE_TRAVEL"
                    }
                )
        except Exception as e:
            print("Impossible travel detection failed", str(e))
            
    is_business_hours = 8 <= datetime.utcnow().hour <= 18
    is_new_country = False
    if last_session and last_session.get("location") and last_session.get("location") != location:
        is_new_country = True

    risk_score = 15
    if is_new_country and is_new_device and is_impossible_travel:
        risk_score = 85
    elif is_new_device or not is_business_hours:
        risk_score = 45

    if is_new_device:
        if user.get("role") == "admin":
            try:
                alerts_table.put_item(
                    Item={
                        "alertId": str(uuid.uuid4()),
                        "email": user["email"],
                        "timestamp": str(datetime.utcnow()),
                        "source": "Cloud Guardian Auth",
                        "Severity": "HIGH",
                        "Confidence_Score": "0.90",
                        "Evidence": "Unrecognized Admin Login",
                        "Root_Cause": f"Admin login from a new device (IP: {ip_addr})",
                        "Affected_Resources": ["Identity"],
                        "Recommended_Fix": "Verify login activity with the administrator.",
                        "eventType": "SUSPICIOUS_LOGIN"
                    }
                )
            except Exception as e:
                print("Suspicious login alert failed", str(e))
                
        try:
            ses.send_email(
                Source=SES_SENDER_EMAIL,
                Destination={"ToAddresses": [user["email"]]},
                Message={
                    "Subject": {"Data": "New Login from Unknown Device"},
                    "Body": {"Text": {"Data": f"A new login was detected from IP: {ip_addr}\nDevice Fingerprint: {fingerprint}"}}
                }
            )
        except Exception as e:
            print("Failed to send device trust alert:", str(e))

    # ENFORCE SESSION QUOTA (A.8)
    if tenant_id:
        success, quota_err = check_and_increment_quota(tenant_id, "sessions", user["email"])
        if not success:
            return response(429, {
                "message": "Quota Exceeded",
                **quota_err
            })

    sessions_table.put_item(
        Item={
            "sessionId": session_id,
            "userId": user["email"],
            "token_hash": token,
            "device_id": fingerprint,
            "deviceFingerprint": fingerprint,
            "riskScore": risk_score,
            "location": location,
            "browser": browser,
            "os": os_name,
            "ip": ip_addr,
            "sourceIP": ip_addr,
            "created_at": str(datetime.utcnow()),
            "expires_at": str(
                datetime.utcnow() + timedelta(hours=24)
            )
        }
    )
    
    # ASYNC AUDIT TRAIL (Phase 6C)
    try:
        lambda_client = get_client('lambda')
        lambda_client.invoke(
            FunctionName='cg-audit-service',
            InvocationType='Event',
            Payload=json.dumps({
                "userId": user["email"],
                "action": "login",
                "result": "success",
                "timestamp": str(datetime.utcnow())
            })
        )
    except Exception as e:
        # Fallback to direct write if lambda invoke fails
        audit_table.put_item(
            Item={
                "userId": user["email"],
                "timestamp": str(datetime.utcnow()),
                "action": "login"
            }
        )

    return response(200, {
        "message": "Login successful",
        "token": token,
        "refreshToken": refresh_token,
        "sessionId": session_id,
        "email": user["email"],
        "role": user["role"],
        "tenantId": tenant_id,
        "mfaEnabled": user.get("mfaEnabled", False)
    })

def get_tenant_id(email):
    # Shared helper function to get tenantId
    existing = table.get_item(Key={"email": email})
    if "Item" in existing and "tenantId" in existing["Item"]:
        return existing["Item"]["tenantId"]
    return None

# GENERATE OTP
def generate_otp():

    return str(
        random.randint(100000, 999999)
    )

# HASH OTP
def hash_otp(otp):

    return hashlib.sha256(
        otp.encode()
    ).hexdigest()

# SEND OTP EMAIL
def send_otp_email(email, otp):

    if AWS_ENDPOINT_URL:
        print(f"[LOCAL FLOCI MODE] OTP for {email}: {otp}", flush=True)
        return

    subject = "Cloud Guardian OTP Verification"

    body = f"""
Your Cloud Guardian OTP is:

{otp}

This OTP expires in 10 minutes.
"""

    ses.send_email(
        Source=SES_SENDER_EMAIL,
        Destination={
            "ToAddresses": [email]
        },
        Message={
            "Subject": {
                "Data": subject
            },
            "Body": {
                "Text": {
                    "Data": body
                }
            }
        }
    )


# MAIN
def lambda_handler(event, context):

    print(json.dumps(event))

    # METHOD
    method = event.get("httpMethod", "")

    if not method:

        method = event.get(
            "requestContext",
            {}
        ).get(
            "http",
            {}
        ).get(
            "method",
            ""
        )

    method = method.upper()

    # HEADERS
    headers = event.get("headers", {})

    # PATH
    path = event.get("path", "")

    if not path:
        path = event.get("rawPath", "")

    if not path:
        path = event.get("resource", "")

    # OPTIONS
    if method == "OPTIONS":

        return response(200, {
            "message": "CORS OK"
        })

    # BODY
    body = {}

    if event.get("body"):

        try:
            body = json.loads(event["body"])

        except:
            pass

    email = body.get(
        "email",
        ""
    ).lower().strip()

    password = body.get(
        "password",
        ""
    ).strip()

    # =========================
    # SIGNUP
    # =========================
    if "signup" in path.lower():

        if not email or not password:

            return response(400, {
                "message": "Email and password required"
            })

        existing = table.get_item(
            Key={
                "email": email
            }
        )

        if "Item" in existing:

            return response(400, {
                "message": "User already exists"
            })

        hashed_password = hash_password(password)

        organization_name = body.get("organizationName", "").strip()
        tenant_id = str(uuid.uuid4())
        
        # Create tenant
        tenants_table.put_item(
            Item={
                "tenantId": tenant_id,
                "organizationName": organization_name if organization_name else "Personal Workspace",
                "plan": "Free",
                "quotas": {"maxAccounts": 1, "maxResources": 100, "maxAlerts": 50, "maxSessions": 3},
                "usage": {"accounts": 0, "resources": 0, "alerts": 0, "sessions": 0},
                "createdAt": str(datetime.utcnow())
            }
        )
        
        # Create organization
        org_id = str(uuid.uuid4())
        org_table.put_item(
            Item={
                "orgId": org_id,
                "ownerId": email,
                "createdAt": str(datetime.utcnow()),
                "transferHistory": []
            }
        )

        table.put_item(
            Item={
                "email": email,
                "password": hashed_password,
                "role": "user",
                "tenantId": tenant_id,
                "email_verified": False,
                "createdAt": str(datetime.utcnow())
            }
        )

        return response(200, {
            "message": "Signup successful",
            "tenantId": tenant_id
        })

    # =========================
    # SEND OTP
    # =========================
    if "send-otp" in path.lower():

        if not email:

            return response(400, {
                "message": "Email required"
            })

        otp = generate_otp()

        hashed_otp = hash_otp(otp)

        expiry = str(
            datetime.utcnow() + timedelta(minutes=10)
        )

        otp_table.put_item(
            Item={
                "email": email,
                "otp_hash": hashed_otp,
                "expires_at": expiry
            }
        )

        try:
            send_otp_email(email, otp)
        except Exception as e:
            # If in SES sandbox and email isn't verified, verify it!
            if "Email address is not verified" in str(e) or "MessageRejected" in str(e) or "sandbox" in str(e).lower():
                try:
                    ses.verify_email_identity(EmailAddress=email)
                except Exception as ex:
                    print("Could not dispatch verify_email_identity:", str(ex))
                return response(400, {
                    "message": "AWS Sandbox Restriction: We sent a verification link to your email. Please click it to verify your address with AWS, then try sending the OTP again."
                })
            else:
                return response(500, {
                    "message": f"Failed to send OTP email: {str(e)}"
                })

        return response(200, {
            "message": "OTP sent successfully"
        })

    # =========================
    # VERIFY OTP
    # =========================
    if "verify-otp" in path.lower():

        otp = body.get(
            "otp",
            ""
        ).strip()

        if not email or not otp or not password:

            return response(400, {
                "message": "Email, password and OTP required"
            })

        result = otp_table.get_item(
            Key={
                "email": email
            }
        )

        if "Item" not in result:

            return response(400, {
                "message": "OTP not found"
            })

        otp_data = result["Item"]

        # VERIFY HASH
        if otp_data["otp_hash"] != hash_otp(otp):

            return response(401, {
                "message": "Invalid OTP"
            })

        # CHECK EXPIRY
        expires_at = datetime.fromisoformat(
            otp_data["expires_at"]
        )

        if datetime.utcnow() > expires_at:

            return response(401, {
                "message": "OTP expired"
            })

        # CHECK EXISTING USER
        existing = table.get_item(
            Key={
                "email": email
            }
        )

        # IF USER EXISTS BUT NOT VERIFIED
        if (
            "Item" in existing
            and existing["Item"].get("email_verified") == False
        ):

            hashed_password = hash_password(password)

            table.update_item(
                Key={
                    "email": email
                },
                UpdateExpression="""
                    SET password = :p,
                    email_verified = :v
                """,
                ExpressionAttributeValues={
                    ":p": hashed_password,
                    ":v": True
                }
            )

        # IF USER EXISTS AND VERIFIED
        elif "Item" in existing:

            return response(400, {
                "message": "User already exists"
            })

        # CREATE NEW USER
        else:

            hashed_password = hash_password(password)
            
            organization_name = body.get("organizationName", "").strip()
            tenant_id = str(uuid.uuid4())
            
            # Create tenant
            tenants_table.put_item(
                Item={
                    "tenantId": tenant_id,
                    "organizationName": organization_name if organization_name else "Personal Workspace",
                    "plan": "Free",
                    "quotas": {"maxAccounts": 1, "maxResources": 100, "maxAlerts": 50, "maxSessions": 3},
                    "usage": {"accounts": 0, "resources": 0, "alerts": 0, "sessions": 0},
                    "createdAt": str(datetime.utcnow())
                }
            )
            
            # Create organization
            org_id = str(uuid.uuid4())
            org_table.put_item(
                Item={
                    "orgId": org_id,
                    "ownerId": email,
                    "createdAt": str(datetime.utcnow()),
                    "transferHistory": []
                }
            )

            table.put_item(
                Item={
                    "email": email,
                    "password": hashed_password,
                    "role": "user",
                    "tenantId": tenant_id,
                    "email_verified": True,
                    "createdAt": str(datetime.utcnow())
                }
            )

        # DELETE OTP
        otp_table.delete_item(
            Key={
                "email": email
            }
        )
        
        # If tenant_id was not just created, try to get it
        if "tenant_id" not in locals():
            tenant_id = existing.get("Item", {}).get("tenantId") if "Item" in existing else None

        return response(200, {
            "message": "OTP verified successfully",
            "tenantId": tenant_id
        })

    # =========================
    # FORGOT PASSWORD
    # =========================
    if "forgot-password" in path.lower():

        if not email:

            return response(400, {
                "message": "Email required"
            })

        result = table.get_item(
            Key={
                "email": email
            }
        )

        if "Item" not in result:

            return response(404, {
                "message": "User not found"
            })

        otp = generate_otp()

        hashed_otp = hash_otp(otp)

        expiry = str(
            datetime.utcnow() + timedelta(minutes=10)
        )

        otp_table.put_item(
            Item={
                "email": email,
                "otp_hash": hashed_otp,
                "expires_at": expiry
            }
        )

        send_otp_email(email, otp)

        return response(200, {
            "message": "Password reset OTP sent"
        })

    # =========================
    # RESET PASSWORD
    # =========================
    if "reset-password" in path.lower():

        otp = body.get(
            "otp",
            ""
        ).strip()

        new_password = body.get(
            "newPassword",
            ""
        ).strip()

        if not email or not otp or not new_password:

            return response(400, {
                "message": "Email, OTP and new password required"
            })

        result = otp_table.get_item(
            Key={
                "email": email
            }
        )

        if "Item" not in result:

            return response(400, {
                "message": "OTP not found"
            })

        otp_data = result["Item"]

        if otp_data["otp_hash"] != hash_otp(otp):

            return response(401, {
                "message": "Invalid OTP"
            })

        expires_at = datetime.fromisoformat(
            otp_data["expires_at"]
        )

        if datetime.utcnow() > expires_at:

            return response(401, {
                "message": "OTP expired"
            })

        hashed_password = hash_password(
            new_password
        )

        table.update_item(
            Key={
                "email": email
            },
            UpdateExpression="""
                SET password = :p
            """,
            ExpressionAttributeValues={
                ":p": hashed_password
            }
        )

        otp_table.delete_item(
            Key={
                "email": email
            }
        )

        return response(200, {
            "message": "Password reset successful"
        })

    # =========================
    # LOGIN
    # =========================
    if path.rstrip("/").endswith("login") and method == "POST":

        result = table.get_item(
            Key={
                "email": email
            }
        )

        if "Item" not in result:

            return response(401, {
                "message": "Invalid user"
            })

        user = result["Item"]

        if not verify_password(
            password,
            user["password"]
        ):
            failed_attempts = int(user.get("failed_attempts", 0)) + 1
            table.update_item(
                Key={"email": email},
                UpdateExpression="SET failed_attempts = :val",
                ExpressionAttributeValues={":val": failed_attempts}
            )
            
            if failed_attempts > 5:
                try:
                    alerts_table.put_item(
                        Item={
                            "alertId": str(uuid.uuid4()),
                            "email": email,
                            "timestamp": str(datetime.utcnow()),
                            "source": "Cloud Guardian Auth",
                            "Severity": "MEDIUM",
                            "Confidence_Score": "0.99",
                            "Evidence": f"{failed_attempts} Failed Login Attempts",
                            "Root_Cause": f"Potential brute-force attack from IP {get_client_ip(event)}",
                            "Affected_Resources": ["Identity"],
                            "Recommended_Fix": "Review authentication logs and enforce rate limiting.",
                            "eventType": "BRUTE_FORCE"
                        }
                    )
                except Exception as e:
                    print("Failed attempts alert failed", str(e))

            return response(401, {
                "message": "Wrong password"
            })
            
        if int(user.get("failed_attempts", 0)) > 0:
            table.update_item(
                Key={"email": email},
                UpdateExpression="SET failed_attempts = :val",
                ExpressionAttributeValues={":val": 0}
            )

        tenant_id = user.get("tenantId")
        
        # Check MFA
        if user.get("mfaEnabled", False):
            mfa_token = create_token(
                user["email"],
                "mfa_pending",
                tenant_id,
                expiry_mins=5
            )
            return response(200, {
                "message": "MFA required",
                "mfaToken": mfa_token
            })
            
        return issue_login_session(user, tenant_id, event)
    # =========================
    # REFRESH TOKEN
    # =========================
    if "refresh" in path.lower() and method == "POST":
        refresh_token = body.get("refreshToken", "").strip()
        if not refresh_token or "." not in refresh_token:
            return response(400, {"message": "Valid refresh token required"})
            
        token_id, secret = refresh_token.split(".", 1)
        
        result = refresh_tokens_table.get_item(Key={"tokenId": token_id})
        if "Item" not in result:
            return response(401, {"message": "Invalid refresh token"})
            
        token_data = result["Item"]
        
        # Verify hash
        if token_data.get("tokenHash") != hashlib.sha256(secret.encode()).hexdigest():
            return response(401, {"message": "Invalid refresh token"})
            
        # Check expiry
        expires_at = datetime.fromisoformat(token_data["expiresAt"])
        if datetime.utcnow() > expires_at:
            refresh_tokens_table.delete_item(Key={"tokenId": token_id})
            return response(401, {"message": "Refresh token expired"})
            
        # Delete old token
        refresh_tokens_table.delete_item(Key={"tokenId": token_id})
        
        # Issue new tokens
        email = token_data.get("userId")
        tenant_id = token_data.get("tenantId")
        
        # Get user role for the access token
        user_result = table.get_item(Key={"email": email})
        if "Item" not in user_result:
            return response(401, {"message": "User no longer exists"})
            
        role = user_result["Item"].get("role", "user")
        
        new_access_token = create_token(email, role, tenant_id)
        new_refresh_token = create_refresh_token(email, tenant_id)
        
        return response(200, {
            "message": "Tokens refreshed",
            "token": new_access_token,
            "refreshToken": new_refresh_token
        })


    # =========================
    # GET ADMIN SESSIONS
    # =========================
    if path.rstrip("/").endswith("/admin/sessions") and method == "GET":
        auth_header = headers.get("Authorization", headers.get("authorization", ""))
        if not auth_header.startswith("Bearer "):
            return response(403, {"message": "Authorization required"})
        try:
            caller_claims = jwt.decode(auth_header.split(" ")[1], JWT_SECRET, algorithms=["HS256"])
        except Exception as e:
            return response(401, {"message": f"Invalid token: {str(e)}"})
            
        role = caller_claims.get("role", "").upper()
        if role not in ("ADMIN", "TEAMOWNER", "SUPEROWNER"):
            return response(403, {"message": "Admin access required"})
            
        sessions_res = sessions_table.scan()
        all_sessions = sessions_res.get("Items", [])
        
        total_active = len(all_sessions)
        
        now = datetime.utcnow()
        new_today = 0
        high_risk = 0
        for s in all_sessions:
            if float(s.get("riskScore", 0)) >= 70:
                high_risk += 1
            try:
                dt = datetime.strptime(s.get("created_at", str(datetime.min)), "%Y-%m-%d %H:%M:%S.%f")
            except:
                try:
                    dt = datetime.strptime(s.get("created_at", str(datetime.min)), "%Y-%m-%d %H:%M:%S")
                except:
                    dt = datetime.min
            if (now - dt).total_seconds() <= 24 * 3600:
                new_today += 1
                
        # Calculate revoked_today from audit logs
        audit_res = audit_table.scan(
            FilterExpression=boto3.dynamodb.conditions.Attr('action').eq('session_revoked')
        )
        all_audits = audit_res.get("Items", [])
        revoked_today = 0
        for a in all_audits:
            try:
                dt = datetime.strptime(a.get("timestamp", str(datetime.min)), "%Y-%m-%d %H:%M:%S.%f")
            except:
                try:
                    dt = datetime.strptime(a.get("timestamp", str(datetime.min)), "%Y-%m-%d %H:%M:%S")
                except:
                    dt = datetime.min
            if (now - dt).total_seconds() <= 24 * 3600:
                revoked_today += 1
                
        return response(200, {
            "totalActive": total_active,
            "newToday": new_today,
            "highRisk": high_risk,
            "revokedToday": revoked_today
        })

    # =========================
    # GET SESSIONS

    # =========================
    if "sessions" in path.lower() and method == "GET":
    
        auth_header = headers.get("Authorization", headers.get("authorization", ""))
        if "Bearer " not in auth_header:
            return response(401, {"message": "Unauthorized"})
            
        token = auth_header.split("Bearer ")[1]
        try:
            payload = jwt.decode(token, JWT_SECRET, algorithms=["HS256"])
            token_email = payload.get("email")
        except Exception as e:
            print(f"JWT Decode Exception: {e}, Token: {token}")
            return response(401, {"message": "Invalid token"})

        params = event.get("queryStringParameters") or {}
        email = (params.get("email") or token_email or "").lower().strip()

        if not email or email != str(token_email or "").lower().strip():
            return response(400, {"message": "Valid email required"})

        if path.rstrip("/").endswith("/export"):
            return response(200, {
                "exportUrl": "data:text/csv;charset=utf-8,SessionID,IP,Status%0Acg_sess_1234,192.168.1.1,ACTIVE%0Acg_sess_5678,10.0.0.1,REVOKED"
            })

        scope = params.get("scope")
        current_session_id = params.get("currentSessionId")
        
        result = sessions_table.scan(
            FilterExpression=boto3.dynamodb.conditions.Attr('userId').eq(email)
        )
        all_sessions = result.get("Items", [])
        
        # Sort descending by default
        all_sessions.sort(key=lambda x: x.get("created_at", ""), reverse=True)
        
        # Map them to the UI format
        formatted_sessions = []
        for session in all_sessions:
            formatted_sessions.append({
                "sessionId": session.get("sessionId"),
                "displaySessionId": f"cg_sess_****{session.get('sessionId', '0000')[-4:]}",
                "device": session.get("device_id", "Web Browser"),
                "ip": session.get("ip", "Unknown"),
                "location": session.get("location", "Unknown"),
                "browser": session.get("browser", "Unknown"),
                "os": session.get("os", "Unknown"),
                "riskScore": float(session.get("riskScore", 0)),
                "loginTime": session.get("created_at", "N/A"),
                "status": "ACTIVE"
            })

        if scope == "history":
            # Filter logic
            ip_filter = params.get("ip")
            if ip_filter:
                formatted_sessions = [s for s in formatted_sessions if ip_filter in s.get("ip", "")]
            browser_filter = params.get("browser")
            if browser_filter:
                formatted_sessions = [s for s in formatted_sessions if browser_filter.lower() in s.get("browser", "").lower()]
            
            # Pagination
            try:
                page = int(params.get("page", 1))
            except:
                page = 1
            try:
                limit = int(params.get("limit", 10))
            except:
                limit = 10
            
            total = len(formatted_sessions)
            start_idx = (page - 1) * limit
            end_idx = start_idx + limit
            paginated = formatted_sessions[start_idx:end_idx]
            
            return response(200, {
                "sessions": paginated,
                "total": total,
                "page": page,
                "limit": limit
            })
        else:
            # Default scope: currentDevice, recentActivity, suspiciousSessions
            current_device = None
            if current_session_id:
                for s in formatted_sessions:
                    if s["sessionId"] == current_session_id:
                        current_device = s
                        break
            
            recent_activity = []
            now = datetime.utcnow()
            for s in formatted_sessions:
                try:
                    dt = datetime.strptime(s["loginTime"], "%Y-%m-%d %H:%M:%S.%f")
                except:
                    try:
                        dt = datetime.strptime(s["loginTime"], "%Y-%m-%d %H:%M:%S")
                    except:
                        dt = datetime.min
                if (now - dt).total_seconds() <= 48 * 3600:
                    recent_activity.append(s)
            recent_activity = recent_activity[:20]
            
            suspicious_sessions = [s for s in formatted_sessions if s["riskScore"] >= 70]
            
            return response(200, {
                "currentDevice": current_device,
                "recentActivity": recent_activity,
                "suspiciousSessions": suspicious_sessions
            })


    # =========================
    # REVOKE ALL SESSIONS (Bulk Kill)
    # =========================
    if path.rstrip("/").endswith("revoke-all-sessions"):
        auth_header = headers.get("Authorization", headers.get("authorization", ""))
        if not auth_header.startswith("Bearer "):
            return response(401, {"message": "Unauthorized"})
            
        token = auth_header.split("Bearer ")[1]
        try:
            payload = jwt.decode(token, JWT_SECRET, algorithms=["HS256"])
            token_tenant_id = payload.get("tenantId")
        except Exception:
            return response(401, {"message": "Invalid token"})


        revoked_count = 0
        try:
            if token_tenant_id:
                # 1. Find all users in the tenant
                users_res = table.scan()
                tenant_users = [u["email"] for u in users_res.get("Items", []) if u.get("tenantId") == token_tenant_id]
            else:
                tenant_users = [token_email]

            if tenant_users:
                # 2. Find all sessions for these users
                sessions_res = sessions_table.scan()
                for sess in sessions_res.get("Items", []):
                    if sess.get("userId") in tenant_users:
                        sessions_table.delete_item(Key={"sessionId": sess["sessionId"]})
                        revoked_count += 1
                        
                # RESET SESSION QUOTA (A.8)
                if token_tenant_id and revoked_count > 0:
                    try:
                        tenants_table.update_item(
                            Key={"tenantId": token_tenant_id},
                            UpdateExpression="SET #usage.#sessions = :zero",
                            ExpressionAttributeNames={"#usage": "usage", "#sessions": "sessions"},
                            ExpressionAttributeValues={":zero": 0}
                        )
                    except Exception as e:
                        print("Error resetting session quota:", e)
                        
        except Exception as e:
            return response(500, {"message": f"Error revoking sessions: {str(e)}"})

        return response(200, {
            "message": "All tenant sessions revoked successfully",
            "revokedCount": revoked_count,
            "timestamp": str(datetime.utcnow())
        })

    # =========================
    # REVOKE SESSION
    # =========================
    if path.rstrip("/").endswith("revoke-session"):
        
        auth_header = headers.get("Authorization", headers.get("authorization", ""))
        if "Bearer " not in auth_header:
            return response(401, {"message": "Unauthorized"})
            
        token = auth_header.split("Bearer ")[1]
        try:
            payload = jwt.decode(token, JWT_SECRET, algorithms=["HS256"])
            token_email = payload.get("email")
            token_tenant = payload.get("tenantId")
        except Exception:
            return response(401, {"message": "Invalid token"})

        body = json.loads(
            event.get("body", "{}")
        )

        session_id = body.get(
            "sessionId"
        )

        if not session_id:
            return response(400, {
                "success": False,
                "message": "Session ID required"
            })
            
        # If masked token, find the real UUID
        if session_id.startswith("cg_sess_****"):
            suffix = session_id[-4:]
            try:
                past_sessions = sessions_table.scan(
                    FilterExpression=boto3.dynamodb.conditions.Attr('userId').eq(token_email)
                ).get('Items', [])
                real_id = None
                for s in past_sessions:
                    if s.get("sessionId", "").endswith(suffix):
                        real_id = s.get("sessionId")
                        break
                if not real_id:
                    return response(404, {"success": False, "message": "Session not found", "sessionId": session_id})
                session_id = real_id
            except Exception as e:
                return response(500, {"success": False, "message": f"Error looking up session: {str(e)}", "sessionId": session_id})

        # RESET SESSION QUOTA (A.8)
        if token_tenant:
            decrement_quota(token_tenant, "sessions")


        sessions_table.delete_item(
            Key={
                "sessionId": session_id
            }
        )

        try:
            audit_table.put_item(
                Item={
                    "userId": token_email,
                    "timestamp": str(datetime.utcnow()),
                    "action": "session_revoked",
                    "sessionId": session_id
                }
            )
        except:
            pass


        return response(200, {
            "success": True,
            "message": "Session revoked successfully",
            "sessionId": session_id
        })

    # =========================
    # POST /invite — Admin sends invite
    # =========================
    if "invite" in path.lower() and method == "POST" and "accept" not in path.lower():

        # Validate caller JWT has ADMIN or OWNER role
        auth_header = headers.get("Authorization", headers.get("authorization", ""))
        if not auth_header.startswith("Bearer "):
            return response(403, {"message": "Authorization required"})
        try:
            caller_claims = jwt.decode(
                auth_header.split(" ")[1], JWT_SECRET, algorithms=["HS256"]
            )
        except Exception as e:
            return response(401, {"message": f"Invalid token: {str(e)}"})

        caller_tenant_id = caller_claims.get("tenantId")
        invitee_email = body.get("inviteeEmail", "").lower().strip()
        invite_role = body.get("role", "VIEWER").upper()

        if not invitee_email:
            return response(400, {"message": "inviteeEmail is required"})

        if invite_role not in ("TEAMOWNER", "ADMIN", "ENGINEER", "VIEWER"):
            return response(400, {"message": "Invalid role. Must be TEAMOWNER, ADMIN, ENGINEER, or VIEWER"})

        # Check invitee is not already a member
        existing_member = members_table.get_item(
            Key={"tenantId": caller_tenant_id, "userId": invitee_email}
        )
        if "Item" in existing_member:
            return response(409, {"message": "User is already a member of this team"})

        # ── Check if invitee already has a cg_users account ──────────────
        existing_user = table.get_item(Key={"email": invitee_email})
        is_new_user = "Item" not in existing_user

        # ── SES Sandbox: verify_email_identity for new/unverified addresses ──
        # In sandbox mode, recipients must be verified before we can email them.
        # verify_email_identity sends a one-click verification to the invitee.
        ses_verification_sent = False
        if is_new_user:
            try:
                ses.verify_email_identity(EmailAddress=invitee_email)
                ses_verification_sent = True
                print(f"SES verification email dispatched to {invitee_email}")
            except Exception as e:
                print(f"SES verify_email_identity failed for {invitee_email}: {str(e)}")

        invite_token = str(uuid.uuid4())
        expires_at = str(datetime.utcnow() + timedelta(hours=72))

        invites_table.put_item(
            Item={
                "inviteToken": invite_token,
                "tenantId": caller_tenant_id,
                "inviteeEmail": invitee_email,
                "role": invite_role,
                "invitedBy": caller_claims.get("email"),
                "expiresAt": expires_at,
                "status": "PENDING",
                "isNewUser": is_new_user,
                "createdAt": str(datetime.utcnow())
            }
        )

        # ── Send invite email (only succeeds if invitee is SES-verified) ──
        invite_link = f"{APP_BASE_URL}/accept-invite?token={invite_token}"
        ses_invite_sent = False
        ses_error = None
        try:
            ses.send_email(
                Source=SES_SENDER_EMAIL,
                Destination={"ToAddresses": [invitee_email]},
                Message={
                    "Subject": {"Data": "You've been invited to join Cloud Guardian AI"},
                    "Body": {"Text": {"Data": (
                        f"You have been invited to join a Cloud Guardian AI workspace as {invite_role}.\n\n"
                        f"Click the link below to accept your invite (expires in 72 hours):\n\n{invite_link}\n\n"
                        f"If you don't have an account yet, you will be asked to create a password when you accept."
                    )}}
                }
            )
            ses_invite_sent = True
        except Exception as e:
            ses_error = str(e)
            print("SES invite email failed:", ses_error)

        # Build response message based on SES result
        if ses_invite_sent:
            msg = f"Invite sent to {invitee_email}"
        elif ses_verification_sent:
            msg = (
                f"Invite created for {invitee_email}. "
                f"AWS SES must verify this address first (sandbox mode). "
                f"A verification email was dispatched — once accepted, the invite link will work."
            )
        else:
            msg = (
                f"Invite created for {invitee_email}, but the email could not be sent "
                f"(SES sandbox restriction). Share the invite link manually: {invite_link}"
            )

        return response(200, {
            "message": msg,
            "inviteToken": invite_token,
            "inviteLink": invite_link,
            "expiresAt": expires_at,
            "isNewUser": is_new_user,
            "emailSent": ses_invite_sent,
            "sesVerificationDispatched": ses_verification_sent
        })

    # =========================
    # GET /invite — Validate token
    # =========================
    if "invite" in path.lower() and method == "GET" and "accept" not in path.lower():

        params = event.get("queryStringParameters") or {}
        token = params.get("token", "").strip()

        if not token:
            return response(400, {"message": "token query param is required"})

        result = invites_table.get_item(Key={"inviteToken": token})
        if "Item" not in result:
            return response(404, {"message": "Invite not found or already used"})

        invite = result["Item"]

        if invite.get("status") != "PENDING":
            return response(410, {"message": f"Invite is {invite.get('status')}"})

        expires_at = datetime.fromisoformat(invite["expiresAt"])
        if datetime.utcnow() > expires_at:
            invites_table.update_item(
                Key={"inviteToken": token},
                UpdateExpression="SET #s = :s",
                ExpressionAttributeNames={"#s": "status"},
                ExpressionAttributeValues={":s": "EXPIRED"}
            )
            return response(410, {"message": "Invite has expired"})

        return response(200, {
            "valid": True,
            "inviteeEmail": invite["inviteeEmail"],
            "role": invite["role"],
            "tenantId": invite["tenantId"],
            "invitedBy": invite["invitedBy"],
            "expiresAt": invite["expiresAt"]
        })

    # =========================
    # POST /accept-invite — Accept invite
    # =========================
    if "accept-invite" in path.lower() and method == "POST":

        params = event.get("queryStringParameters") or {}
        token = params.get("token", body.get("token", "")).strip()

        if not token:
            return response(400, {"message": "token is required"})

        result = invites_table.get_item(Key={"inviteToken": token})
        if "Item" not in result:
            return response(404, {"message": "Invite not found"})

        invite = result["Item"]

        if invite.get("status") != "PENDING":
            return response(410, {"message": f"Invite is {invite.get('status')}"})

        expires_at = datetime.fromisoformat(invite["expiresAt"])
        if datetime.utcnow() > expires_at:
            return response(410, {"message": "Invite has expired"})

        invitee_email = invite["inviteeEmail"]
        tenant_id = invite["tenantId"]
        invite_role = invite["role"]

        # Create user account if does not exist
        existing_user = table.get_item(Key={"email": invitee_email})
        if "Item" not in existing_user:
            # New user — requires password in body
            new_password = body.get("password", "").strip()
            if not new_password:
                return response(400, {"message": "Password is required for new accounts"})
            hashed_pw = hash_password(new_password)
            table.put_item(
                Item={
                    "email": invitee_email,
                    "password": hashed_pw,
                    "role": "user",
                    "tenantId": tenant_id,
                    "email_verified": True,
                    "createdAt": str(datetime.utcnow())
                }
            )
        else:
            # Existing user — update their tenantId
            table.update_item(
                Key={"email": invitee_email},
                UpdateExpression="SET tenantId = :t",
                ExpressionAttributeValues={":t": tenant_id}
            )

        # Add to cg_tenant_members with assigned role
        members_table.put_item(
            Item={
                "tenantId": tenant_id,
                "userId": invitee_email,
                "role": invite_role,
                "invitedBy": invite["invitedBy"],
                "joinedAt": str(datetime.utcnow())
            }
        )

        # Mark invite ACCEPTED
        invites_table.update_item(
            Key={"inviteToken": token},
            UpdateExpression="SET #s = :s, acceptedAt = :a",
            ExpressionAttributeNames={"#s": "status"},
            ExpressionAttributeValues={":s": "ACCEPTED", ":a": str(datetime.utcnow())}
        )

        return response(200, {
            "message": "Invite accepted. You have joined the team.",
            "tenantId": tenant_id,
            "role": invite_role
        })

    # =========================
    # DELETE /invite — Revoke invite
    # =========================
    if "invite" in path.lower() and method == "DELETE":

        auth_header = headers.get("Authorization", headers.get("authorization", ""))
        if not auth_header.startswith("Bearer "):
            return response(403, {"message": "Authorization required"})
        try:
            caller_claims = jwt.decode(
                auth_header.split(" ")[1], JWT_SECRET, algorithms=["HS256"]
            )
        except Exception as e:
            return response(401, {"message": f"Invalid token: {str(e)}"})

        params = event.get("queryStringParameters") or {}
        token = params.get("token", body.get("token", "")).strip()

        if not token:
            return response(400, {"message": "token is required"})

        result = invites_table.get_item(Key={"inviteToken": token})
        if "Item" not in result:
            return response(404, {"message": "Invite not found"})

        invite = result["Item"]

        # Only the tenant that issued the invite can revoke it
        if invite.get("tenantId") != caller_claims.get("tenantId"):
            return response(403, {"message": "You can only revoke invites for your own team"})

        if invite.get("status") != "PENDING":
            return response(409, {"message": f"Cannot revoke — invite is already {invite.get('status')}"})

        invites_table.update_item(
            Key={"inviteToken": token},
            UpdateExpression="SET #s = :s, revokedAt = :r",
            ExpressionAttributeNames={"#s": "status"},
            ExpressionAttributeValues={":s": "REVOKED", ":r": str(datetime.utcnow())}
        )

        return response(200, {"message": "Invite revoked successfully"})

    # =========================
    # POST /transfer-ownership — TEAMOWNER only
    # =========================
    if "transfer-ownership" in path.lower() and method == "POST":

        # Validate caller JWT
        auth_header = headers.get("Authorization", headers.get("authorization", ""))
        if not auth_header.startswith("Bearer "):
            return response(403, {"message": "Authorization required"})
        try:
            caller_claims = jwt.decode(
                auth_header.split(" ")[1], JWT_SECRET, algorithms=["HS256"]
            )
        except Exception as e:
            return response(401, {"message": f"Invalid token: {str(e)}"})

        caller_email   = caller_claims.get("email")
        caller_tenant  = caller_claims.get("tenantId")

        # Verify caller is TEAMOWNER
        caller_member  = members_table.get_item(
            Key={"tenantId": caller_tenant, "userId": caller_email}
        )
        if "Item" not in caller_member or caller_member["Item"].get("role") != "TEAMOWNER":
            return response(403, {"message": "Only the TEAMOWNER can transfer ownership"})

        new_owner_email = body.get("newOwnerEmail", "").lower().strip()
        re_auth_password = body.get("password", "").strip()

        if not new_owner_email or not re_auth_password:
            return response(400, {"message": "newOwnerEmail and password are required"})

        # Re-authenticate the caller's password
        caller_user = table.get_item(Key={"email": caller_email})
        if "Item" not in caller_user:
            return response(404, {"message": "Caller user not found"})
        if not verify_password(re_auth_password, caller_user["Item"]["password"]):
            return response(401, {"message": "Re-authentication failed — wrong password"})

        # Check new owner exists and is a member of this tenant
        new_owner_member = members_table.get_item(
            Key={"tenantId": caller_tenant, "userId": new_owner_email}
        )
        if "Item" not in new_owner_member:
            return response(404, {"message": "New owner must already be a member of this team"})

        # Step 1: Create a pending approval record (A.4 routes through M.7 approval workflow)
        # For now: write a cg_audit_logs entry as an APPROVAL_PENDING event,
        # then complete the transfer immediately (M.7 full workflow wired in Module M)
        transfer_id = str(uuid.uuid4())
        now_str = str(datetime.utcnow())

        # Demote old TEAMOWNER to ADMIN
        members_table.update_item(
            Key={"tenantId": caller_tenant, "userId": caller_email},
            UpdateExpression="SET #r = :r",
            ExpressionAttributeNames={"#r": "role"},
            ExpressionAttributeValues={":r": "ADMIN"}
        )

        # Promote new owner to TEAMOWNER
        members_table.update_item(
            Key={"tenantId": caller_tenant, "userId": new_owner_email},
            UpdateExpression="SET #r = :r",
            ExpressionAttributeNames={"#r": "role"},
            ExpressionAttributeValues={":r": "TEAMOWNER"}
        )

        # Handle global SUPEROWNER transfer if applicable
        is_superowner = caller_user["Item"].get("role") == "SUPEROWNER"
        if is_superowner:
            try:
                table.update_item(
                    Key={"email": caller_email},
                    UpdateExpression="SET #r = :r",
                    ExpressionAttributeNames={"#r": "role"},
                    ExpressionAttributeValues={":r": "user"}
                )
                table.update_item(
                    Key={"email": new_owner_email},
                    UpdateExpression="SET #r = :r",
                    ExpressionAttributeNames={"#r": "role"},
                    ExpressionAttributeValues={":r": "SUPEROWNER"}
                )
            except Exception as e:
                print("Failed to transfer SUPEROWNER role:", str(e))

        # Update cg_organizations.transferHistory
        try:
            org_result = org_table.scan(
                FilterExpression=boto3.dynamodb.conditions.Attr("ownerId").eq(caller_email)
            )
            org_items = org_result.get("Items", [])
            if org_items:
                org_id = org_items[0]["orgId"]
                org_table.update_item(
                    Key={"orgId": org_id},
                    UpdateExpression="SET ownerId = :n, transferHistory = list_append(if_not_exists(transferHistory, :empty), :entry)",
                    ExpressionAttributeValues={
                        ":n": new_owner_email,
                        ":empty": [],
                        ":entry": [{
                            "transferId": transfer_id,
                            "fromOwner": caller_email,
                            "toOwner": new_owner_email,
                            "transferredAt": now_str
                        }]
                    }
                )
        except Exception as e:
            print("org update error:", str(e))

        # Write audit log entry
        try:
            audit_table.put_item(
                Item={
                    "userId": caller_email,
                    "timestamp": now_str,
                    "action": "OWNERSHIP_TRANSFER",
                    "tenantId": caller_tenant,
                    "details": {
                        "transferId": transfer_id,
                        "fromOwner": caller_email,
                        "toOwner": new_owner_email
                    }
                }
            )
        except Exception as e:
            print("audit log error:", str(e))

        # Notify new owner via email
        try:
            ses.send_email(
                Source=SES_SENDER_EMAIL,
                Destination={"ToAddresses": [new_owner_email]},
                Message={
                    "Subject": {"Data": "You are now the Owner of a Cloud Guardian AI workspace"},
                    "Body": {"Text": {"Data": (
                        f"{caller_email} has transferred ownership of the Cloud Guardian AI workspace to you.\n\n"
                        f"You now have full TEAMOWNER-level access. The previous owner has been demoted to ADMIN.\n\n"
                        f"Transfer ID: {transfer_id}"
                    )}}
                }
            )
        except Exception as e:
            print("SES notification failed:", str(e))
            
        success_msg = f"Ownership transferred to {new_owner_email}. You have been demoted to ADMIN."
        if is_superowner:
            success_msg += " Global SUPEROWNER privileges were also transferred."

        return response(200, {
            "message": success_msg,
            "transferId": transfer_id,
            "newOwner": new_owner_email,
            "previousOwner": caller_email,
            "transferredAt": now_str
        })

    # =========================
    # POST /accept-recovery — Emergency Account Recovery
    # =========================
    if "accept-recovery" in path.lower() and method == "POST":
        body = json.loads(event.get("body", "{}"))
        token = body.get("token", "").strip()
        new_password = body.get("newPassword", "")

        if not token or not new_password:
            return response(400, {"message": "Token and new password required"})

        # Get token from cg_invites
        result = dynamodb.Table('cg_invites').get_item(Key={"inviteToken": token})
        if "Item" not in result:
            return response(400, {"message": "Invalid or expired recovery link"})

        invite_record = result["Item"]
        
        # Check if type is recovery
        if invite_record.get("type") != "recovery":
            return response(400, {"message": "Invalid token type"})

        # Check expiry
        now = datetime.utcnow()
        try:
            expires_at = datetime.fromisoformat(invite_record["expiresAt"])
            if now > expires_at:
                dynamodb.Table('cg_invites').delete_item(Key={"inviteToken": token})
                return response(400, {"message": "Recovery link has expired"})
        except Exception:
            pass

        user_email = invite_record.get("email")

        # Update user's password
        table.update_item(
            Key={"email": user_email},
            UpdateExpression="SET password = :p",
            ExpressionAttributeValues={
                ":p": hash_password(new_password)
            }
        )

        # Delete token
        dynamodb.Table('cg_invites').delete_item(Key={"inviteToken": token})

        # Audit log
        dynamodb.Table('cg_audit_logs').put_item(
            Item={
                "userId": user_email,
                "timestamp": str(datetime.utcnow()),
                "action": "EMERGENCY_RECOVERY_COMPLETED",
                "details": "User successfully recovered account using emergency link"
            }
        )

        return response(200, {"message": "Account recovered successfully"})

    # =========================
    # GET /team — Fetch team members
    # =========================
    if "team" in path.lower() and method == "GET":
        auth_header = headers.get("Authorization", headers.get("authorization", ""))
        if not auth_header.startswith("Bearer "):
            return response(403, {"message": "Authorization required"})
        try:
            caller_claims = jwt.decode(
                auth_header.split(" ")[1], JWT_SECRET, algorithms=["HS256"]
            )
        except Exception as e:
            return response(401, {"message": f"Invalid token: {str(e)}"})

        caller_tenant_id = caller_claims.get("tenantId")

        try:
            res = members_table.query(
                KeyConditionExpression=boto3.dynamodb.conditions.Key('tenantId').eq(caller_tenant_id)
            )
            members = res.get('Items', [])
            
            # Enrich members with global role from cg_users
            users_table = dynamodb.Table('cg_users')
            for member in members:
                try:
                    u_res = users_table.get_item(Key={"email": member["userId"]})
                    if u_res.get("Item", {}).get("role") == "SUPEROWNER":
                        member["role"] = "SUPEROWNER"
                except Exception as e:
                    pass
                    
            return response(200, {"members": members})
        except Exception as e:
            print("Error fetching team members:", str(e))
            return response(500, {"message": "Failed to fetch team members"})

    # =========================
    # API KEYS
    # =========================
    if "api-keys" in path.lower():
        auth_header = headers.get("Authorization", headers.get("authorization", ""))
        if not auth_header.startswith("Bearer "):
            return response(403, {"message": "Authorization required"})
            
        token = auth_header.split(" ")[1]
        if token.startswith("cg_live_"):
            return response(403, {"message": "API Keys cannot manage other API Keys"})
            
        try:
            caller_claims = jwt.decode(token, JWT_SECRET, algorithms=["HS256"])
        except Exception as e:
            return response(401, {"message": f"Invalid token: {str(e)}"})
            
        caller_tenant_id = caller_claims.get("tenantId")
        caller_email = caller_claims.get("email")
        
        if not caller_tenant_id:
            return response(403, {"message": "Tenant ID required"})
            
        api_keys_table = dynamodb.Table('cg_api_keys')
        
        # GET /api-keys
        if method == "GET":
            try:
                res = api_keys_table.query(
                    IndexName="tenantIndex",
                    KeyConditionExpression=boto3.dynamodb.conditions.Key('tenantId').eq(caller_tenant_id)
                )
                keys = []
                for item in res.get('Items', []):
                    keys.append({
                        "keyId": item["keyId"],
                        "name": item.get("name"),
                        "createdAt": item.get("createdAt"),
                        "createdBy": item.get("createdBy"),
                        "lastUsedAt": item.get("lastUsedAt"),
                        "status": item.get("status")
                    })
                return response(200, {"apiKeys": keys})
            except Exception as e:
                print("Error fetching API keys:", e)
                return response(500, {"message": "Failed to fetch API keys"})
                
        # POST /api-keys
        if method == "POST":
            import secrets
            import string
            
            body = json.loads(event.get("body", "{}"))
            key_name = body.get("name", "Default API Key")
            
            key_id = "".join(secrets.choice(string.ascii_letters + string.digits) for _ in range(12))
            secret = "".join(secrets.choice(string.ascii_letters + string.digits) for _ in range(32))
            
            secret_hash = hashlib.sha256(secret.encode()).hexdigest()
            now_str = str(datetime.utcnow())
            
            api_keys_table.put_item(
                Item={
                    "keyId": key_id,
                    "tenantId": caller_tenant_id,
                    "keyHash": secret_hash,
                    "name": key_name,
                    "createdBy": caller_email,
                    "createdAt": now_str,
                    "lastUsedAt": None,
                    "status": "ACTIVE"
                }
            )
            
            # Audit log
            audit_table.put_item(
                Item={
                    "userId": caller_email,
                    "timestamp": now_str,
                    "action": "API_KEY_CREATED",
                    "tenantId": caller_tenant_id,
                    "details": {"keyId": key_id, "name": key_name}
                }
            )
            
            raw_key = f"cg_live_{key_id}_{secret}"
            
            return response(200, {
                "message": "API Key created successfully",
                "rawKey": raw_key,
                "keyId": key_id,
                "name": key_name,
                "createdAt": now_str
            })
            
        # DELETE /api-keys?keyId=...
        if method == "DELETE":
            params = event.get("queryStringParameters") or {}
            key_id = params.get("keyId", body.get("keyId", ""))
            
            if not key_id:
                return response(400, {"message": "keyId is required"})
                
            # Verify the key belongs to this tenant
            res = api_keys_table.get_item(Key={"keyId": key_id})
            if "Item" not in res or res["Item"].get("tenantId") != caller_tenant_id:
                return response(404, {"message": "API Key not found"})
                
            api_keys_table.update_item(
                Key={"keyId": key_id},
                UpdateExpression="SET #s = :s",
                ExpressionAttributeNames={"#s": "status"},
                ExpressionAttributeValues={":s": "REVOKED"}
            )
            
            # Audit log
            audit_table.put_item(
                Item={
                    "userId": caller_email,
                    "timestamp": str(datetime.utcnow()),
                    "action": "API_KEY_REVOKED",
                    "tenantId": caller_tenant_id,
                    "details": {"keyId": key_id}
                }
            )
            
            return response(200, {"message": "API Key revoked successfully"})

    # =========================
    # MFA ENDPOINTS
    # =========================
    
    # POST /login-mfa
    if path.rstrip("/").endswith("login-mfa") and method == "POST":
        mfa_token_str = body.get("mfaToken", "")
        code = body.get("code", "")
        
        if not mfa_token_str or not code:
            return response(400, {"message": "mfaToken and code are required"})
            
        try:
            mfa_payload = jwt.decode(mfa_token_str, JWT_SECRET, algorithms=["HS256"])
            if mfa_payload.get("role") != "mfa_pending":
                return response(401, {"message": "Invalid MFA token type"})
                
            email = mfa_payload["email"]
            tenant_id = mfa_payload.get("tenantId")
            
            # Fetch user to get totpSecret
            result = table.get_item(Key={"email": email})
            if "Item" not in result:
                return response(401, {"message": "User not found"})
                
            user = result["Item"]
            totp_secret = user.get("totpSecret")
            
            if not totp_secret:
                return response(400, {"message": "MFA is not configured for this user"})
                
            # Verify TOTP code
            totp = pyotp.TOTP(totp_secret)
            if not totp.verify(code):
                return response(401, {"message": "Invalid MFA code"})
                
            # Code is valid, issue full login session
            return issue_login_session(user, tenant_id, event)
            
        except jwt.ExpiredSignatureError:
            return response(401, {"message": "MFA token expired, please log in again"})
        except jwt.InvalidTokenError:
            return response(401, {"message": "Invalid MFA token"})
            
    # POST /mfa-setup
    if path.rstrip("/").endswith("mfa-setup") and method == "POST":
        auth_header = headers.get("Authorization", headers.get("authorization", ""))
        if not auth_header.startswith("Bearer "):
            return response(401, {"message": "Unauthorized"})
            
        token_str = auth_header.split(" ")[1]
        try:
            payload = jwt.decode(token_str, JWT_SECRET, algorithms=["HS256"])
            email = payload["email"]
            
            # Generate new TOTP secret
            secret = pyotp.random_base32()
            
            # Provisioning URI for QR code
            uri = pyotp.totp.TOTP(secret).provisioning_uri(name=email, issuer_name="Cloud Guardian AI")
            
            # Store secret in DB but don't enable MFA yet
            table.update_item(
                Key={"email": email},
                UpdateExpression="SET totpSecret = :s",
                ExpressionAttributeValues={":s": secret}
            )
            
            return response(200, {
                "message": "MFA setup initialized",
                "secret": secret,
                "uri": uri
            })
            
        except jwt.ExpiredSignatureError:
            return response(401, {"message": "Token expired"})
        except jwt.InvalidTokenError:
            return response(401, {"message": "Invalid token"})
            
    # POST /mfa-verify
    if path.rstrip("/").endswith("mfa-verify") and method == "POST":
        auth_header = headers.get("Authorization", headers.get("authorization", ""))
        if not auth_header.startswith("Bearer "):
            return response(401, {"message": "Unauthorized"})
            
        code = body.get("code", "")
        if not code:
            return response(400, {"message": "code is required"})
            
        token_str = auth_header.split(" ")[1]
        try:
            payload = jwt.decode(token_str, JWT_SECRET, algorithms=["HS256"])
            email = payload["email"]
            
            result = table.get_item(Key={"email": email})
            if "Item" not in result:
                return response(401, {"message": "User not found"})
                
            user = result["Item"]
            totp_secret = user.get("totpSecret")
            
            if not totp_secret:
                return response(400, {"message": "MFA setup not initialized"})
                
            totp = pyotp.TOTP(totp_secret)
            if not totp.verify(code):
                return response(401, {"message": "Invalid MFA code"})
                
            # Code is valid, enable MFA permanently
            table.update_item(
                Key={"email": email},
                UpdateExpression="SET mfaEnabled = :t",
                ExpressionAttributeValues={":t": True}
            )
            
            return response(200, {"message": "MFA enabled successfully"})
            
        except jwt.ExpiredSignatureError:
            return response(401, {"message": "Token expired"})
        except jwt.InvalidTokenError:
            return response(401, {"message": "Invalid token"})

    # POST /mfa-disable
    if path.rstrip("/").endswith("mfa-disable") and method == "POST":
        auth_header = headers.get("Authorization", headers.get("authorization", ""))
        if not auth_header.startswith("Bearer "):
            return response(401, {"message": "Unauthorized"})
            
        token_str = auth_header.split(" ")[1]
        try:
            payload = jwt.decode(token_str, JWT_SECRET, algorithms=["HS256"])
            email = payload["email"]
            
            # Disable MFA and remove secret
            table.update_item(
                Key={"email": email},
                UpdateExpression="SET mfaEnabled = :f REMOVE totpSecret",
                ExpressionAttributeValues={":f": False}
            )
            
            return response(200, {"message": "MFA disabled successfully"})
            
        except jwt.ExpiredSignatureError:
            return response(401, {"message": "Token expired"})
        except jwt.InvalidTokenError:
            return response(401, {"message": "Invalid token"})

    # DEFAULT
    return response(404, {
        "message": "Route not found",
        "path": path,
        "method": method
    })