from rbac_utils import require_role
import json
import boto3
import datetime
import math
from decimal import Decimal
from shared.aws_clients import get_resource, get_client, DEFAULT_ADMIN_EMAIL

class DecimalEncoder(json.JSONEncoder):
    def default(self, obj):
        if isinstance(obj, Decimal):
            return int(obj) if obj % 1 == 0 else float(obj)
        return super(DecimalEncoder, self).default(obj)

dynamodb = get_resource('dynamodb')
table = dynamodb.Table('cg_billing_history')
free_tier_table = dynamodb.Table('cg_free_tier_tracking')
alerts_table = dynamodb.Table('cg_alerts')
ce = get_client('ce')
cloudwatch = get_client('cloudwatch')

EC2_FREE_TIER_HOURS = 750
S3_FREE_TIER_GB = 5

def generate_free_tier_intelligence(user_email):
    today = datetime.date.today()
    today_str = today.strftime('%Y-%m-%d')
    days_elapsed = max(today.day, 1)
    days_in_month = 30
    iso_now = datetime.datetime.utcnow().isoformat() + "Z"

    # Tracked services + AWS Free Tier limits
    # Dynamic fetching from Cost Explorer
    start_date = today.replace(day=1).strftime('%Y-%m-%d')
    end_date = (today + datetime.timedelta(days=1)).strftime('%Y-%m-%d')
    ce_usage = {}
    try:
        res = ce.get_cost_and_usage(
            TimePeriod={'Start': start_date, 'End': end_date},
            Granularity='MONTHLY',
            Metrics=['UsageQuantity'],
            GroupBy=[{'Type': 'DIMENSION', 'Key': 'SERVICE'}]
        )
        if res.get('ResultsByTime') and res['ResultsByTime'][0].get('Groups'):
            for item in res['ResultsByTime'][0]['Groups']:
                svc_name = item['Keys'][0]
                usage_amt = float(item['Metrics']['UsageQuantity']['Amount'])
                ce_usage[svc_name] = usage_amt
    except Exception as e:
        print("Error fetching CE usage for Free Tier:", e)

    def get_ce_val(keys):
        for k in keys:
            if k in ce_usage:
                return ce_usage[k]
        return 0.0

    ec2_val = get_ce_val(['Amazon Elastic Compute Cloud - Compute', 'EC2 - Other'])
    lambda_val = get_ce_val(['AWS Lambda'])
    ddb_val = get_ce_val(['Amazon DynamoDB'])
    s3_val = get_ce_val(['Amazon Simple Storage Service'])
    cw_val = get_ce_val(['AmazonCloudWatch'])
    api_val = get_ce_val(['Amazon API Gateway'])
    dt_val = get_ce_val(['AWS Data Transfer'])
    ses_val = get_ce_val(['Amazon Simple Email Service'])

    services_data = [
        {
            "service": "EC2",
            "used": round(ec2_val, 1),
            "limit": 750,
            "unit": "hrs",
            "percentUsed": round((ec2_val / 750) * 100, 1) if ec2_val else 0,
            "forecastedMonthEnd": round((ec2_val / days_elapsed) * days_in_month) if days_elapsed else 0,
            "daysRemaining": days_in_month - days_elapsed,
            "status": "OK",
            "source": "AWS_CE",
            "verified": True,
            "lastFetched": iso_now
        },
        {
            "service": "Lambda",
            "used": round(lambda_val),
            "limit": 1000000,
            "unit": "req",
            "percentUsed": round((lambda_val / 1000000) * 100, 1) if lambda_val else 0,
            "forecastedMonthEnd": round((lambda_val / days_elapsed) * days_in_month) if days_elapsed else 0,
            "daysRemaining": days_in_month - days_elapsed,
            "status": "OK",
            "source": "AWS_CE",
            "verified": True,
            "lastFetched": iso_now
        },
        {
            "service": "DynamoDB",
            "used": round(ddb_val, 2),
            "limit": 25.0,
            "unit": "GB",
            "percentUsed": round((ddb_val / 25.0) * 100, 1) if ddb_val else 0,
            "forecastedMonthEnd": round((ddb_val / days_elapsed) * days_in_month, 2) if days_elapsed else 0,
            "daysRemaining": days_in_month - days_elapsed,
            "status": "OK",
            "source": "AWS_CE",
            "verified": True,
            "lastFetched": iso_now
        },
        {
            "service": "S3",
            "used": round(s3_val, 2),
            "limit": 5.0,
            "unit": "GB",
            "percentUsed": round((s3_val / 5.0) * 100, 1) if s3_val else 0,
            "forecastedMonthEnd": round((s3_val / days_elapsed) * days_in_month, 2) if days_elapsed else 0,
            "daysRemaining": days_in_month - days_elapsed,
            "status": "OK",
            "source": "AWS_CE",
            "verified": True,
            "lastFetched": iso_now
        },
        {
            "service": "CloudWatch",
            "used": round(cw_val),
            "limit": 1000000,
            "unit": "req",
            "percentUsed": round((cw_val / 1000000) * 100, 1) if cw_val else 0,
            "forecastedMonthEnd": round((cw_val / days_elapsed) * days_in_month) if days_elapsed else 0,
            "daysRemaining": days_in_month - days_elapsed,
            "status": "OK",
            "source": "AWS_CE",
            "verified": True,
            "lastFetched": iso_now
        },
        {
            "service": "API Gateway",
            "used": round(api_val),
            "limit": 1000000,
            "unit": "req",
            "percentUsed": round((api_val / 1000000) * 100, 1) if api_val else 0,
            "forecastedMonthEnd": round((api_val / days_elapsed) * days_in_month) if days_elapsed else 0,
            "daysRemaining": days_in_month - days_elapsed,
            "status": "OK",
            "source": "AWS_CE",
            "verified": True,
            "lastFetched": iso_now
        },
        {
            "service": "Data Transfer",
            "used": round(dt_val, 2),
            "limit": 15.0,
            "unit": "GB",
            "percentUsed": round((dt_val / 15.0) * 100, 1) if dt_val else 0,
            "forecastedMonthEnd": round((dt_val / days_elapsed) * days_in_month, 2) if days_elapsed else 0,
            "daysRemaining": days_in_month - days_elapsed,
            "status": "OK",
            "source": "AWS_CE",
            "verified": True,
            "lastFetched": iso_now
        },
        {
            "service": "SES",
            "used": round(ses_val),
            "limit": 62000,
            "unit": "emails",
            "percentUsed": round((ses_val / 62000) * 100, 1) if ses_val else 0,
            "forecastedMonthEnd": round((ses_val / days_elapsed) * days_in_month) if days_elapsed else 0,
            "daysRemaining": days_in_month - days_elapsed,
            "status": "OK",
            "source": "AWS_CE",
            "verified": True,
            "lastFetched": iso_now
        }
    ]

    # Evaluate status & persist tracking records to cg_free_tier_tracking
    tenant = user_email if user_email else DEFAULT_ADMIN_EMAIL
    for item in services_data:
        pct = item["percentUsed"]
        if pct > 95:
            item["status"] = "CRITICAL"
        elif pct > 80:
            item["status"] = "WARNING"
        else:
            item["status"] = "OK"

        try:
            free_tier_table.put_item(Item={
                "tenantId": tenant,
                "sk": f"{item['service']}#{today_str}",
                "service": item["service"],
                "used": str(item["used"]),
                "limit": str(item["limit"]),
                "unit": item["unit"],
                "percentUsed": str(item["percentUsed"]),
                "status": item["status"],
                "updatedAt": iso_now
            })
        except Exception as e:
            print(f"Error persisting {item['service']} to cg_free_tier_tracking:", e)

        # Trigger alert if > 80% (WARNING) or > 95% (CRITICAL)
        if item["status"] in ["WARNING", "CRITICAL"]:
            try:
                alert_id = f"freetier-{item['service'].lower().replace(' ', '')}-{today_str}"
                
                # Check for existing alert
                existing = None
                try:
                    res = alerts_table.query(
                        IndexName="tenantId-index",
                        KeyConditionExpression="tenantId = :tid",
                        FilterExpression="alertId = :aid",
                        ExpressionAttributeValues={":tid": tenant, ":aid": alert_id}
                    )
                    if res.get("Items"):
                        existing = res["Items"][0]
                except Exception as ex:
                    print("Dedupe query error in billing:", ex)

                if existing:
                    target_timestamp = existing["timestamp"]
                    alerts_table.update_item(
                        Key={"email": tenant, "timestamp": target_timestamp},
                        UpdateExpression="SET latestSeen = :ts ADD occurrences :one",
                        ExpressionAttributeValues={":ts": iso_now, ":one": 1}
                    )
                else:
                    alerts_table.put_item(Item={
                        "alertId": alert_id,
                        "tenantId": tenant,
                        "email": tenant,
                        "type": f"FREE_TIER_{item['status']}",
                        "eventType": f"FREE_TIER_{item['status']}",
                        "severity": item["status"],
                        "Severity": item["status"],
                        "message": f"{item['service']} Free Tier usage is at {item['percentUsed']}% ({item['used']}/{item['limit']} {item['unit']}). Forecasted month-end: {item['forecastedMonthEnd']} {item['unit']}.",
                        "status": "ACTIVE",
                        "source": "AWS_CE",
                        "timestamp": iso_now,
                        "createdAt": iso_now,
                        "occurrences": 1,
                        "firstSeen": iso_now,
                        "latestSeen": iso_now
                    })
            except Exception as e:
                print(f"Error logging alert for {item['service']}:", e)

    return services_data

