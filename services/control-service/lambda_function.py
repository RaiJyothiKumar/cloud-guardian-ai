import json
from datetime import datetime
from decimal import Decimal
from safety_floor import validate_action
from shared.aws_clients import (
    AWS_ENDPOINT_URL,
    DEFAULT_ADMIN_EMAIL,
    DEFAULT_INSTANCE_ID,
    DEFAULT_TENANT_ID,
    SNS_TOPIC_ARN,
    get_client,
    get_resource,
    json_default,
    write_audit_event,
)

ec2 = get_client("ec2")
sns = get_client("sns")
dynamodb = get_resource("dynamodb")

alerts_table = dynamodb.Table("cg_alerts")

INSTANCE_ID = DEFAULT_INSTANCE_ID

SNS_TOPIC = SNS_TOPIC_ARN


def response(code, body):

    return {
        "statusCode": code,
        "headers": {
            "Content-Type": "application/json",
            "Access-Control-Allow-Origin": "*"
        },
        "body": json.dumps(body, default=json_default)
    }


def lambda_handler(event, context):

    try:

        print("EVENT:", json.dumps(event))

        body = {}

        # HANDLE BODY SAFELY
        if "body" in event and event["body"]:

            if isinstance(event["body"], str):

                body = json.loads(event["body"])

            else:

                body = event["body"]

        email = body.get(
            "email",
            DEFAULT_ADMIN_EMAIL
        )

        authorizer = event.get("requestContext", {}).get("authorizer", {})
        tenant_id = authorizer.get("tenantId", DEFAULT_TENANT_ID)
        target_instance_id = body.get("instanceId") or INSTANCE_ID

        resource_meta = body.get("resource") if isinstance(body.get("resource"), dict) else {
            "resourceId": target_instance_id,
            "resourceType": body.get("resourceType", "EC2_INSTANCE"),
            "tags": body.get("tags") or {},
            "hasCustomerData": bool(body.get("hasCustomerData", False)),
        }
        allowed, safety_reason = validate_action(resource_meta, "EC2_STOP")
        if not allowed:
            write_audit_event(
                tenant_id=tenant_id,
                user=email,
                event_type="PANIC_STOP_BLOCKED",
                resource_type=str(resource_meta.get("resourceType", "EC2_INSTANCE")),
                resource_id=target_instance_id,
                result="DENIED",
                risk="HIGH",
                extra={"reason": safety_reason},
            )
            return response(403, {
                "message": safety_reason,
                "error": safety_reason,
                "blockedBy": "SAFETY_FLOOR",
            })

        reason = body.get(
            "reason",
            "Manual panic stop triggered"
        )

        # STOP EC2 (in local Floci sandbox, fall back cleanly if instance isn't present)
        try:
            ec2.stop_instances(
                InstanceIds=[target_instance_id]
            )
        except Exception as ec2_exc:
            if not AWS_ENDPOINT_URL:
                raise ec2_exc
            print(f"[control-service] Sandbox EC2 stop simulated for {target_instance_id}: {ec2_exc}")

        now_str = str(datetime.utcnow().isoformat() + "Z")
        alert_id = f"emergency-stop-{int(datetime.utcnow().timestamp())}"
        
        # SAVE ALERT
        alerts_table.put_item(
            Item={
                "alertId": alert_id,
                "tenantId": tenant_id,
                "email": email,
                "timestamp": now_str,
                "createdAt": now_str,
                "firstSeen": now_str,
                "latestSeen": now_str,
                "level": "HIGH",
                "Severity": "HIGH",
                "severity": "HIGH",
                "status": "ACTIVE",
                "message": reason,
                "action": "EC2 STOPPED",
                "rootCause": reason,
                "evidence": ["User initiated emergency panic stop from UI"],
                "affectedResources": [target_instance_id],
                "confidence": Decimal("1.0"),
                "source": "AWS_CONTROL",
                "occurrences": 1
            }
        )

        # SEND SNS
        if SNS_TOPIC:
            sns.publish(
                TopicArn=SNS_TOPIC,
                Subject="🚨 Cloud Guardian Panic Stop",
                Message=f"""
Cloud Guardian Panic Stop Triggered

User:
{email}

Reason:
{reason}

Instance:
{target_instance_id}

Action:
EC2 instance stopped immediately.
"""
            )

        write_audit_event(
            tenant_id=tenant_id,
            user=email,
            event_type="PANIC_STOP_EXECUTED",
            resource_type="EC2_INSTANCE",
            resource_id=target_instance_id,
            result="SUCCESS",
            risk="HIGH",
            extra={"reason": reason},
        )

        return response(200, {
            "message": "EC2 stopped successfully",
            "instanceId": target_instance_id,
        })

    except Exception as e:

        print("ERROR:", str(e))

        return response(500, {
            "message": "Failed",
            "error": str(e)
        })