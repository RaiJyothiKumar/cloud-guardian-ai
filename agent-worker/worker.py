"""
agent-worker/worker.py
Autonomous Cloud Guardian AI Remediation Worker.
Pipeline: Telemetry/SQS -> IsolationForest -> Gemini Pro Triage -> Jira Cloud ->
          Production Safety Floor Gate -> Approval Queue (cg_approvals) + Alert/Audit Logs.
"""

from __future__ import annotations

import argparse
import datetime
import json
import os
import sys
import time
import uuid
from decimal import Decimal
from pathlib import Path
from typing import Any, Dict, List

WORKER_DIR = Path(__file__).resolve().parent
REPO_SERVICES_DIR = WORKER_DIR.parent / "services"
for candidate in (str(WORKER_DIR), str(REPO_SERVICES_DIR)):
    if Path(candidate).exists() and candidate not in sys.path:
        sys.path.insert(0, candidate)

from anomaly_detector import TelemetryAnomalyDetector
from gemini_triage import triage_anomaly
from jira_client import create_remediation_ticket
from safety_floor import validate_action
from shared.aws_clients import (
    DEFAULT_ADMIN_EMAIL,
    DEFAULT_INSTANCE_ID,
    DEFAULT_TENANT_ID,
    get_client,
    get_resource,
    write_audit_event,
)


def _iso_now() -> str:
    return datetime.datetime.now(datetime.timezone.utc).isoformat().replace("+00:00", "Z")


def _to_dynamo(value: Any) -> Any:
    if isinstance(value, float):
        return Decimal(str(round(value, 6)))
    if isinstance(value, dict):
        return {k: _to_dynamo(v) for k, v in value.items() if v is not None}
    if isinstance(value, list):
        return [_to_dynamo(v) for v in value]
    return value


def get_demo_anomaly_windows() -> List[Dict[str, Any]]:
    """Deterministic anomaly windows for --inject-demo-anomaly and verification runs."""
    return [
        {
            "resource_id": DEFAULT_INSTANCE_ID or "i-staging-worker-01",
            "resource_type": "EC2_INSTANCE",
            "tenantId": DEFAULT_TENANT_ID,
            "tags": {"env": "staging", "team": "platform"},
            "cpu": 96.4,
            "network_in": 195.0,
            "error_rate": 14.2,
            "latency_ms": 620.0,
            "timestamp": _iso_now(),
        }
    ]


def _poll_sqs_windows(queue_url: str, max_messages: int = 5) -> List[Dict[str, Any]]:
    if not queue_url:
        return []
    windows: List[Dict[str, Any]] = []
    try:
        sqs = get_client("sqs")
        resp = sqs.receive_message(
            QueueUrl=queue_url,
            MaxNumberOfMessages=max_messages,
            WaitTimeSeconds=1,
        )
        for msg in resp.get("Messages", []):
            try:
                body = json.loads(msg.get("Body") or "{}")
                if isinstance(body, dict):
                    windows.append(body)
                sqs.delete_message(QueueUrl=queue_url, ReceiptHandle=msg["ReceiptHandle"])
            except Exception as exc:
                print(f"[agent-worker] Failed parsing SQS telemetry message: {exc}")
    except Exception as exc:
        print(f"[agent-worker] SQS polling skipped: {exc}")
    return windows


