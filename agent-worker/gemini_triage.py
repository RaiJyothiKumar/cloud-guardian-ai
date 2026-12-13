"""
agent-worker/gemini_triage.py
Google AI Studio Pro Triage Engine with validated JSON schema and offline fallback.
"""

from __future__ import annotations

import json
import os
from typing import Any, Dict

REQUIRED_TRIAGE_KEYS = (
    "root_cause",
    "severity",
    "impact",
    "terraform_patch",
    "aws_cli_fix",
    "recommended_action",
    "target_resource",
)

DEFAULT_GEMINI_MODEL = "gemini-2.5-pro"


def _offline_fallback_triage(
    anomaly: Dict[str, Any],
    resource_meta: Dict[str, Any] | None = None,
    reason: str = "GEMINI_API_KEY not configured",
) -> Dict[str, Any]:
    meta = resource_meta or {}
    resource_id = str(anomaly.get("resource_id") or meta.get("resourceId") or "i-unknown-resource")
    resource_type = str(anomaly.get("resource_type") or meta.get("resourceType") or "EC2").upper()
    contributor = str(anomaly.get("top_contributor") or "cpu")
    severity = str(anomaly.get("severity") or "HIGH").upper()
    if severity not in ("LOW", "MEDIUM", "HIGH", "CRITICAL"):
        severity = "HIGH"

    vector = anomaly.get("vector") or {}
    val = vector.get(contributor, "anomalous")

    if contributor == "cpu":
        root_cause = (
            f"Sustained CPU saturation detected on {resource_id} ({contributor}={val}%), "
            "indicating runaway worker process, thread contention, or undersized instance capacity."
        )
        recommended_action = "RIGHTSIZE_OR_THROTTLE"
        aws_cli_fix = f"aws ec2 stop-instances --instance-ids {resource_id}"
        terraform_patch = (
            f'resource "aws_instance" "remediated_{resource_id.replace("-", "_")}" {{\n'
            f'  instance_type = "t3.large"\n'
            f'  monitoring    = true\n'
            f'  tags = {{ RemediationSource = "CloudGuardianAI" }}\n'
            f"}}"
        )
    elif contributor in ("error_rate", "latency_ms"):
        root_cause = (
            f"Application degradation on {resource_id} ({contributor}={val}), "
            "pointing to downstream timeout, memory leak, or concurrency throttling."
        )
        recommended_action = "REDUCE_CONCURRENCY_OR_RESTART"
        aws_cli_fix = f"aws ec2 reboot-instances --instance-ids {resource_id}"
        terraform_patch = (
            f'resource "aws_cloudwatch_metric_alarm" "err_guard_{resource_id.replace("-", "_")}" {{\n'
            f'  alarm_name          = "cg-high-error-rate-{resource_id}"\n'
            f'  comparison_operator = "GreaterThanThreshold"\n'
            f'  threshold           = 5\n'
            f"}}"
        )
    else:
        root_cause = (
            f"Inbound network traffic burst on {resource_id} ({contributor}={val}), "
            "suggesting unthrottled ingress or anomalous lateral traffic."
        )
        recommended_action = "RESTRICT_INGRESS"
        aws_cli_fix = (
            f"aws ec2 describe-instances --instance-ids {resource_id} "
            "--query 'Reservations[].Instances[].SecurityGroups'"
        )
        terraform_patch = (
            'resource "aws_security_group_rule" "cg_rate_guard" {\n'
            '  type              = "ingress"\n'
            '  from_port         = 443\n'
            '  to_port           = 443\n'
            '  protocol          = "tcp"\n'
            '  cidr_blocks       = ["10.0.0.0/8"]\n'
            "}"
        )

    return {
        "root_cause": root_cause,
        "severity": severity,
        "impact": f"{severity} operational and cost blast-radius on {resource_type} asset {resource_id}.",
        "terraform_patch": terraform_patch,
        "aws_cli_fix": aws_cli_fix,
        "recommended_action": recommended_action,
        "target_resource": resource_id,
        "source": "OFFLINE_FALLBACK",
        "model": "deterministic-fallback",
        "fallback_reason": reason,
    }


def _validate_triage_payload(
    raw_data: Dict[str, Any],
    fallback: Dict[str, Any],
    model_name: str,
) -> Dict[str, Any]:
    validated = dict(fallback)
    for key in REQUIRED_TRIAGE_KEYS:
        val = raw_data.get(key)
        if isinstance(val, str) and val.strip():
            validated[key] = val.strip()
    sev = str(validated.get("severity", "HIGH")).upper()
    validated["severity"] = sev if sev in ("LOW", "MEDIUM", "HIGH", "CRITICAL") else fallback["severity"]
    validated["source"] = "GEMINI_PRO"
    validated["model"] = model_name
    validated.pop("fallback_reason", None)
    return validated


def triage_anomaly(
    anomaly: Dict[str, Any],
    resource_meta: Dict[str, Any] | None = None,
    api_key: str | None = None,
    model: str | None = None,
) -> Dict[str, Any]:
    """Analyze telemetry anomaly using Google AI Studio Gemini Pro with validated JSON output."""
    resolved_key = (api_key if api_key is not None else os.environ.get("GEMINI_API_KEY", "")).strip()
    model_name = (model or os.environ.get("GEMINI_MODEL") or DEFAULT_GEMINI_MODEL).strip()
    fallback = _offline_fallback_triage(anomaly, resource_meta)

    if not resolved_key:
        return fallback

    prompt = (
        "You are Cloud Guardian AI's Senior Cloud SRE & Security Remediation Agent. "
        "Analyze the following IsolationForest telemetry anomaly and resource metadata, "
        "and return ONLY valid JSON containing exact keys: "
        "root_cause, severity (LOW|MEDIUM|HIGH|CRITICAL), impact, terraform_patch, "
        "aws_cli_fix, recommended_action, target_resource.\n\n"
        f"Anomaly:\n{json.dumps(anomaly, indent=2)}\n\n"
        f"Resource Metadata:\n{json.dumps(resource_meta or {}, indent=2)}"
    )

    try:
        from google import genai
        from google.genai import types

        client = genai.Client(api_key=resolved_key)
        resp = client.models.generate_content(
            model=model_name,
            contents=prompt,
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                temperature=0.2,
            ),
        )
        raw_text = (getattr(resp, "text", None) or "").strip()
        parsed = json.loads(raw_text)
        if not isinstance(parsed, dict):
            raise ValueError("Gemini response JSON must be an object")
        return _validate_triage_payload(parsed, fallback, model_name)
    except Exception as exc:
        return _offline_fallback_triage(anomaly, resource_meta, reason=f"Gemini fallback: {exc}")
