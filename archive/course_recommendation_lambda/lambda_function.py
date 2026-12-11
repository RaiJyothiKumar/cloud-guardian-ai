from rbac_utils import require_role
import json
import boto3

dynamodb = boto3.resource('dynamodb')
skill_table = dynamodb.Table('cg_skill_profiles')

# Rich metadata catalog of certifications
AWS_CERTIFICATIONS = [
    {
        "id": "c_prac", "title": "AWS Cloud Practitioner Essentials", "provider": "AWS Skill Builder",
        "duration": "6 hours", "url": "https://explore.skillbuilder.aws/learn/course/external/view/elearning/134/aws-cloud-practitioner-essentials",
        "tags": ["Cloud Foundation", "AWS Compute & Serverless", "Cloud Storage"],
        "difficulty": 1, "roi": 5, "market_demand": 6, "cost": "Free",
        "salary_impact": "Low"
    },
    {
        "id": "c_saa", "title": "AWS Certified Solutions Architect - Associate", "provider": "AWS",
        "duration": "40 hours", "url": "https://aws.amazon.com/certification/certified-solutions-architect-associate/",
        "tags": ["AWS Compute & Serverless", "Cloud Storage", "VPC & Networking", "Cloud Databases", "Infrastructure as Code"],
        "difficulty": 3, "roi": 9, "market_demand": 10, "cost": "$150",
        "salary_impact": "High"
    },
    {
        "id": "c_sec", "title": "AWS Certified Security - Specialty", "provider": "AWS",
        "duration": "40 hours", "url": "https://aws.amazon.com/certification/certified-security-specialty/",
        "tags": ["IAM & Security", "Monitoring & Observability"],
        "difficulty": 4, "roi": 8, "market_demand": 8, "cost": "$300",
        "salary_impact": "Very High"
    },
    {
        "id": "c_dev", "title": "AWS Certified Developer - Associate", "provider": "AWS",
        "duration": "30 hours", "url": "https://aws.amazon.com/certification/certified-developer-associate/",
        "tags": ["AWS Compute & Serverless", "Cloud Databases", "Automation & Orchestration"],
        "difficulty": 3, "roi": 8, "market_demand": 9, "cost": "$150",
        "salary_impact": "High"
    },
    {
        "id": "c_net", "title": "AWS Certified Advanced Networking - Specialty", "provider": "AWS",
        "duration": "50 hours", "url": "https://aws.amazon.com/certification/certified-advanced-networking-specialty/",
        "tags": ["VPC & Networking", "Infrastructure as Code"],
        "difficulty": 5, "roi": 7, "market_demand": 7, "cost": "$300",
        "salary_impact": "Very High"
    },
    {
        "id": "c_sys", "title": "AWS Certified SysOps Administrator - Associate", "provider": "AWS",
        "duration": "35 hours", "url": "https://aws.amazon.com/certification/certified-sysops-admin-associate/",
        "tags": ["Monitoring & Observability", "Automation & Orchestration", "AWS Compute & Serverless"],
        "difficulty": 3, "roi": 8, "market_demand": 8, "cost": "$150",
        "salary_impact": "High"
    }
]

def generate_recommendations(user_skills, maturity):
    user_skill_names = [s['skill'] for s in user_skills]
    
    scored_certs = []
    
    for cert in AWS_CERTIFICATIONS:
        score = 0
        
        # Match based on current skills
        matches = len(set(cert["tags"]).intersection(set(user_skill_names)))
        score += matches * 10
        
        # Adjust for operational maturity
        if maturity == "Novice":
            score += (3 - cert["difficulty"]) * 5  # prefers easier
        elif maturity == "Proficient":
            score += (cert["difficulty"] == 3) * 10 # prefers associate
        elif maturity == "Advanced":
            score += (cert["difficulty"] > 3) * 15 # prefers specialty/pro
            
        # Factoring in market demand and ROI
        score += cert["roi"] * 2
        score += cert["market_demand"] * 2
        
        # We don't want to recommend if the score is very low (no relevance)
        # But if they have no skills, we want Cloud Practitioner
        
        scored_certs.append({
            "cert": cert,
            "score": score
        })
        
    # Sort by score descending
    scored_certs.sort(key=lambda x: x["score"], reverse=True)
    
    # Return top 3 recommendations
    top_certs = [sc["cert"] for sc in scored_certs[:3]]
    
    # If nothing matched well and no skills, just return Practitioner
    if not user_skill_names:
        return [AWS_CERTIFICATIONS[0]]
        
    return top_certs

@require_role("VIEWER")
def lambda_handler(event, context):
    if event.get("httpMethod") == "OPTIONS":
        return {"statusCode": 200, "headers": {"Access-Control-Allow-Origin": "*", "Access-Control-Allow-Headers": "*", "Access-Control-Allow-Methods": "OPTIONS,POST,GET"}, "body": ""}
    
    try:
        user_id = event.get('queryStringParameters', {}).get('userId', 'govindurai1981@gmail.com') if event.get('queryStringParameters') else 'govindurai1981@gmail.com'

        skills = []
        maturity = "Novice"
        
        try:
            res = skill_table.get_item(Key={'userId': user_id})
            if 'Item' in res:
                skills = res['Item'].get('skills', [])
                maturity = res['Item'].get('operational_maturity', "Novice")
        except:
            pass
            
        courses = generate_recommendations(skills, maturity)
        
        # Format response matching existing frontend expectations
        recommendations = []
        for c in courses:
            recommendations.append({
                "id": c["id"],
                "title": c["title"],
                "provider": c["provider"],
                "duration": c["duration"],
                "url": c["url"],
                "metadata": {
                    "difficulty": c["difficulty"],
                    "roi": c["roi"],
                    "market_demand": c["market_demand"],
                    "salary_impact": c["salary_impact"]
                }
            })

        return {
            "statusCode": 200,
            "headers": {"Access-Control-Allow-Origin": "*"},
            "body": json.dumps({"recommendations": recommendations})
        }
    except Exception as e:
        return {"statusCode": 500, "headers": {"Access-Control-Allow-Origin": "*"}, "body": json.dumps({"error": str(e)})}

