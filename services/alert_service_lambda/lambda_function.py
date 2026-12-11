from rbac_utils import require_role, check_and_increment_quota, filter_items_by_tenant
import json
import boto3
import datetime
from decimal import Decimal
from shared.aws_clients import get_resource, get_client

dynamodb = get_resource("dynamodb")
sts_client = get_client("sts")

alerts_table = dynamodb.Table("cg_alerts")
settings_table = dynamodb.Table("cg_settings")

def decimal_default(obj):
    if isinstance(obj, Decimal):
        return float(obj)
    raise TypeError

def response(code, body):
    return {
        "statusCode": code,
        "headers": {
            "Content-Type": "application/json",
            "Access-Control-Allow-Origin": "*",
            "Access-Control-Allow-Headers": "*",
            "Access-Control-Allow-Methods": "OPTIONS,GET,POST,PUT,DELETE"
        },
        "body": json.dumps(body, default=decimal_default)
    }

def get_tenant_role(email):
    if not email:
        return None
    try:
        res = settings_table.get_item(Key={"email": email})
        if "Item" in res:
            return res["Item"].get("tenant_role_arn")
    except Exception:
        pass
    return None

def scan_aws_alerts(email, role_arn, tenant_id):
    # Default local clients
    gd_client = get_client('guardduty')
    sh_client = get_client('securityhub')

    if role_arn:
        try:
            creds = sts_client.assume_role(
                RoleArn=role_arn,
                RoleSessionName=f"CloudGuardianAlerts_{email.replace('@','_')}"
            )['Credentials']
            
            gd_client = boto3.client('guardduty', aws_access_key_id=creds['AccessKeyId'], aws_secret_access_key=creds['SecretAccessKey'], aws_session_token=creds['SessionToken'])
            sh_client = boto3.client('securityhub', aws_access_key_id=creds['AccessKeyId'], aws_secret_access_key=creds['SecretAccessKey'], aws_session_token=creds['SessionToken'])
        except Exception as e:
            print("STS Assume Role Error in Alerts:", e)

    new_alerts = []
    
    # Scan GuardDuty
    try:
        detectors = gd_client.list_detectors().get('DetectorIds', [])
        for detector in detectors:
            finding_ids = gd_client.list_findings(DetectorId=detector, MaxResults=10).get('FindingIds', [])
            if finding_ids:
                findings = gd_client.get_findings(DetectorId=detector, FindingIds=finding_ids).get('Findings', [])
                for f in findings:
                    new_alerts.append({
                        "alertId": f['Id'],
                        "email": email,
                        "tenantId": tenant_id,
                        "timestamp": f['UpdatedAt'],
                        "source": "AWS GuardDuty",
                        "Severity": f['Severity'],
                        "confidence": float(f.get('Confidence', 1.0)),
                        "evidence": [f.get('Title', 'GuardDuty Finding')],
                        "rootCause": f.get('Description', 'Unknown root cause'),
                        "affectedResources": [r['ResourceType'] for r in f.get('Resource', {}).get('ResourceType', [])] if f.get('Resource') else [],
                        "Recommended_Fix": "Investigate anomalous behavior on affected resource.",
                        "AWS_Best_Practice_Reference": "https://docs.aws.amazon.com/guardduty/",
                        "status": "DETECTED"
                    })
    except Exception as e:
        print("GuardDuty error:", e)

    # Scan Security Hub
    try:
        sh_findings = sh_client.get_findings(MaxResults=10, Filters={'RecordState': [{'Value': 'ACTIVE', 'Comparison': 'EQUALS'}]}).get('Findings', [])
        for f in sh_findings:
            new_alerts.append({
                "alertId": f['Id'].split('/')[-1],
                "email": email,
                "tenantId": tenant_id,
                "timestamp": f['UpdatedAt'],
                "source": "AWS Security Hub",
                "Severity": f.get('Severity', {}).get('Label', 'INFORMATIONAL'),
                "confidence": float(f.get('Confidence', 100)) / 100.0,
                "evidence": [f.get('Title', 'Security Hub Finding')],
                "rootCause": f.get('Description', 'Resource failed compliance check'),
                "affectedResources": [r['Id'] for r in f.get('Resources', [])],
                "Recommended_Fix": f.get('Remediation', {}).get('Recommendation', {}).get('Text', 'Follow AWS Security Best Practices'),
                "AWS_Best_Practice_Reference": f.get('Remediation', {}).get('Recommendation', {}).get('Url', "https://docs.aws.amazon.com/securityhub/"),
                "status": "DETECTED"
            })
    except Exception as e:
        print("Security Hub error:", e)

    # Save to DynamoDB
    inserted_count = 0
    quota_error = None
    
    for alert in new_alerts:
        if not alert.get("rootCause") or not alert.get("evidence") or not alert.get("affectedResources"):
            continue # J.1 reject invalid alerts

        if tenant_id:
            success, err = check_and_increment_quota(tenant_id, "alerts")
            if not success:
                quota_error = err
                break
                
        try:
            target_email = alert["email"]
            target_timestamp = alert["timestamp"]
            
            # Try to deduplicate
            try:
                if tenant_id:
                    res = alerts_table.query(
                        IndexName="tenantId-index",
                        KeyConditionExpression="tenantId = :tid",
                        FilterExpression="alertId = :aid",
                        ExpressionAttributeValues={":tid": tenant_id, ":aid": alert["alertId"]}
                    )
                    items = res.get("Items", [])
                    if items:
                        target_email = items[0]["email"]
                        target_timestamp = items[0]["timestamp"]
            except Exception as e:
                print("Dedupe query error:", e)

            # J.4 Deduplication via Upsert
            alerts_table.update_item(
                Key={"email": target_email, "timestamp": target_timestamp},
                UpdateExpression="""SET tenantId = :tenantId, 
                    #src = :source, Severity = :severity, confidence = :confidence, 
                    evidence = :evidence, rootCause = :rootCause, 
                    affectedResources = :affectedResources, #st = if_not_exists(#st, :status), 
                    firstSeen = if_not_exists(firstSeen, :timestamp), latestSeen = :timestamp,
                    Recommended_Fix = :recFix, AWS_Best_Practice_Reference = :awsRef,
                    alertId = :alertId
                    ADD occurrences :one""",
                ExpressionAttributeNames={
                    "#src": "source",
                    "#st": "status"
                },
                ExpressionAttributeValues={
                    ":tenantId": alert["tenantId"],
                    ":source": alert["source"],
                    ":severity": alert["Severity"],
                    ":confidence": Decimal(str(alert["confidence"])),
                    ":evidence": alert["evidence"],
                    ":rootCause": alert["rootCause"],
                    ":affectedResources": alert["affectedResources"],
                    ":status": alert["status"],
                    ":timestamp": alert["timestamp"],
                    ":recFix": alert.get("Recommended_Fix", ""),
                    ":awsRef": alert.get("AWS_Best_Practice_Reference", ""),
                    ":alertId": alert["alertId"],
                    ":one": 1
                }
            )
            inserted_count += 1
            
            # Trigger notification service if CRITICAL
            if str(alert.get("Severity")).upper() == "CRITICAL" or str(alert.get("Severity")).upper() == "HIGH":
                try:
                    lambda_client = get_client('lambda')
                    lambda_client.invoke(
                        FunctionName="notification-service",
                        InvocationType="Event",
                        Payload=json.dumps({
                            "httpMethod": "POST",
                            "path": "/internal/notify",
                            "requestContext": {"authorizer": {"tenantId": alert["tenantId"]}},
                            "body": json.dumps({"alert": alert})
                        })
                    )
                except Exception as ne:
                    print("Notification invocation error:", ne)
            
        except Exception as e:
            print("DynamoDB save error:", e)

    return new_alerts[:inserted_count], quota_error

