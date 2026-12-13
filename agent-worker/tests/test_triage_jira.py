"""
agent-worker/tests/test_triage_jira.py
Unit and mocked HTTP contract tests for Gemini Pro triage & Jira Cloud REST v3 client.
"""

import json
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

from gemini_triage import REQUIRED_TRIAGE_KEYS, triage_anomaly
from jira_client import create_remediation_ticket


SAMPLE_ANOMALY = {
    "resource_id": "i-0a1b2c3d4e5f67890",
    "resource_type": "EC2",
    "tenantId": "demo-org-001",
    "is_anomaly": True,
    "confidence": 0.94,
    "severity": "CRITICAL",
    "top_contributor": "cpu",
    "vector": {"cpu": 98.2, "network_in": 150.0, "error_rate": 0.4, "latency_ms": 90.0},
}


def test_gemini_offline_fallback_schema_without_api_key(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    res = triage_anomaly(SAMPLE_ANOMALY, {"env": "staging"})
    assert res["source"] == "OFFLINE_FALLBACK"
    for key in REQUIRED_TRIAGE_KEYS:
        assert key in res and str(res[key]).strip()
    assert res["target_resource"] == "i-0a1b2c3d4e5f67890"
    assert res["severity"] == "CRITICAL"


def test_gemini_live_contract_with_mocked_sdk():
    fake_json = json.dumps(
        {
            "root_cause": "Runaway crypto-miner process consuming 98% vCPU",
            "severity": "CRITICAL",
            "impact": "Production API latency degradation",
            "terraform_patch": 'resource "aws_instance" "app" { instance_type = "c6i.large" }',
            "aws_cli_fix": "aws ec2 stop-instances --instance-ids i-0a1b2c3d4e5f67890",
            "recommended_action": "STOP_INSTANCE",
            "target_resource": "i-0a1b2c3d4e5f67890",
        }
    )
    mock_client = MagicMock()
    mock_client.models.generate_content.return_value = SimpleNamespace(text=fake_json)

    with patch("google.genai.Client", return_value=mock_client):
        res = triage_anomaly(SAMPLE_ANOMALY, {"env": "prod"}, api_key="fake-test-key", model="gemini-2.5-pro")

    assert res["source"] == "GEMINI_PRO"
    assert res["model"] == "gemini-2.5-pro"
    assert "crypto-miner" in res["root_cause"]
    assert res["aws_cli_fix"].startswith("aws ec2 stop-instances")


def test_jira_dry_run_payload_without_credentials(monkeypatch):
    for var in ("JIRA_BASE_URL", "JIRA_EMAIL", "JIRA_API_TOKEN"):
        monkeypatch.delenv(var, raising=False)

    triage = triage_anomaly(SAMPLE_ANOMALY)
    ticket = create_remediation_ticket(SAMPLE_ANOMALY, triage, project_key="SEC")
    assert ticket["mode"] == "DRY_RUN"
    assert ticket["issueKey"].startswith("SEC-DRY-")
    adf = ticket["payload"]["fields"]["description"]
    assert adf["type"] == "doc" and adf["version"] == 1
    assert any(block.get("type") == "codeBlock" for block in adf["content"])


def test_jira_live_rest_v3_http_contract():
    triage = triage_anomaly(SAMPLE_ANOMALY)
    mock_resp = MagicMock()
    mock_resp.json.return_value = {"id": "10042", "key": "CG-142", "self": "https://acme.atlassian.net/rest/api/3/issue/10042"}

    with patch("jira_client.requests.post", return_value=mock_resp) as mock_post:
        ticket = create_remediation_ticket(
            SAMPLE_ANOMALY,
            triage,
            base_url="https://acme.atlassian.net",
            email="bot@acme.io",
            api_token="jira-secret-token",
            project_key="CG",
        )

    assert ticket["mode"] == "LIVE_JIRA"
    assert ticket["issueKey"] == "CG-142"
    assert ticket["issueUrl"] == "https://acme.atlassian.net/browse/CG-142"
    mock_post.assert_called_once()
    call_kwargs = mock_post.call_args.kwargs
    assert mock_post.call_args.args[0] == "https://acme.atlassian.net/rest/api/3/issue"
    assert call_kwargs["auth"] == ("bot@acme.io", "jira-secret-token")
    assert call_kwargs["json"]["fields"]["project"]["key"] == "CG"