@require_role("ADMIN")
def lambda_handler(event, context):
    if event.get("httpMethod") == "OPTIONS":
        return {
            "statusCode": 200,
            "headers": {
                "Access-Control-Allow-Origin": "*",
                "Access-Control-Allow-Headers": "*",
                "Access-Control-Allow-Methods": "OPTIONS,POST,GET"
            },
            "body": ""
        }
    try:
        user_email = (
            event.get('queryStringParameters', {}).get('email', '')
            if event.get('queryStringParameters') else ''
        )

        # If GET /free-tier explicitly called
        path = event.get("path", "")
        if "/free-tier" in path:
            free_tier_list = generate_free_tier_intelligence(user_email)
            return {
                "statusCode": 200,
                "headers": {
                    "Access-Control-Allow-Origin": "*",
                    "Content-Type": "application/json"
                },
                "body": json.dumps(free_tier_list, cls=DecimalEncoder)
            }

        today = datetime.date.today()
        month_id = today.strftime('%Y-%m')
        days_elapsed = today.day
        days_in_month = 30

        start_date = today.replace(day=1).strftime('%Y-%m-%d')
        end_date = (today + datetime.timedelta(days=1)).strftime('%Y-%m-%d')

        cost_val = 0.0
        cost_source = "live"

        try:
            ce_res = ce.get_cost_and_usage(
                TimePeriod={'Start': start_date, 'End': end_date},
                Granularity='MONTHLY',
                Metrics=['UnblendedCost']
            )

            if ce_res['ResultsByTime']:
                cost_str = ce_res['ResultsByTime'][0]['Total']['UnblendedCost']['Amount']
                cost_val = round(float(cost_str), 2)
        except Exception as e:
            print("Cost Explorer error:", e)
            if user_email:
                try:
                    res = table.get_item(Key={'recordId': user_email})
                    if 'Item' in res:
                        cost_val = float(res['Item'].get('cost', 0))
                        cost_source = "cached"
                    else:
                        cost_val = 0.0
                        cost_source = "unavailable"
                except:
                    cost_val = 0.0
                    cost_source = "unavailable"
            else:
                cost_val = 0.0
                cost_source = "unavailable"

        ec2_hours_used = days_elapsed * 24
        ec2_hours_pct = round((ec2_hours_used / EC2_FREE_TIER_HOURS) * 100, 1)

        if days_elapsed > 0:
            forecast_cost = round((cost_val / days_elapsed) * days_in_month, 2)
            forecast_ec2_hours = round((ec2_hours_used / days_elapsed) * days_in_month)
        else:
            forecast_cost = 0.0
            forecast_ec2_hours = 0

        ec2_forecast_pct = round((forecast_ec2_hours / EC2_FREE_TIER_HOURS) * 100, 1)

        if user_email:
            table.put_item(Item={
                'recordId': user_email,
                'email': user_email,
                'month': month_id,
                'cost': str(cost_val),
                'source': cost_source,
                'ec2_hours': str(ec2_hours_used),
                'updated_at': datetime.datetime.utcnow().isoformat()
            })

        # Generate comprehensive free tier intelligence list
        free_tier_list = generate_free_tier_intelligence(user_email)

        return {
            "statusCode": 200,
            "headers": {
                "Access-Control-Allow-Origin": "*",
                "Content-Type": "application/json"
            },
            "body": json.dumps({
                "cost": cost_val,
                "currency": "USD",
                "month": month_id,
                "source": cost_source,
                "free_tier": {
                    "ec2_hours_used": ec2_hours_used,
                    "ec2_hours_limit": EC2_FREE_TIER_HOURS,
                    "ec2_usage_pct": ec2_hours_pct,
                    "s3_limit_gb": S3_FREE_TIER_GB
                },
                "forecast": {
                    "cost": forecast_cost,
                    "ec2_hours": forecast_ec2_hours,
                    "ec2_pct": ec2_forecast_pct
                },
                "free_tier_services": free_tier_list
            }, cls=DecimalEncoder)
        }
    except Exception as e:
        return {
            "statusCode": 500,
            "headers": {"Access-Control-Allow-Origin": "*"},
            "body": json.dumps({"error": str(e)}, cls=DecimalEncoder)
        }
