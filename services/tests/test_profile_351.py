"""
services/tests/test_profile_351.py
Unit tests for Task 3.5.1 (Module P.1-P.4 + Restored Skill/Career/Roadmap Lambdas):
- Restored /skills, /career, /roadmap work via shared.aws_clients without hardcoded emails
- POST/GET /profile/resume extracts skills/certifications/experience
- POST /profile/github handles deterministic repo metrics & offline fallback
- POST /profile/linkedin extracts skills & seniority
- GET /profile/knowledge-graph merges AWS + Resume + GitHub + LinkedIn and tags resume-only skills as CLAIMED_UNVERIFIED
- Cross-tenant user profile read returns 403
"""

import json
import sys
from unittest.mock import patch

import jwt

from pathlib import Path

SERVICES_DIR = Path(__file__).resolve().parents[1]
if str(SERVICES_DIR) not in sys.path:
    sys.path.insert(0, str(SERVICES_DIR))

import rbac_utils
from shared.aws_clients import JWT_SECRET
from skill_analysis_lambda import lambda_function as skills_mod
from career_intelligence_lambda import lambda_function as career_mod
from course_recommendation_lambda import lambda_function as roadmap_mod
from profile_intelligence_lambda import lambda_function as profile_mod


class FakeCareerTable:
    def __init__(self, key_fields):
        self.key_fields = [key_fields] if isinstance(key_fields, str) else list(key_fields)
        self.rows = {}

    def _k(self, d):
        return tuple(d[f] for f in self.key_fields)

    def put_item(self, Item):
        self.rows[self._k(Item)] = dict(Item)

    def get_item(self, Key):
        item = self.rows.get(self._k(Key))
        return {"Item": dict(item)} if item else {}

    def update_item(self, Key, UpdateExpression=None, ExpressionAttributeValues=None, **kwargs):
        k = self._k(Key)
        item = dict(self.rows.get(k) or Key)
        for ek, ev in (ExpressionAttributeValues or {}).items():
            if ek == ":u":
                item["github_username"] = ev
        self.rows[k] = item
        return {"Attributes": item}

    def query(self, **kwargs):
        return {"Items": []}


def _token(email, tid, role="ENGINEER"):
    return jwt.encode({"email": email, "tenantId": tid, "role": role}, JWT_SECRET, algorithm="HS256")


def _event(method, path, token, body=None, params=None):
    return {
        "httpMethod": method,
        "path": path,
        "queryStringParameters": params,
        "headers": {"Authorization": f"Bearer {token}"},
        "body": json.dumps(body) if body is not None else "",
        "requestContext": {"identity": {"sourceIp": "127.0.0.1"}},
    }


