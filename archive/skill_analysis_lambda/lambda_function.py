from rbac_utils import require_role
import json
import boto3
import datetime

dynamodb = boto3.resource('dynamodb')
sts_client = boto3.client('sts')

table = dynamodb.Table('cg_skill_profiles')
settings_table = dynamodb.Table('cg_settings')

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

def analyze_aws_activity(user_id, role_arn):
    ct = boto3.client('cloudtrail')
    
    if role_arn:
        try:
            creds = sts_client.assume_role(
                RoleArn=role_arn,
                RoleSessionName=f"CloudGuardianSkills_{user_id.replace('@','_')}"
            )['Credentials']
            ct = boto3.client('cloudtrail', aws_access_key_id=creds['AccessKeyId'], aws_secret_access_key=creds['SecretAccessKey'], aws_session_token=creds['SessionToken'])
        except Exception as e:
            print("STS error:", e)

    end_time = datetime.datetime.utcnow()
    start_time = end_time - datetime.timedelta(days=7)
    
    events = []
    try:
        res = ct.lookup_events(StartTime=start_time, EndTime=end_time, MaxResults=200)
        events = res.get('Events', [])
    except Exception as e:
        print("CloudTrail error:", e)

    metrics = {
        'infrastructure': 0, 'compute': 0, 'storage': 0, 'database': 0,
        'security': 0, 'automation': 0, 'network': 0, 'monitoring': 0
    }

    for e in events:
        src = e.get('EventSource', '').lower()
        if 'cloudformation' in src or 'terraform' in src: metrics['infrastructure'] += 1
        elif 'ec2' in src or 'lambda' in src or 'ecs' in src: metrics['compute'] += 1
        elif 's3' in src or 'efs' in src: metrics['storage'] += 1
        elif 'dynamodb' in src or 'rds' in src or 'elasticache' in src: metrics['database'] += 1
        elif 'iam' in src or 'kms' in src or 'waf' in src or 'guardduty' in src: metrics['security'] += 1
        elif 'events' in src or 'states' in src: metrics['automation'] += 1
        elif 'vpc' in src or 'route53' in src or 'elasticloadbalancing' in src: metrics['network'] += 1
        elif 'cloudwatch' in src or 'xray' in src: metrics['monitoring'] += 1

    skills = []
    
    def add_skill(name, count, weight=3):
        if count > 0:
            level = "Expert" if count > 30 else "Intermediate" if count > 10 else "Beginner"
            score = min(100, 20 + (count * weight))
            skills.append({"skill": name, "level": level, "score": score})

    add_skill("Infrastructure as Code", metrics['infrastructure'], 5)
    add_skill("AWS Compute & Serverless", metrics['compute'], 2)
    add_skill("Cloud Storage", metrics['storage'], 3)
    add_skill("Cloud Databases", metrics['database'], 4)
    add_skill("IAM & Security", metrics['security'], 3)
    add_skill("Automation & Orchestration", metrics['automation'], 4)
    add_skill("VPC & Networking", metrics['network'], 5)
    add_skill("Monitoring & Observability", metrics['monitoring'], 3)

    if not skills:
        skills.append({"skill": "Cloud Foundation", "level": "Beginner", "score": 25})

    # Dynamic Achievements Engine
    achievements = []
    if metrics['infrastructure'] > 10: achievements.append("Infrastructure Maestro")
    if metrics['security'] > 20: achievements.append("Security Champion")
    if metrics['automation'] > 5: achievements.append("Automation Expert")
    if metrics['compute'] > 50: achievements.append("Compute Heavyweight")
    if len(skills) >= 5: achievements.append("Full Stack Cloud Engineer")

    # Calculate overall maturity
    total_events = sum(metrics.values())
    maturity = "Advanced" if total_events > 150 else "Proficient" if total_events > 50 else "Novice"

    return skills, achievements, maturity

@require_role("VIEWER")
def lambda_handler(event, context):
    if event.get("httpMethod") == "OPTIONS":
        return {"statusCode": 200, "headers": {"Access-Control-Allow-Origin": "*", "Access-Control-Allow-Headers": "*", "Access-Control-Allow-Methods": "OPTIONS,POST,GET"}, "body": ""}
    try:
        user_id = event.get('queryStringParameters', {}).get('userId', 'govindurai1981@gmail.com') if event.get('queryStringParameters') else 'govindurai1981@gmail.com'
        
        role_arn = get_tenant_role(user_id)
        skills, achievements, maturity = analyze_aws_activity(user_id, role_arn)

        table.put_item(Item={
            'userId': user_id,
            'skills': skills,
            'achievements': achievements,
            'operational_maturity': maturity,
            'last_analyzed': datetime.datetime.utcnow().isoformat()
        })
        
        return {
            "statusCode": 200,
            "headers": {"Access-Control-Allow-Origin": "*"},
            "body": json.dumps({"userId": user_id, "skills": skills, "achievements": achievements, "maturity": maturity})
        }
    except Exception as e:
        return {"statusCode": 500, "headers": {"Access-Control-Allow-Origin": "*"}, "body": json.dumps({"error": str(e)})}

