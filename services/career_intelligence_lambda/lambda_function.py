"""
services/career_intelligence_lambda/lambda_function.py
Module P.5 Career Matching Engine V2 (Knowledge-Graph-Backed + Market Benchmarks).
"""

import datetime
import json
import urllib.request

from rbac_utils import require_role
from shared.aws_clients import (
    DEFAULT_ADMIN_EMAIL,
    DEFAULT_TENANT_ID,
    get_resource,
    json_default,
)

dynamodb = get_resource("dynamodb")
career_table = dynamodb.Table("cg_career_profiles")
skill_table = dynamodb.Table("cg_skill_profiles")
settings_table = dynamodb.Table("cg_settings")
market_table = dynamodb.Table("cg_market_data")

CORS_HEADERS = {
    "Content-Type": "application/json",
    "Access-Control-Allow-Origin": "*",
    "Access-Control-Allow-Headers": "*",
    "Access-Control-Allow-Methods": "OPTIONS,POST,GET",
}

CAREER_PATHS = [
    {
        "roleId": "cloud-security-architect",
        "title": "Cloud Security Architect",
        "base_salary": 168000,
        "required_skills": ["IAM & Security", "Infrastructure as Code", "VPC & Networking", "Monitoring & Observability", "AWS"],
        "applyLinks": [
            {"platform": "LinkedIn Jobs", "url": "https://www.linkedin.com/jobs/search/?keywords=Cloud%20Security%20Architect"},
            {"platform": "Wellfound", "url": "https://wellfound.com/role/l/cloud-security-engineer"},
        ],
    },
    {
        "roleId": "senior-devops",
        "title": "Senior DevOps Engineer",
        "base_salary": 145000,
        "required_skills": ["Infrastructure as Code", "CI/CD & DevOps", "Kubernetes", "Docker", "AWS"],
        "applyLinks": [
            {"platform": "LinkedIn Jobs", "url": "https://www.linkedin.com/jobs/search/?keywords=Senior%20DevOps%20Engineer"},
            {"platform": "Indeed", "url": "https://www.indeed.com/jobs?q=Senior+DevOps+Engineer"},
        ],
    },
    {
        "roleId": "platform-engineer",
        "title": "Platform Engineer",
        "base_salary": 150000,
        "required_skills": ["Kubernetes", "Docker", "Infrastructure as Code", "Python", "CI/CD & DevOps"],
        "applyLinks": [
            {"platform": "LinkedIn Jobs", "url": "https://www.linkedin.com/jobs/search/?keywords=Platform%20Engineer"},
        ],
    },
    {
        "roleId": "sre-lead",
        "title": "Site Reliability Engineer Lead",
        "base_salary": 160000,
        "required_skills": ["Monitoring & Observability", "AWS Compute & Serverless", "Python", "Kubernetes", "CI/CD & DevOps"],
        "applyLinks": [
            {"platform": "LinkedIn Jobs", "url": "https://www.linkedin.com/jobs/search/?keywords=Site%20Reliability%20Engineer"},
        ],
    },
]


def _response(code, body):
    return {
        "statusCode": code,
        "headers": dict(CORS_HEADERS),
        "body": json.dumps(body, default=json_default),
    }


def _normalize_skill(name):
    low = str(name or "").strip().lower()
    mapping = {
        "terraform": "Infrastructure as Code",
        "iac": "Infrastructure as Code",
        "security": "IAM & Security",
        "iam": "IAM & Security",
        "ci/cd": "CI/CD & DevOps",
        "devops": "CI/CD & DevOps",
    }
    return mapping.get(low, str(name or "").strip())