@require_role("VIEWER")
def lambda_handler(event, context):
    method = event.get("httpMethod", "GET")
    if method == "OPTIONS":
        return response(200, {"message": "CORS OK"})

    try:
        # GET QUERY PARAMETERS
        params = event.get("queryStringParameters") or {}
        email = params.get("email", "").lower().strip()

        if not email:
            try:
                body = json.loads(event.get("body", "{}"))
                email = body.get("email", "").lower().strip()
            except:
                pass
                
        authorizer = event.get("requestContext", {}).get("authorizer", {})
        if not email:
            email = authorizer.get("email", "")
            
        tenant_id = authorizer.get("tenantId")

        if not email:
            return response(400, {"message": "Email required"})
            
        role_arn = get_tenant_role(email)

        # IF POST, TRIGGER A NEW SCAN OR INGEST MANUAL ALERT
        if method == "POST":
            body = json.loads(event.get("body", "{}"))
            if body.get("rootCause") and body.get("evidence"):
                import time
                alert_id = body.get("alertId") or f"manual-{int(time.time()*1000)}"
                alert_status = body.get("status", "DETECTED")
                
                # Check quota
                if tenant_id:
                    success, err = check_and_increment_quota(tenant_id, "alerts")
                    if not success:
                        return response(429, {"message": "Quota Exceeded", **err})
                        
                target_email = email
                target_timestamp = datetime.datetime.utcnow().isoformat() + "Z"
                
                # Deduplicate manual POST
                try:
                    if tenant_id:
                        res = alerts_table.query(
                            IndexName="tenantId-index",
                            KeyConditionExpression="tenantId = :tid",
                            FilterExpression="rootCause = :rc and #src = :src",
                            ExpressionAttributeNames={"#src": "source"},
                            ExpressionAttributeValues={
                                ":tid": tenant_id, 
                                ":rc": body.get("rootCause"), 
                                ":src": body.get("source", "MANUAL_SUBMISSION")
                            }
                        )
                        items = res.get("Items", [])
                        if items:
                            target_email = items[0]["email"]
                            target_timestamp = items[0]["timestamp"]
                except Exception as e:
                    print("Manual dedupe error:", e)
                
                # J.4 Deduplication via Upsert
                alerts_table.update_item(
                    Key={"email": target_email, "timestamp": target_timestamp},
                    UpdateExpression="""SET tenantId = :tenantId, 
                        #src = :source, Severity = :severity, confidence = :confidence, 
                        evidence = :evidence, rootCause = :rootCause, 
                        affectedResources = :affectedResources, #st = if_not_exists(#st, :status), 
                        firstSeen = if_not_exists(firstSeen, :timestamp), latestSeen = :timestamp,
                        #msg = :msg, alertId = :alertId
                        ADD occurrences :one""",
                    ExpressionAttributeNames={
                        "#src": "source",
                        "#st": "status",
                        "#msg": "message"
                    },
                    ExpressionAttributeValues={
                        ":tenantId": tenant_id,
                        ":source": body.get("source", "MANUAL_SUBMISSION"),
                        ":severity": body.get("severity", "MEDIUM"),
                        ":confidence": Decimal(str(body.get("confidence", 1.0))),
                        ":evidence": body.get("evidence", []),
                        ":rootCause": body.get("rootCause"),
                        ":affectedResources": body.get("affectedResources", []),
                        ":status": alert_status,
                        ":timestamp": datetime.datetime.utcnow().isoformat() + "Z",
                        ":msg": body.get("message", ""),
                        ":alertId": alert_id,
                        ":one": 1
                    }
                )
                
                # J.5 Trigger notification if CRITICAL
                severity = str(body.get("severity", "")).upper()
                if severity == "CRITICAL" or severity == "HIGH":
                    try:
                        lambda_client = get_client('lambda')
                        lambda_client.invoke(
                            FunctionName="notification-service",
                            InvocationType="Event",
                            Payload=json.dumps({
                                "httpMethod": "POST",
                                "path": "/internal/notify",
                                "requestContext": {"authorizer": {"tenantId": tenant_id}},
                                "body": json.dumps({"alert": body})
                            })
                        )
                    except Exception as ne:
                        print("Notification error:", ne)
                        
                return response(201, {"message": "Alert created successfully", "alertId": alert_id})
            
            else:
                # AWS Scan Fallback
                scanned_alerts, quota_err = scan_aws_alerts(email, role_arn, tenant_id)
                
                if quota_err:
                    return response(429, {
                        "message": "Quota Exceeded",
                        **quota_err
                    })
                    
                return response(200, {"message": "Scan complete", "new_findings": len(scanned_alerts)})

        # IF DELETE, REMOVE ALERT
        if method == "DELETE":
            target_email = params.get("email")
            target_timestamp = params.get("timestamp")
            if not target_email or not target_timestamp:
                try:
                    body = json.loads(event.get("body", "{}"))
                    target_email = body.get("email")
                    target_timestamp = body.get("timestamp")
                except:
                    pass
            if not target_email or not target_timestamp:
                return response(400, {"message": "email and timestamp required"})
                
            alerts_table.delete_item(Key={"email": target_email, "timestamp": target_timestamp})
            return response(200, {"message": "Alert deleted successfully"})

        # IF PUT, UPDATE ALERT STATUS (J.2 State Machine)
        if method == "PUT":
            body = json.loads(event.get("body", "{}"))
            target_email = body.get("email")
            target_timestamp = body.get("timestamp")
            new_status = body.get("status")
            if not target_email or not target_timestamp or not new_status:
                return response(400, {"message": "email, timestamp, and status required"})
                
            try:
                alerts_table.update_item(
                    Key={"email": target_email, "timestamp": target_timestamp},
                    UpdateExpression="SET #st = :status",
                    ExpressionAttributeNames={"#st": "status"},
                    ExpressionAttributeValues={":status": new_status}
                )
            except Exception as e:
                print("PUT error:", e)
                return response(500, {"message": str(e)})
            
            return response(200, {"message": "Status updated successfully"})

        # IF GET, FETCH ALERTS (J.3 Active vs. Archive)
        scope = params.get("scope", "active")
        
        data = alerts_table.scan()
        items = data.get("Items", [])
        
        # Filter by tenant securely
        user_role = authorizer.get("role")
        user_alerts = filter_items_by_tenant(items, tenant_id, user_role)
        
        # Scope filtering
        if scope == "archive":
            user_alerts = [item for item in user_alerts if item.get("status") == "ARCHIVED"]
        else:
            user_alerts = [item for item in user_alerts if item.get("status") != "ARCHIVED"]
            
        user_alerts = sorted(user_alerts, key=lambda x: x.get("latestSeen", x.get("timestamp", "")), reverse=True)

        return response(200, user_alerts)

    except Exception as e:
        print("ALERT ERROR:", str(e))
        return response(500, {"message": "Internal server error", "error": str(e)})