def process_telemetry_batch(
    windows: List[Dict[str, Any]],
    detector: TelemetryAnomalyDetector | None = None,
    dynamodb_resource: Any = None,
) -> List[Dict[str, Any]]:
    """Run full Stage 4 triage/Jira/SafetyFloor/Approvals pipeline over telemetry windows."""
    if not windows:
        return []

    det = detector or TelemetryAnomalyDetector().fit()
    ddb = dynamodb_resource or get_resource("dynamodb")
    approvals_table = ddb.Table("cg_approvals")
    alerts_table = ddb.Table("cg_alerts")

    outcomes: List[Dict[str, Any]] = []

    for window in windows:
        anomaly = det.score_window(window)
        if not anomaly.get("is_anomaly"):
            outcomes.append({"status": "NORMAL", "resource_id": window.get("resource_id")})
            continue

        tenant_id = str(window.get("tenantId") or DEFAULT_TENANT_ID)
        resource_id = str(window.get("resource_id") or anomaly.get("resource_id") or DEFAULT_INSTANCE_ID)
        resource_meta = {
            "resourceId": resource_id,
            "resourceType": str(window.get("resource_type") or "EC2_INSTANCE"),
            "tags": window.get("tags") or {},
            "hasCustomerData": bool(window.get("hasCustomerData", False)),
        }

        triage = triage_anomaly(anomaly, resource_meta)
        jira = create_remediation_ticket(anomaly, triage)
        safe, safety_reason = validate_action(resource_meta, triage.get("recommended_action", "INVESTIGATE"))

        now_iso = _iso_now()
        alert_id = f"AI-{uuid.uuid4().hex[:8].upper()}"

        alert_item = _to_dynamo(
            {
                "email": DEFAULT_ADMIN_EMAIL,
                "timestamp": now_iso,
                "alertId": alert_id,
                "tenantId": tenant_id,
                "level": "HIGH" if triage["severity"] in ("CRITICAL", "HIGH") else "MEDIUM",
                "severity": triage["severity"],
                "Severity": triage["severity"],
                "status": "DETECTED" if safe else "BLOCKED_BY_SAFETY_FLOOR",
                "source": "AGENT_WORKER",
                "resourceId": resource_id,
                "message": f"[{triage['severity']}] {triage['root_cause']}",
                "rootCause": triage["root_cause"],
                "jiraIssueKey": jira.get("issueKey"),
                "jiraIssueUrl": jira.get("issueUrl"),
                "aiConfidence": anomaly.get("confidence"),
            }
        )
        alerts_table.put_item(Item=alert_item)

        if not safe:
            write_audit_event(
                tenant_id=tenant_id,
                user="agent-worker",
                event_type="AGENT_ACTION_BLOCKED_SAFETY_FLOOR",
                resource_type=resource_meta["resourceType"],
                resource_id=resource_id,
                result="BLOCKED",
                risk="HIGH",
                extra={
                    "reason": safety_reason,
                    "jiraIssueKey": jira.get("issueKey"),
                    "recommendedAction": triage.get("recommended_action"),
                },
            )
            outcomes.append(
                {
                    "status": "BLOCKED_BY_SAFETY_FLOOR",
                    "reason": safety_reason,
                    "resource_id": resource_id,
                    "anomaly": anomaly,
                    "triage": triage,
                    "jira": jira,
                }
            )
            continue

        approval_id = f"AGT-{uuid.uuid4().hex[:8].upper()}"
        expires_iso = (
            datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(hours=48)
        ).isoformat().replace("+00:00", "Z")

        approval_item = _to_dynamo(
            {
                "tenantId": tenant_id,
                "approvalId": approval_id,
                "requestId": approval_id,
                "requestedBy": "agent-worker",
                "requestedByRole": "AI_AGENT",
                "action": f"AGENT_{triage['recommended_action']}",
                "actionPayload": {
                    "resourceId": resource_id,
                    "resourceType": resource_meta["resourceType"],
                    "tags": resource_meta["tags"],
                    "severity": triage["severity"],
                    "confidence": anomaly.get("confidence"),
                    "topContributor": anomaly.get("top_contributor"),
                },
                "jiraIssueKey": jira.get("issueKey"),
                "jiraIssueUrl": jira.get("issueUrl"),
                "rootCause": triage["root_cause"],
                "terraformPatch": triage["terraform_patch"],
                "awsCliFix": triage["aws_cli_fix"],
                "aiConfidence": anomaly.get("confidence"),
                "severity": triage["severity"],
                "approversRequired": ["ADMIN", "OWNER", "SUPEROWNER"],
                "approvals": [],
                "status": "PENDING",
                "createdAt": now_iso,
                "expiresAt": expires_iso,
            }
        )
        approvals_table.put_item(Item=approval_item)

        write_audit_event(
            tenant_id=tenant_id,
            user="agent-worker",
            event_type="AGENT_REMEDIATION_QUEUED",
            resource_type="APPROVAL_REQUEST",
            resource_id=approval_id,
            result="SUCCESS",
            risk="MEDIUM",
            extra={
                "targetResource": resource_id,
                "jiraIssueKey": jira.get("issueKey"),
                "triageSource": triage.get("source"),
            },
        )
        outcomes.append(
            {
                "status": "QUEUED_FOR_APPROVAL",
                "approvalId": approval_id,
                "resource_id": resource_id,
                "anomaly": anomaly,
                "triage": triage,
                "jira": jira,
            }
        )

    return outcomes


def run_cycle(inject_demo: bool = False) -> List[Dict[str, Any]]:
    queue_url = os.environ.get("AGENT_SQS_QUEUE_URL", "").strip()
    windows = _poll_sqs_windows(queue_url)
    if inject_demo:
        windows.extend(get_demo_anomaly_windows())
    return process_telemetry_batch(windows)


def main(argv: List[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Cloud Guardian AI Autonomous Triage Worker")
    parser.add_argument("--once", action="store_true", help="Run a single telemetry cycle and exit")
    parser.add_argument("--inject-demo-anomaly", action="store_true", help="Inject synthetic anomaly telemetry")
    parser.add_argument("--interval", type=int, default=int(os.environ.get("AGENT_POLL_INTERVAL", "60")))
    args = parser.parse_args(argv)

    print(f"[agent-worker] Started (once={args.once}, inject_demo={args.inject_demo_anomaly})")
    if args.once:
        outcomes = run_cycle(inject_demo=args.inject_demo_anomaly)
        print(json.dumps(outcomes, default=str, indent=2))
        return 0

    while True:
        try:
            outcomes = run_cycle(inject_demo=False)
            if outcomes:
                print(f"[agent-worker] Processed {len(outcomes)} telemetry windows")
        except Exception as exc:
            print(f"[agent-worker] Cycle error: {exc}")
        time.sleep(max(5, args.interval))


if __name__ == "__main__":
    raise SystemExit(main())
