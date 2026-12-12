"""
services/course_recommendation_lambda/lambda_function.py
Module P.10 Certification Recommender & 3-Cadence Rolling Roadmap (Daily / Weekly / Monthly).
"""

import json

from rbac_utils import require_role
from shared.aws_clients import (
    DEFAULT_ADMIN_EMAIL,
    DEFAULT_TENANT_ID,
    get_resource,
    json_default,
)

dynamodb = get_resource("dynamodb")
skill_table = dynamodb.Table("cg_skill_profiles")
career_table = dynamodb.Table("cg_career_profiles")

CORS_HEADERS = {
    "Content-Type": "application/json",
    "Access-Control-Allow-Origin": "*",
    "Access-Control-Allow-Headers": "*",
    "Access-Control-Allow-Methods": "OPTIONS,POST,GET",
}

AWS_CERTIFICATIONS = [
    {
        "id": "c_prac",
        "title": "AWS Cloud Practitioner Essentials",
        "provider": "AWS Skill Builder",
        "duration": "6 hours",
        "url": "https://explore.skillbuilder.aws/learn/course/external/view/elearning/134/aws-cloud-practitioner-essentials",
        "tags": ["Cloud Foundation", "AWS Compute & Serverless", "Cloud Storage"],
        "difficulty": 1,
        "roi": 5,
        "market_demand": 6,
        "cost": "Free",
        "salary_impact": "Low",
    },
    {
        "id": "c_saa",
        "title": "AWS Certified Solutions Architect - Associate",
        "provider": "AWS",
        "duration": "40 hours",
        "url": "https://aws.amazon.com/certification/certified-solutions-architect-associate/",
        "tags": ["AWS Compute & Serverless", "Cloud Storage", "VPC & Networking", "Cloud Databases", "Infrastructure as Code"],
        "difficulty": 3,
        "roi": 9,
        "market_demand": 10,
        "cost": "$150",
        "salary_impact": "High",
    },
    {
        "id": "c_sec",
        "title": "AWS Certified Security - Specialty",
        "provider": "AWS",
        "duration": "40 hours",
        "url": "https://aws.amazon.com/certification/certified-security-specialty/",
        "tags": ["IAM & Security", "Monitoring & Observability"],
        "difficulty": 4,
        "roi": 8,
        "market_demand": 8,
        "cost": "$300",
        "salary_impact": "Very High",
    },
    {
        "id": "c_dev",
        "title": "AWS Certified Developer - Associate",
        "provider": "AWS",
        "duration": "30 hours",
        "url": "https://aws.amazon.com/certification/certified-developer-associate/",
        "tags": ["AWS Compute & Serverless", "Cloud Databases", "Automation & Orchestration"],
        "difficulty": 3,
        "roi": 8,
        "market_demand": 9,
        "cost": "$150",
        "salary_impact": "High",
    },
    {
        "id": "c_net",
        "title": "AWS Certified Advanced Networking - Specialty",
        "provider": "AWS",
        "duration": "50 hours",
        "url": "https://aws.amazon.com/certification/certified-advanced-networking-specialty/",
        "tags": ["VPC & Networking", "Infrastructure as Code"],
        "difficulty": 5,
        "roi": 7,
        "market_demand": 7,
        "cost": "$300",
        "salary_impact": "Very High",
    },
    {
        "id": "c_sys",
        "title": "AWS Certified SysOps Administrator - Associate",
        "provider": "AWS",
        "duration": "35 hours",
        "url": "https://aws.amazon.com/certification/certified-sysops-admin-associate/",
        "tags": ["Monitoring & Observability", "Automation & Orchestration", "AWS Compute & Serverless"],
        "difficulty": 3,
        "roi": 8,
        "market_demand": 8,
        "cost": "$150",
        "salary_impact": "High",
    },
]


def _response(code, body):
    return {
        "statusCode": code,
        "headers": dict(CORS_HEADERS),
        "body": json.dumps(body, default=json_default),
    }


def generate_recommendations(user_skills, maturity):
    user_skill_names = [s.get("skill") for s in user_skills if s.get("skill")]
    scored_certs = []

    for cert in AWS_CERTIFICATIONS:
        score = 0
        matches = len(set(cert["tags"]).intersection(set(user_skill_names)))
        score += matches * 10
        if maturity == "Novice":
            score += (3 - cert["difficulty"]) * 5
        elif maturity == "Proficient":
            score += (cert["difficulty"] == 3) * 10
        elif maturity == "Advanced":
            score += (cert["difficulty"] > 3) * 15
        score += cert["roi"] * 2
        score += cert["market_demand"] * 2
        scored_certs.append({"cert": cert, "score": score})

    scored_certs.sort(key=lambda x: x["score"], reverse=True)
    if not user_skill_names:
        return [AWS_CERTIFICATIONS[0]]
    return [sc["cert"] for sc in scored_certs[:3]]


