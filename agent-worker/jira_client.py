"""
agent-worker/jira_client.py
Jira Cloud REST v3 Ticket Creator with ADF formatting and clean offline DRY_RUN fallback.
"""

from __future__ import annotations

import os
from typing import Any, Dict
import requests


def _build_adf_description(anomaly: Dict[str, Any], triage: Dict[str, Any]) -> Dict[str, Any]:
    resource_id = triage.get("target_resource") or anomaly.get("resource_id") or "unknown-resource"
    confidence = anomaly.get("confidence", "N/A")
    severity = triage.get("severity", anomaly.get("severity", "HIGH"))
    root_cause = triage.get("root_cause", anomaly.get("reason", "Anomaly detected"))
    impact = triage.get("impact", "Operational degradation detected.")
    tf_patch = triage.get("terraform_patch", "# No Terraform patch provided")
    cli_fix = triage.get("aws_cli_fix", "# No AWS CLI command provided")

    return {
        "type": "doc",
        "version": 1,
        "content": [
            {
                "type": "paragraph",
                "content": [
                    {
                        "type": "text",
                        "text": (
                            f"Cloud Guardian AI detected a {severity} anomaly on {resource_id} "
                            f"(IsolationForest confidence: {confidence}, triage source: {triage.get('source', 'AGENT')})."
                        ),
                    }
                ],
            },
            {
                "type": "heading",
                "attrs": {"level": 3},
                "content": [{"type": "text", "text": "Root Cause & Impact"}],
            },
            {
                "type": "paragraph",
                "content": [{"type": "text", "text": f"Root Cause: {root_cause}\nImpact: {impact}"}],
            },
            {
                "type": "heading",
                "attrs": {"level": 3},
                "content": [{"type": "text", "text": "Recommended Terraform Patch"}],
            },
            {
                "type": "codeBlock",
                "attrs": {"language": "hcl"},
                "content": [{"type": "text", "text": tf_patch}],
            },
            {
                "type": "heading",
                "attrs": {"level": 3},
                "content": [{"type": "text", "text": "Recommended AWS CLI Remediation"}],
            },
            {
                "type": "codeBlock",
                "attrs": {"language": "bash"},
                "content": [{"type": "text", "text": cli_fix}],
            },
        ],
    }


def _map_jira_priority(severity: str) -> str:
    mapping = {
        "CRITICAL": "Highest",
        "HIGH": "High",
        "MEDIUM": "Medium",
        "LOW": "Low",
    }
    return mapping.get(str(severity or "HIGH").upper(), "High")


def create_remediation_ticket(
    anomaly: Dict[str, Any],
    triage: Dict[str, Any],
    base_url: str | None = None,
    email: str | None = None,
    api_token: str | None = None,
    project_key: str | None = None,
) -> Dict[str, Any]:
    """Create a Jira Cloud REST v3 ticket or return a deterministic DRY_RUN ticket payload."""
    jira_url = (base_url if base_url is not None else os.environ.get("JIRA_BASE_URL", "")).strip().rstrip("/")
    jira_email = (email if email is not None else os.environ.get("JIRA_EMAIL", "")).strip()
    jira_token = (api_token if api_token is not None else os.environ.get("JIRA_API_TOKEN", "")).strip()
    jira_project = (project_key if project_key is not None else os.environ.get("JIRA_PROJECT_KEY", "CG")) or "CG"

    resource_id = triage.get("target_resource") or anomaly.get("resource_id") or "unknown"
    severity = str(triage.get("severity") or anomaly.get("severity") or "HIGH").upper()
    summary = f"[Cloud Guardian AI][{severity}] Anomaly on {resource_id}: {triage.get('recommended_action', 'INVESTIGATE')}"

    payload = {
        "fields": {
            "project": {"key": jira_project},
            "summary": summary[:250],
            "issuetype": {"name": os.environ.get("JIRA_ISSUE_TYPE", "Task")},
            "priority": {"name": _map_jira_priority(severity)},
            "labels": ["cloud-guardian-ai", "automated-triage", severity.lower()],
            "description": _build_adf_description(anomaly, triage),
        }
    }

    if not (jira_url and jira_email and jira_token):
        dry_key = f"{jira_project}-DRY-{abs(hash(summary)) % 9000 + 1000}"
        return {
            "issueKey": dry_key,
            "issueUrl": f"https://jira-dry-run.local/browse/{dry_key}",
            "mode": "DRY_RUN",
            "payload": payload,
        }

    endpoint = f"{jira_url}/rest/api/3/issue"
    resp = requests.post(
        endpoint,
        auth=(jira_email, jira_token),
        headers={"Accept": "application/json", "Content-Type": "application/json"},
        json=payload,
        timeout=15,
    )
    resp.raise_for_status()
    data = resp.json()
    issue_key = data.get("key") or f"{jira_project}-UNKNOWN"
    return {
        "issueKey": issue_key,
        "issueUrl": f"{jira_url}/browse/{issue_key}",
        "mode": "LIVE_JIRA",
        "payload": payload,
        "response": data,
    }