def compute_career_profile(user_id, tenant_id, target_role="", location="US"):
    skills = []
    maturity = "Novice"
    achievements = []
    res_sk = skill_table.get_item(Key={"userId": user_id})
    if "Item" in res_sk:
        item = res_sk["Item"]
        if not item.get("tenantId") or item.get("tenantId") == tenant_id:
            skills = item.get("skills", [])
            maturity = item.get("operational_maturity", "Novice")
            achievements = item.get("achievements", [])

    existing_career = {}
    res_c = career_table.get_item(Key={"userId": user_id})
    if "Item" in res_c:
        item_c = res_c["Item"]
        if item_c.get("tenantId") and item_c["tenantId"] != tenant_id:
            raise PermissionError("Tenant mismatch on career profile")
        existing_career = dict(item_c)

    # Collect multi-source skill evidence (Knowledge Graph V2)
    verified_skills = set()
    claimed_skills = set()

    for s in skills:
        if s.get("skill"):
            verified_skills.add(_normalize_skill(s["skill"]))

    gh = existing_career.get("githubData") or {}
    for s in gh.get("verifiedSkills", []):
        verified_skills.add(_normalize_skill(s))

    growth_map = existing_career.get("verifiedGrowth") or {}
    for g_skill, g_info in growth_map.items():
        if isinstance(g_info, dict) and g_info.get("verified"):
            verified_skills.add(_normalize_skill(g_skill))

    certs = existing_career.get("certifications") or []
    for cert in certs:
        if isinstance(cert, dict) and str(cert.get("status", "EARNED")).upper() == "EARNED":
            verified_skills.add("AWS")

    resume = existing_career.get("resumeData") or {}
    for s in resume.get("skills", []):
        norm = _normalize_skill(s)
        if norm not in verified_skills:
            claimed_skills.add(norm)

    linkedin = existing_career.get("linkedinData") or {}
    for s in linkedin.get("skills", []):
        norm = _normalize_skill(s)
        if norm not in verified_skills:
            claimed_skills.add(norm)

    repo_count = int(gh.get("repoCount", existing_career.get("github_repos_analyzed", 0)) or 0)
    gh_bonus = min(15, repo_count * 2) + (5 if gh.get("hasIaC") else 0) + (5 if gh.get("hasCicd") else 0)

    paths = []
    for path in CAREER_PATHS:
        req = path["required_skills"]
        strong = [s for s in req if s in verified_skills]
        weak = [s for s in req if s in claimed_skills and s not in verified_skills]
        missing = [s for s in req if s not in verified_skills and s not in claimed_skills]

        base = 35
        score = base + len(strong) * 11 + len(weak) * 4 + gh_bonus // 2 + len(certs) * 3 + len(achievements) * 2
        if maturity == "Advanced":
            score += 10
        elif maturity == "Proficient":
            score += 6
        match_pct = min(99, max(40, int(score)))

        salary_range = ""
        try:
            mkt = market_table.get_item(Key={"roleId": path["roleId"], "location": location}).get("Item")
            if mkt and mkt.get("salaryRange"):
                salary_range = mkt["salaryRange"]
        except Exception:
            pass
        if not salary_range:
            low = path["base_salary"] + max(0, match_pct - 60) * 400
            high = low + 45000
            salary_range = f"${low // 1000}k - ${high // 1000}k"

        gaps_cnt = len(weak) + len(missing)
        prep_est = "Ready Now" if gaps_cnt == 0 else f"{max(2, gaps_cnt * 2)}-{max(4, gaps_cnt * 3)} weeks"

        paths.append(
            {
                "roleId": path["roleId"],
                "title": path["title"],
                "match": match_pct,
                "matchPercent": match_pct,
                "salary_range": salary_range,
                "salaryRange": salary_range,
                "readiness": "High" if match_pct >= 80 else "Medium" if match_pct >= 60 else "Developing",
                "strongSkills": strong,
                "weakSkills": weak,
                "missingSkills": missing,
                "prepTimeEstimate": prep_est,
                "applyLinks": path["applyLinks"],
            }
        )

    paths.sort(key=lambda x: x["matchPercent"], reverse=True)
    selected = next((p for p in paths if target_role and p["roleId"] == target_role), paths[0])

    return {
        "paths": paths,
        "selected": selected,
        "verifiedSkills": sorted(verified_skills),
        "claimedSkills": sorted(claimed_skills),
        "repoCount": repo_count,
        "ghBonus": gh_bonus,
        "existingCareer": existing_career,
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
                return _response(403, {"message": "Cross-user career profile access denied"})
            existing_c = career_table.get_item(Key={"userId": requested_user}).get("Item")
            if existing_c and existing_c.get("tenantId") and existing_c.get("tenantId") != tenant_id:
                return _response(403, {"message": "Cross-tenant career profile access denied"})
            user_id = requested_user
        else:
            user_id = caller_email

        target_role = str(params.get("targetRole") or "").strip().lower()
        location = str(params.get("location") or "US").upper().strip()

        computed = compute_career_profile(user_id, tenant_id, target_role=target_role, location=location)
        selected = computed["selected"]

        merged_career = dict(computed["existingCareer"])
        merged_career.update(
            {
                "userId": user_id,
                "tenantId": tenant_id,
                "career_paths": computed["paths"],
                "careerScore": selected["matchPercent"],
                "github_repos_analyzed": computed["repoCount"],
                "last_analyzed": datetime.datetime.now(datetime.timezone.utc).isoformat().replace("+00:00", "Z"),
            }
        )
        career_table.put_item(Item=merged_career)

        return _response(
            200,
            {
                "userId": user_id,
                "tenantId": tenant_id,
                "career_paths": computed["paths"],
                "targetRole": selected["roleId"],
                "targetRoleTitle": selected["title"],
                "matchPercent": selected["matchPercent"],
                "strongSkills": selected["strongSkills"],
                "weakSkills": selected["weakSkills"],
                "missingSkills": selected["missingSkills"],
                "salaryRange": selected["salaryRange"],
                "prepTimeEstimate": selected["prepTimeEstimate"],
                "applyLinks": selected["applyLinks"],
                "knowledgeGraphBacked": True,
                "evidence": {
                    "verifiedSkills": computed["verifiedSkills"],
                    "claimedUnverifiedSkills": computed["claimedSkills"],
                    "githubReposAnalyzed": computed["repoCount"],
                    "githubBonusApplied": computed["ghBonus"],
                },
            },
        )
    except PermissionError as exc:
        return _response(403, {"message": str(exc)})
    except Exception as exc:
        return _response(500, {"error": str(exc)})
