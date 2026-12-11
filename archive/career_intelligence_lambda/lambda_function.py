from rbac_utils import require_role
import json
import boto3
import datetime
import urllib.request

dynamodb = boto3.resource('dynamodb')
career_table = dynamodb.Table('cg_career_profiles')
skill_table = dynamodb.Table('cg_skill_profiles')
settings_table = dynamodb.Table('cg_settings')

CAREER_PATHS = [
    {
        "title": "Cloud Architect",
        "base_salary": 140000,
        "required_skills": ["Infrastructure as Code", "VPC & Networking", "Cloud Databases"]
    },
    {
        "title": "DevSecOps Engineer",
        "base_salary": 135000,
        "required_skills": ["IAM & Security", "Automation & Orchestration", "Monitoring & Observability"]
    },
    {
        "title": "Serverless Developer",
        "base_salary": 130000,
        "required_skills": ["AWS Compute & Serverless", "Cloud Databases", "Automation & Orchestration"]
    },
    {
        "title": "Cloud Infrastructure Engineer",
        "base_salary": 125000,
        "required_skills": ["Infrastructure as Code", "Cloud Storage", "AWS Compute & Serverless"]
    }
]

def analyze_github(username):
    # Minimal GitHub public API evaluation
    if not username:
        return 0, 0
    try:
        url = f"https://api.github.com/users/{username}/repos?per_page=10&sort=updated"
        req = urllib.request.Request(url, headers={'User-Agent': 'CloudGuardian-AI'})
        with urllib.request.urlopen(req, timeout=3) as response:
            repos = json.loads(response.read().decode())
            
        repo_count = len(repos)
        stars = sum(r.get('stargazers_count', 0) for r in repos)
        forks = sum(r.get('forks_count', 0) for r in repos)
        
        bonus_score = min(20, repo_count * 2) + min(10, stars) + min(10, forks)
        return repo_count, bonus_score
    except Exception as e:
        print("GitHub Error:", e)
        return 0, 0

@require_role("VIEWER")
def lambda_handler(event, context):
    if event.get("httpMethod") == "OPTIONS":
        return {"statusCode": 200, "headers": {"Access-Control-Allow-Origin": "*", "Access-Control-Allow-Headers": "*", "Access-Control-Allow-Methods": "OPTIONS,POST,GET"}, "body": ""}
    
    try:
        params = event.get('queryStringParameters') or {}
        user_id = params.get('userId', 'govindurai1981@gmail.com')
        
        # 1. Fetch Skills
        skills = []
        maturity = "Novice"
        achievements = []
        try:
            res = skill_table.get_item(Key={'userId': user_id})
            if 'Item' in res:
                skills = res['Item'].get('skills', [])
                maturity = res['Item'].get('operational_maturity', 'Novice')
                achievements = res['Item'].get('achievements', [])
        except:
            pass

        # 2. Fetch Settings for GitHub Username
        github_user = ""
        try:
            res = settings_table.get_item(Key={'email': user_id})
            if 'Item' in res:
                github_user = res['Item'].get('github_username', '')
        except:
            pass

        # 3. Evaluate GitHub
        repo_count, gh_bonus = analyze_github(github_user)

        # 4. Generate Dynamic Career Paths
        paths = []
        user_skill_names = [s['skill'] for s in skills]

        for path in CAREER_PATHS:
            match_score = 40  # Base
            
            # Add points for required skills
            matched_skills = set(path["required_skills"]).intersection(set(user_skill_names))
            match_score += len(matched_skills) * 10
            
            # Add points for maturity
            if maturity == "Advanced": match_score += 15
            elif maturity == "Proficient": match_score += 10
            
            # Add points for achievements
            match_score += len(achievements) * 2

            # Add GitHub bonus
            match_score += gh_bonus
            
            match_score = min(99, int(match_score))
            
            if match_score > 60:
                salary_modifier = (match_score - 60) * 500
                low_salary = path["base_salary"] + salary_modifier - 10000
                high_salary = path["base_salary"] + salary_modifier + 25000
                
                paths.append({
                    "title": path["title"],
                    "match": match_score,
                    "salary_range": f"${low_salary//1000}k - ${high_salary//1000}k",
                    "readiness": "High" if match_score >= 85 else "Medium"
                })

        if not paths:
             paths.append({"title": "Cloud Support Associate", "match": 75, "salary_range": "$70k - $90k", "readiness": "Medium"})

        # Sort by best match
        paths.sort(key=lambda x: x["match"], reverse=True)

        career_table.put_item(Item={
            'userId': user_id,
            'career_paths': paths,
            'github_repos_analyzed': repo_count,
            'last_analyzed': datetime.datetime.utcnow().isoformat()
        })
        
        return {
            "statusCode": 200,
            "headers": {"Access-Control-Allow-Origin": "*"},
            "body": json.dumps({
                "userId": user_id,
                "career_paths": paths,
                "github_repos_analyzed": repo_count,
                "github_bonus_applied": gh_bonus
            })
        }
    except Exception as e:
        return {"statusCode": 500, "headers": {"Access-Control-Allow-Origin": "*"}, "body": json.dumps({"error": str(e)})}

