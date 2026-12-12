"""
services/tests/test_career_352.py
Unit tests for Task 3.5.2 (Module P.5-P.13):
- GET /market/intelligence queries cg_market_data (P.6)
- GET /career returns V2 Knowledge-Graph-backed matchPercent, salaryRange, prepTimeEstimate, applyLinks (P.5)
- POST /profile/mentor-session supports all 4 personas and persists sessions (P.7)
- POST /profile/interview-prep + GET /profile/interview-sessions persist Q&A sets (P.8)
- POST /profile/verify-growth promotes skill -> boosts GET /career matchPercent & unlocks achievements (P.9)
- GET /profile/roadmap returns 3-cadence daily/weekly/monthly roadmap (P.10)
- GET /profile/learning-progress + POST /profile/certifications evaluate COMMON/RARE/EPIC badges (P.11-P.13)
"""

import json
import sys
from pathlib import Path
from unittest.mock import patch

import jwt

SERVICES_DIR = Path(__file__).resolve().parents[1]
if str(SERVICES_DIR) not in sys.path:
    sys.path.insert(0, str(SERVICES_DIR))

import rbac_utils
from shared.aws_clients import JWT_SECRET
from career_intelligence_lambda import lambda_function as career_mod
from course_recommendation_lambda import lambda_function as roadmap_mod
from market_intelligence_lambda import lambda_function as market_mod
from profile_intelligence_lambda import lambda_function as profile_mod


class FakeP2Table:
    def __init__(self, key_fields):
        self.key_fields = list(key_fields)
        self.rows = {}

    def _k(self, d):
        return tuple(d[f] for f in self.key_fields)

    def put_item(self, Item):
        self.rows[self._k(Item)] = dict(Item)

    def get_item(self, Key):
        item = self.rows.get(self._k(Key))
        return {"Item": dict(item)} if item else {}

    def scan(self, **kwargs):
        return {"Items": [dict(v) for v in self.rows.values()]}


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


def test_p5_to_p13_end_to_end_and_growth_boost():
    tid = "tenant-352"
    user_email = "builder@acme.io"
    tok = _token(user_email, tid, "ENGINEER")

    tenants = FakeP2Table(["tenantId"])
    members = FakeP2Table(["tenantId", "userId"])
    career_tbl = FakeP2Table(["userId"])
    skill_tbl = FakeP2Table(["userId"])
    settings_tbl = FakeP2Table(["email"])
    market_tbl = FakeP2Table(["roleId", "location"])
    audit_tbl = FakeP2Table(["tenantId", "timestamp"])

    tenants.put_item({"tenantId": tid, "status": "ACTIVE"})
    members.put_item({"tenantId": tid, "userId": user_email, "role": "ENGINEER", "status": "ACTIVE"})
    skill_tbl.put_item({"userId": user_email, "tenantId": tid, "skills": [{"skill": "AWS", "level": "Beginner", "score": 45}], "achievements": [], "operational_maturity": "Novice"})
    market_tbl.put_item({
        "roleId": "senior-devops",
        "location": "US",
        "title": "Senior DevOps Engineer",
        "salaryRange": "$145,000 - $188,000 USD",
        "demandTrendYoY": "+22% YoY",
        "openRolesEstimate": 18400,
    })

    with (
        patch.object(rbac_utils, "tenants_table", tenants),
        patch.object(rbac_utils, "members_table", members),
        patch.object(profile_mod, "career_table", career_tbl),
        patch.object(profile_mod, "skill_table", skill_tbl),
        patch.object(profile_mod, "settings_table", settings_tbl),
        patch.object(career_mod, "career_table", career_tbl),
        patch.object(career_mod, "skill_table", skill_tbl),
        patch.object(career_mod, "settings_table", settings_tbl),
        patch.object(career_mod, "market_table", market_tbl),
        patch.object(roadmap_mod, "skill_table", skill_tbl),
        patch.object(roadmap_mod, "career_table", career_tbl),
        patch.object(market_mod, "market_table", market_tbl),
        patch("shared.aws_clients.get_resource") as mock_get_res,
    ):
        mock_get_res.return_value.Table.return_value = audit_tbl

        # 1. Market intelligence query (P.6)
        r_mkt = market_mod.lambda_handler(_event("GET", "/market/intelligence", tok, params={"targetRole": "senior-devops", "location": "US"}), None)
        assert r_mkt["statusCode"] == 200
        assert json.loads(r_mkt["body"])["market"]["demandTrendYoY"] == "+22% YoY"

        # 2. Baseline Career Match V2 (P.5)
        r_c1 = career_mod.lambda_handler(_event("GET", "/career", tok, params={"targetRole": "senior-devops"}), None)
        assert r_c1["statusCode"] == 200
        c1_body = json.loads(r_c1["body"])
        assert c1_body["knowledgeGraphBacked"] is True
        base_match = c1_body["matchPercent"]

        # 3. Mentor & Interview Prep (P.7 & P.8)
        r_mnt = profile_mod.lambda_handler(
            _event("POST", "/profile/mentor-session", tok, {"persona": "Security Engineer", "targetRole": "senior-devops"}),
            None,
        )
        assert r_mnt["statusCode"] == 200
        assert json.loads(r_mnt["body"])["session"]["persona"] == "Security Engineer"

        r_int = profile_mod.lambda_handler(
            _event("POST", "/profile/interview-prep", tok, {"targetRole": "senior-devops", "focusSkill": "Terraform"}),
            None,
        )
        assert r_int["statusCode"] == 200
        assert len(json.loads(r_int["body"])["session"]["questions"]) == 3

        r_int_list = profile_mod.lambda_handler(_event("GET", "/profile/interview-sessions", tok), None)
        assert r_int_list["statusCode"] == 200
        assert len(json.loads(r_int_list["body"])["sessions"]) == 1

        # 4. Certifications (P.13) & Verify Growth (P.9)
        r_cert = profile_mod.lambda_handler(
            _event("POST", "/profile/certifications", tok, {"name": "AWS Certified Security - Specialty", "provider": "AWS", "status": "EARNED"}),
            None,
        )
        assert r_cert["statusCode"] == 200

        r_grow = profile_mod.lambda_handler(_event("POST", "/profile/verify-growth", tok, params={"skill": "Terraform"}), None)
        assert r_grow["statusCode"] == 200
        assert json.loads(r_grow["body"])["verified"] is True

        # 5. Re-check Career Match V2 -> matchPercent MUST increase!
        r_c2 = career_mod.lambda_handler(_event("GET", "/career", tok, params={"targetRole": "senior-devops"}), None)
        c2_body = json.loads(r_c2["body"])
        assert c2_body["matchPercent"] > base_match
        assert "Infrastructure as Code" in c2_body["strongSkills"]

        # 6. 3-Cadence Roadmap (P.10) & Learning Progress / Achievements (P.11-P.12)
        r_rm = roadmap_mod.lambda_handler(_event("GET", "/profile/roadmap", tok), None)
        assert r_rm["statusCode"] == 200
        rm_body = json.loads(r_rm["body"])
        assert len(rm_body["daily"]) >= 1 and len(rm_body["weekly"]) >= 1 and len(rm_body["monthly"]) >= 1

        r_lp = profile_mod.lambda_handler(_event("GET", "/profile/learning-progress", tok), None)
        assert r_lp["statusCode"] == 200
        lp_body = json.loads(r_lp["body"])
        earned_titles = [a["title"] for a in lp_body["achievements"] if a["earned"]]
        assert "Infrastructure as Code Architect" in earned_titles
        assert "Certified Cloud Specialist" in earned_titles