def build_rolling_roadmap(skills, career_profile, target_role="cloud-security-architect"):
    growth_map = career_profile.get("verifiedGrowth") or {}
    resume_skills = (career_profile.get("resumeData") or {}).get("skills", [])
    verified_names = {s.get("skill") for s in skills if s.get("skill")} | {
        k for k, v in growth_map.items() if isinstance(v, dict) and v.get("verified")
    }
    unverified = [s for s in resume_skills if s not in verified_names]
    focus_skill = unverified[0] if unverified else "Terraform & IAM Least-Privilege"

    completed_labs = len(growth_map) + len(career_profile.get("interviewSessions") or [])
    daily = [
        {
            "id": "day-1",
            "title": f"Verify hands-on lab: {focus_skill}",
            "estimatedMinutes": 35,
            "priority": "HIGH",
            "type": "HANDS_ON",
        },
        {
            "id": "day-2",
            "title": "Review 1 IAM policy attack path & write unit assertion",
            "estimatedMinutes": 25,
            "priority": "MEDIUM",
            "type": "SECURITY_DRILL",
        },
    ]
    weekly = [
        {
            "id": "week-1",
            "focus": f"Close {target_role.replace('-', ' ').title()} verification gaps",
            "deliverable": f"Ship reproducible IaC/security lab for {focus_skill} and trigger Verify Growth",
            "estimatedHours": 4,
        },
        {
            "id": "week-2",
            "focus": "Mock Architecture & STAR Interview Sprint",
            "deliverable": "Complete 2 Security Engineer / Cloud Architect interview prep rounds",
            "estimatedHours": 3,
        },
    ]
    monthly = [
        {
            "id": "month-1",
            "theme": "Production Security Governance & Certification Readiness",
            "milestone": "Achieve >= 85% verified Knowledge Graph match + complete Security Specialty practice exam",
            "targetOutcome": "Promotion / Senior Role Readiness",
        },
    ]
    based_on_velocity = {
        "completedMilestones": completed_labs,
        "weeklyHoursTarget": 6 if completed_labs < 3 else 8,
        "paceStatus": "ACCELERATING" if completed_labs >= 2 else "STEADY",
        "targetRole": target_role,
    }
    return {
        "daily": daily,
        "weekly": weekly,
        "monthly": monthly,
        "basedOnVelocity": based_on_velocity,
        "unverifiedGaps": unverified,
    }


@require_role("VIEWER")
def lambda_handler(event, context):
    if str(event.get("httpMethod", "")).upper() == "OPTIONS":
        return _response(200, "OK")

    try:
        claims = event.get("requestContext", {}).get("authorizer", {})
        tenant_id = claims.get("tenantId", DEFAULT_TENANT_ID)
        caller_email = str(claims.get("email", DEFAULT_ADMIN_EMAIL)).lower().strip()
        caller_role = str(claims.get("role", "VIEWER")).upper()

        params = event.get("queryStringParameters") or {}
        requested_user = str(params.get("userId") or "").lower().strip()
        if requested_user and requested_user != caller_email:
            if caller_role not in ("ADMIN", "TEAMOWNER", "OWNER", "SUPEROWNER"):
                return _response(403, {"message": "Cross-user roadmap access denied"})
            existing = skill_table.get_item(Key={"userId": requested_user}).get("Item")
            if existing and existing.get("tenantId") and existing.get("tenantId") != tenant_id:
                return _response(403, {"message": "Cross-tenant roadmap access denied"})
            user_id = requested_user
        else:
            user_id = caller_email

        skills = []
        maturity = "Novice"
        res = skill_table.get_item(Key={"userId": user_id})
        if "Item" in res:
            item = res["Item"]
            if item.get("tenantId") and item.get("tenantId") != tenant_id:
                return _response(403, {"message": "Tenant mismatch on skill profile"})
            skills = item.get("skills", [])
            maturity = item.get("operational_maturity", "Novice")

        career_profile = {}
        res_c = career_table.get_item(Key={"userId": user_id})
        if "Item" in res_c:
            item_c = res_c["Item"]
            if item_c.get("tenantId") and item_c.get("tenantId") != tenant_id:
                return _response(403, {"message": "Tenant mismatch on career profile"})
            career_profile = item_c

        target_role = str(params.get("targetRole") or "cloud-security-architect").strip()
        courses = generate_recommendations(skills, maturity)
        recommendations = [
            {
                "id": c["id"],
                "title": c["title"],
                "provider": c["provider"],
                "duration": c["duration"],
                "url": c["url"],
                "metadata": {
                    "difficulty": c["difficulty"],
                    "roi": c["roi"],
                    "market_demand": c["market_demand"],
                    "salary_impact": c["salary_impact"],
                },
            }
            for c in courses
        ]
        rolling = build_rolling_roadmap(skills, career_profile, target_role=target_role)

        return _response(
            200,
            {
                "userId": user_id,
                "tenantId": tenant_id,
                "recommendations": recommendations,
                "daily": rolling["daily"],
                "weekly": rolling["weekly"],
                "monthly": rolling["monthly"],
                "basedOnVelocity": rolling["basedOnVelocity"],
                "unverifiedGaps": rolling["unverifiedGaps"],
            },
        )
    except Exception as exc:
        return _response(500, {"error": str(exc)})