def test_p1_to_p4_ingestion_knowledge_graph_and_claimed_unverified():
    tid = "tenant-career-a"
    other_tid = "tenant-career-b"
    user_email = "alice@acme.io"
    tok = _token(user_email, tid, "ENGINEER")
    other_tok = _token("bob@other.io", other_tid, "ADMIN")

    tenants = FakeCareerTable(["tenantId"])
    members = FakeCareerTable(["tenantId", "userId"])
    career_tbl = FakeCareerTable(["userId"])
    skill_tbl = FakeCareerTable(["userId"])
    settings_tbl = FakeCareerTable(["email"])
    conns_tbl = FakeCareerTable(["tenantId", "accountId"])

    tenants.put_item({"tenantId": tid, "status": "ACTIVE"})
    tenants.put_item({"tenantId": other_tid, "status": "ACTIVE"})
    members.put_item({"tenantId": tid, "userId": user_email, "role": "ENGINEER", "status": "ACTIVE"})
    members.put_item({"tenantId": other_tid, "userId": "bob@other.io", "role": "ADMIN", "status": "ACTIVE"})
    # Seed AWS CloudTrail verified skills for Alice
    skill_tbl.put_item({
        "userId": user_email,
        "tenantId": tid,
        "skills": [
            {"skill": "IAM & Security", "level": "Expert", "score": 88},
            {"skill": "Cloud Storage", "level": "Intermediate", "score": 70},
        ],
        "achievements": ["Security Champion"],
        "operational_maturity": "Proficient",
    })

    with (
        patch.object(rbac_utils, "tenants_table", tenants),
        patch.object(rbac_utils, "members_table", members),
        patch.object(profile_mod, "career_table", career_tbl),
        patch.object(profile_mod, "skill_table", skill_tbl),
        patch.object(profile_mod, "settings_table", settings_tbl),
        patch.object(skills_mod, "table", skill_tbl),
        patch.object(skills_mod, "settings_table", settings_tbl),
        patch.object(skills_mod, "connections_table", conns_tbl),
        patch.object(career_mod, "career_table", career_tbl),
        patch.object(career_mod, "skill_table", skill_tbl),
        patch.object(career_mod, "settings_table", settings_tbl),
        patch.object(roadmap_mod, "skill_table", skill_tbl),
        patch.object(roadmap_mod, "career_table", career_tbl),
    ):
        # 1. Resume upload (P.1) with Kubernetes (not in AWS or GitHub) + IAM & Security
        r_res = profile_mod.lambda_handler(
            _event(
                "POST",
                "/profile/resume",
                tok,
                {
                    "fileName": "alice_cv.pdf",
                    "resumeText": "Senior Cloud Security Engineer with 6 years experience in AWS, IAM security, Terraform, Kubernetes, and Python.",
                },
            ),
            None,
        )
        assert r_res["statusCode"] == 200
        res_body = json.loads(r_res["body"])["resumeData"]
        assert "Kubernetes" in res_body["skills"]
        assert res_body["experienceYears"] == 6

        # 2. GitHub ingestion (P.2) with Terraform + Python + Docker (NO Kubernetes)
        r_gh = profile_mod.lambda_handler(
            _event(
                "POST",
                "/profile/github",
                tok,
                {
                    "githubUsername": "alice-sec",
                    "repos": [
                        {"name": "vpc-terraform", "description": "AWS Terraform modules", "language": "HCL", "stargazers_count": 5, "forks_count": 2, "topics": ["aws", "terraform"]},
                        {"name": "scanner", "description": "Python Docker CI workflow", "language": "Python", "stargazers_count": 3, "forks_count": 0, "topics": ["docker", "github-actions"]},
                    ],
                },
            ),
            None,
        )
        assert r_gh["statusCode"] == 200
        gh_data = json.loads(r_gh["body"])["githubData"]
        assert gh_data["hasIaC"] is True
        assert gh_data["hasDocker"] is True
        assert gh_data["hasCicd"] is True

        # 3. LinkedIn paste (P.3)
        r_li = profile_mod.lambda_handler(
            _event(
                "POST",
                "/profile/linkedin",
                tok,
                {"headline": "Senior Cloud Engineer", "linkedinText": "AWS security and Python automation, 6 years experience."},
            ),
            None,
        )
        assert r_li["statusCode"] == 200
        assert json.loads(r_li["body"])["linkedinData"]["seniority"] == "Senior"

        # 4. Knowledge Graph (P.4) merges all sources and marks Kubernetes CLAIMED_UNVERIFIED
        r_kg = profile_mod.lambda_handler(_event("GET", "/profile/knowledge-graph", tok), None)
        assert r_kg["statusCode"] == 200
        kg = json.loads(r_kg["body"])
        by_name = {n["skill"]: n for n in kg["nodes"]}
        assert by_name["Kubernetes"]["status"] == "CLAIMED_UNVERIFIED"
        assert by_name["Kubernetes"]["verified"] is False
        assert by_name["Infrastructure as Code"]["status"] == "VERIFIED"
        assert "GITHUB" in by_name["Infrastructure as Code"]["sources"]
        assert by_name["IAM & Security"]["verified"] is True
        assert kg["summary"]["claimedUnverifiedCount"] >= 1

        # 5. Restored /career & /roadmap return 200 and obey tenant isolation
        r_car = career_mod.lambda_handler(_event("GET", "/career", tok), None)
        assert r_car["statusCode"] == 200
        assert len(json.loads(r_car["body"])["career_paths"]) >= 1

        r_road = roadmap_mod.lambda_handler(_event("GET", "/roadmap", tok), None)
        assert r_road["statusCode"] == 200
        assert len(json.loads(r_road["body"])["recommendations"]) >= 1

        # 6. Cross-tenant query from bob@other.io targeting alice@acme.io returns 403
        r_iso = career_mod.lambda_handler(_event("GET", "/career", other_tok, params={"userId": user_email}), None)
        assert r_iso["statusCode"] == 403
