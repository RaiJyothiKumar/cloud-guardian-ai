from rbac_utils import require_role
import json
from shared.aws_clients import get_resource

dynamodb = get_resource('dynamodb')
prediction_table = dynamodb.Table('cg_predictions')

@require_role("VIEWER")
def lambda_handler(event, context):
    # CORS preflight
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
        # Get user email from query string (matches frontend pattern)
        user_email = (
            event.get('queryStringParameters', {}).get('email', '')
            if event.get('queryStringParameters') else ''
        )

        # Try to get latest prediction for this user from cg_predictions (PK: recordId)
        item = {}
        if user_email:
            try:
                res = prediction_table.get_item(Key={'recordId': user_email})
                item = res.get('Item', {})
            except Exception as e:
                print("Prediction DB Error:", e)

        usage = float(item.get('usage', 0))
        risk = item.get('risk', 'SAFE')
        score = float(item.get('score', 100))

        advices = []

        if risk == 'HIGH':
            advices.append({"title": "Critical Usage Spike", "description": "We detected an anomaly. Consider reviewing EC2 instance traffic.", "type": "critical"})
            advices.append({"title": "Scale Up Recommended", "description": "Your CPU usage is consistently high. Auto-scaling is recommended.", "type": "warning"})
        elif risk == 'MEDIUM':
            advices.append({"title": "Moderate Load", "description": "Traffic is increasing. Keep an eye on resource utilization.", "type": "warning"})
        else:
            if usage < 5:
                advices.append({"title": "Underutilized Instance", "description": "Instance is mostly idle. Consider downsizing to t3.nano to save costs.", "type": "info"})
            else:
                advices.append({"title": "Optimal Performance", "description": "Your instance is running optimally with no anomalies.", "type": "success"})

        # Add a generic security advice
        advices.append({"title": "Security Review", "description": "Ensure your security groups only allow necessary ports.", "type": "info"})

        return {
            "statusCode": 200,
            "headers": {"Access-Control-Allow-Origin": "*"},
            "body": json.dumps({
                "score": score,
                "risk": risk,
                "advices": advices
            })
        }
    except Exception as e:
        return {
            "statusCode": 500,
            "headers": {"Access-Control-Allow-Origin": "*"},
            "body": json.dumps({"error": str(e)})
        }

