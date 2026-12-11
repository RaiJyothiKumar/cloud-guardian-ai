import json
import boto3
from datetime import datetime
from decimal import Decimal
from shared.aws_clients import (
    get_client,
    get_resource,
    DEFAULT_INSTANCE_ID,
    SNS_TOPIC_ARN,
    DEFAULT_ADMIN_EMAIL,
    DEFAULT_TENANT_ID,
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
        "body": json.dumps(body)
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

        reason = body.get(
            "reason",
            "Manual panic stop triggered"
        )

        # STOP EC2
        ec2.stop_instances(
            InstanceIds=[INSTANCE_ID]
        )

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
                "affectedResources": [INSTANCE_ID],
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
{INSTANCE_ID}

Action:
EC2 instance stopped immediately.
"""
            )

        return response(200, {
            "message": "EC2 stopped successfully"
        })

    except Exception as e:

        print("ERROR:", str(e))

        return response(500, {
            "message": "Failed",
            "error": str(e)
        })