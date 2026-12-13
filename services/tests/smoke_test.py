"""
services/tests/smoke_test.py
Automated Stage 1 end-to-end smoke test suite targeting the local FastAPI gateway
and Floci DynamoDB stack (http://localhost:8000).
"""

import argparse
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from typing import Any, Dict, List, Optional, Tuple


DEFAULT_BASE_URL = os.environ.get("SMOKE_BASE_URL", "http://localhost:8000").rstrip("/")
ADMIN_EMAIL = os.environ.get("DEFAULT_ADMIN_EMAIL", "admin@cloudguardian.local")
ADMIN_PASSWORD = os.environ.get("SMOKE_ADMIN_PASSWORD", "Admin@12345")


def http_call(
    base_url: str,
    method: str,
    path: str,
    token: Optional[str] = None,
    payload: Optional[Dict[str, Any]] = None,
    timeout: int = 15,
) -> Tuple[int, Any, str]:
    url = f"{base_url}{path}"
    headers = {"Content-Type": "application/json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"

    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    req = urllib.request.Request(url=url, data=data, headers=headers, method=method.upper())

    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read().decode("utf-8", errors="replace")
            return resp.status, _parse_json_maybe(raw), raw
    except urllib.error.HTTPError as exc:
        raw = exc.read().decode("utf-8", errors="replace")
        return exc.code, _parse_json_maybe(raw), raw
    except Exception as exc:
        return 0, {"error": str(exc)}, str(exc)


def _parse_json_maybe(raw: str) -> Any:
    if not raw:
        return {}
    try:
        parsed = json.loads(raw)
        if isinstance(parsed, dict) and isinstance(parsed.get("body"), str):
            try:
                inner = json.loads(parsed["body"])
                return inner
            except Exception:
                return parsed
        return parsed
    except Exception:
        return {"raw": raw}


def run_smoke_suite(base_url: str) -> Tuple[List[Dict[str, Any]], bool]:
    results: List[Dict[str, Any]] = []
    token: Optional[str] = None
    created_key_id: Optional[str] = None
    created_alert_email: Optional[str] = None
    created_alert_ts: Optional[str] = None
    created_alert_id = f"smoke-alert-{int(time.time())}"

    def record(name: str, method: str, path: str, status: int, ok: bool, detail: str):
        results.append(
            {
                "endpoint": name,
                "method": method,
                "path": path,
                "status": status,
                "result": "PASS" if ok else "FAIL",
                "detail": detail,
            }
        )

    # 1. GET /health
    st, data, raw = http_call(base_url, "GET", "/health")
    ok = st == 200 and isinstance(data, dict) and data.get("status") == "ok"
    record("Health", "GET", "/health", st, ok, f"endpoint={data.get('awsEndpointUrl', 'unknown')}" if isinstance(data, dict) else raw[:80])

    # 2. POST /login
    st, data, raw = http_call(
        base_url,
        "POST",
        "/login",
        payload={"email": ADMIN_EMAIL, "password": ADMIN_PASSWORD},
    )
    if st == 200 and isinstance(data, dict) and data.get("token"):
        token = data["token"]
        record("Auth Login", "POST", "/login", st, True, f"role={data.get('role')} tenant={data.get('tenantId')}")
    else:
        record("Auth Login", "POST", "/login", st, False, f"Missing token: {raw[:100]}")
        return results, False

    encoded_email = urllib.parse.quote(ADMIN_EMAIL)

    # 3. GET /sessions
    st, data, raw = http_call(base_url, "GET", "/sessions", token=token)
    ok = st == 200 and isinstance(data, dict) and ("recentActivity" in data or "sessions" in data or "currentDevice" in data)
    record("Sessions List", "GET", "/sessions", st, ok, "session summary returned" if ok else raw[:100])

    # 4. POST /api-keys -> GET /api-keys -> DELETE /api-keys
    st, data, raw = http_call(base_url, "POST", "/api-keys", token=token, payload={"name": "smoke-test-key"})
    if st == 200 and isinstance(data, dict) and data.get("keyId"):
        created_key_id = data["keyId"]
        record("API Keys Create", "POST", "/api-keys", st, True, f"keyId={created_key_id}")
    else:
        record("API Keys Create", "POST", "/api-keys", st, False, raw[:100])

    st, data, raw = http_call(base_url, "GET", "/api-keys", token=token)
    keys = data.get("apiKeys", []) if isinstance(data, dict) else []
    found_key = any(k.get("keyId") == created_key_id for k in keys) if created_key_id else isinstance(keys, list)
    ok = st == 200 and found_key
    record("API Keys List", "GET", "/api-keys", st, ok, f"count={len(keys)}" if ok else raw[:100])

    if created_key_id:
        st, data, raw = http_call(base_url, "DELETE", f"/api-keys?keyId={urllib.parse.quote(created_key_id)}", token=token)
        ok = st == 200
        record("API Keys Delete", "DELETE", f"/api-keys?keyId={created_key_id}", st, ok, data.get("message", raw[:80]) if isinstance(data, dict) else raw[:80])
    else:
        record("API Keys Delete", "DELETE", "/api-keys", 0, False, "Skipped because POST /api-keys failed")

    # 5. Dashboard & Discovery routes
    st, data, raw = http_call(base_url, "GET", f"/status?email={encoded_email}", token=token)
    ok = st in (200, 400, 404) and st != 500
    record("Status (EC2/CW)", "GET", "/status", st, ok, f"instanceStatus={data.get('status', data.get('message', 'graceful'))}" if isinstance(data, dict) else raw[:80])

    st, data, raw = http_call(base_url, "GET", f"/billing?email={encoded_email}", token=token)
    ok = st in (200, 400, 404) and st != 500
    record("Billing (CE)", "GET", "/billing", st, ok, f"keys={list(data.keys())[:5]}" if isinstance(data, dict) else raw[:80])

    st, data, raw = http_call(base_url, "GET", f"/dashboard-summary?email={encoded_email}", token=token)
    ok = st == 200 and isinstance(data, dict)
    record("Dashboard Summary", "GET", "/dashboard-summary", st, ok, f"aiScore={data.get('aiScore', 'n/a')}" if isinstance(data, dict) else raw[:80])

    st, data, raw = http_call(base_url, "GET", "/discovery", token=token)
    ok = st == 200 and isinstance(data, dict) and "value" in data
    record("Discovery", "GET", "/discovery", st, ok, f"items={len(data.get('value', []))}" if ok else raw[:100])

    st, data, raw = http_call(base_url, "GET", "/advise?pillar=all", token=token)
    ok = st == 200 and isinstance(data, dict) and "value" in data
    record("5-Pillar Advisor", "GET", "/advise?pillar=all", st, ok, f"findings={len(data.get('value', []))}" if ok else raw[:100])

    # 6. Alerts CRUD: POST /alerts -> GET /alerts -> PUT /alerts -> DELETE /alerts
    alert_payload = {
        "email": ADMIN_EMAIL,
        "alertId": created_alert_id,
        "severity": "MEDIUM",
        "source": "SMOKE_TEST",
        "rootCause": f"Smoke test verification alert {created_alert_id}",
        "evidence": ["Smoke test probe"],
        "affectedResources": ["i-localdemo00000001"],
        "message": "Automated Stage 1 smoke check",
    }
    st, data, raw = http_call(base_url, "POST", f"/alerts?email={encoded_email}", token=token, payload=alert_payload)
    ok = st in (200, 201) and isinstance(data, dict)
    record("Alerts Create", "POST", "/alerts", st, ok, f"alertId={data.get('alertId', created_alert_id)}" if isinstance(data, dict) else raw[:80])

    st, data, raw = http_call(base_url, "GET", f"/alerts?email={encoded_email}", token=token)
    ok = st == 200 and isinstance(data, list)
    if ok:
        for item in data:
            if item.get("alertId") == created_alert_id or created_alert_id in str(item.get("rootCause", "")):
                created_alert_email = item.get("email")
                created_alert_ts = item.get("timestamp")
                break
    ok_found = ok and bool(created_alert_email and created_alert_ts)
    record("Alerts List", "GET", "/alerts", st, ok_found, f"count={len(data) if isinstance(data, list) else 0}, found={ok_found}")

    if created_alert_email and created_alert_ts:
        st, data, raw = http_call(
            base_url,
            "PUT",
            "/alerts",
            token=token,
            payload={"email": created_alert_email, "timestamp": created_alert_ts, "status": "ACKNOWLEDGED"},
        )
        ok = st == 200
        record("Alerts Update", "PUT", "/alerts", st, ok, data.get("message", raw[:80]) if isinstance(data, dict) else raw[:80])

        q_email = urllib.parse.quote(created_alert_email)
        q_ts = urllib.parse.quote(created_alert_ts)
        st, data, raw = http_call(base_url, "DELETE", f"/alerts?email={q_email}&timestamp={q_ts}", token=token)
        ok = st == 200
        record("Alerts Delete", "DELETE", "/alerts", st, ok, data.get("message", raw[:80]) if isinstance(data, dict) else raw[:80])
    else:
        record("Alerts Update", "PUT", "/alerts", 0, False, "Skipped: created alert not returned by GET /alerts")
        record("Alerts Delete", "DELETE", "/alerts", 0, False, "Skipped: created alert not returned by GET /alerts")

    # 7. Security, Compliance, Attack Paths, Timeline, Device Trust
    st, data, raw = http_call(base_url, "GET", f"/security?email={encoded_email}", token=token)
    ok = st == 200 and st != 500
    record("Security Posture", "GET", "/security", st, ok, f"keys={list(data.keys())[:4]}" if isinstance(data, dict) else raw[:80])

    st, data, raw = http_call(base_url, "GET", "/compliance", token=token)
    ok = st == 200 and isinstance(data, dict)
    record("Compliance", "GET", "/compliance", st, ok, f"keys={list(data.keys())[:4]}" if isinstance(data, dict) else raw[:80])

    st, data, raw = http_call(base_url, "GET", "/security/attack-paths", token=token)
    ok = st == 200 and isinstance(data, dict)
    record("Attack Paths", "GET", "/security/attack-paths", st, ok, f"paths={len(data.get('paths', data.get('nodes', [])))}" if isinstance(data, dict) else raw[:80])

    st, data, raw = http_call(base_url, "GET", "/security/timeline", token=token)
    ok = st == 200 and isinstance(data, (dict, list))
    record("Security Timeline", "GET", "/security/timeline", st, ok, "timeline fetched" if ok else raw[:100])

    st, data, raw = http_call(base_url, "GET", f"/device-trust?email={encoded_email}", token=token)
    ok = st == 200 and isinstance(data, (dict, list))
    record("Device Trust", "GET", "/device-trust", st, ok, "device sessions evaluated" if ok else raw[:100])

    # 8. Audit, Settings, Admin, Connections, Notifications
    st, data, raw = http_call(base_url, "GET", f"/audit?email={encoded_email}", token=token)
    ok = st == 200 and isinstance(data, (dict, list))
    record("Audit Trail", "GET", "/audit", st, ok, f"type={type(data).__name__}" if ok else raw[:100])

    st, data, raw = http_call(base_url, "GET", f"/settings?email={encoded_email}", token=token)
    ok = st == 200 and isinstance(data, dict) and data.get("email") == ADMIN_EMAIL
    prev_threshold = data.get("threshold", 80) if isinstance(data, dict) else 80
    record("Settings Get", "GET", "/settings", st, ok, f"threshold={prev_threshold}" if ok else raw[:100])

    st, data, raw = http_call(
        base_url,
        "POST",
        "/settings",
        token=token,
        payload={"email": ADMIN_EMAIL, "threshold": prev_threshold, "autoStop": True, "safeMode": True},
    )
    ok = st == 200 and isinstance(data, dict)
    record("Settings Save", "POST", "/settings", st, ok, data.get("message", raw[:80]) if isinstance(data, dict) else raw[:80])

    st, data, raw = http_call(base_url, "GET", "/admin", token=token)
    ok = st == 200 and isinstance(data, dict)
    record("Admin Overview", "GET", "/admin", st, ok, f"keys={list(data.keys())[:4]}" if isinstance(data, dict) else raw[:100])

    st, data, raw = http_call(base_url, "GET", "/admin/sessions", token=token)
    ok = st == 200 and isinstance(data, dict)
    record("Admin Sessions", "GET", "/admin/sessions", st, ok, f"total_active={data.get('total_active', data.get('totalActive', 'ok'))}" if ok else raw[:100])

    st, data, raw = http_call(base_url, "GET", "/connections", token=token)
    ok = st == 200 and isinstance(data, (dict, list))
    record("AWS Connections", "GET", "/connections", st, ok, f"items={len(data.get('connections', data)) if isinstance(data, (dict, list)) else 0}" if ok else raw[:100])

    st, data, raw = http_call(base_url, "GET", "/notifications", token=token)
    ok = st == 200 and isinstance(data, (dict, list))
    record("Notifications", "GET", "/notifications", st, ok, "channels loaded" if ok else raw[:100])

    # 9. Task 2A.1 & 4.3: Universal Change Approvals Workflow (Module M.8 + AI/Jira Enrichment)
    st, data, raw = http_call(
        base_url,
        "POST",
        "/approvals",
        token=token,
        payload={
            "action": "AUTOMATION_EXECUTE",
            "actionPayload": {"instanceId": "i-localdemo00000001", "reason": "Stage 2A.1 smoke test"},
            "jiraIssueKey": "CG-SMOKE-1",
            "jiraIssueUrl": "https://jira-dry-run.local/browse/CG-SMOKE-1",
            "rootCause": "Synthetic CPU anomaly test",
            "terraformPatch": 'resource "aws_instance" "demo" { monitoring = true }',
            "awsCliFix": "aws ec2 describe-instances --instance-ids i-localdemo00000001",
            "severity": "HIGH",
            "aiConfidence": 0.94,
        },
    )
    created_approval_id = data.get("approvalId") if isinstance(data, dict) else None
    ok = st == 201 and bool(created_approval_id)
    record("Approvals Create", "POST", "/approvals", st, ok, f"approvalId={created_approval_id}" if ok else raw[:100])

    st, data, raw = http_call(base_url, "GET", "/approvals?status=PENDING", token=token)
    found_approval = (
        st == 200
        and isinstance(data, list)
        and any(a.get("approvalId") == created_approval_id or a.get("requestId") == created_approval_id for a in data)
    )
    record("Approvals List", "GET", "/approvals?status=PENDING", st, found_approval, f"pending={len(data) if isinstance(data, list) else 0}, found={found_approval}")

    if created_approval_id:
        st, data, raw = http_call(
            base_url,
            "POST",
            f"/approvals/{created_approval_id}/approve",
            token=token,
            payload={"comment": "Approved by smoke_test.py"},
        )
        ok = st == 200 and isinstance(data, dict) and data.get("status") in ("APPROVED", "EXECUTED")
        record("Approvals Approve", "POST", f"/approvals/{created_approval_id}/approve", st, ok, f"status={data.get('status')}" if ok else raw[:100])

        st, audit_data, raw = http_call(base_url, "GET", f"/audit?email={encoded_email}", token=token)
        events = audit_data.get("events", []) if isinstance(audit_data, dict) else []
        has_audit = st == 200 and any(e.get("resourceId") == created_approval_id for e in events)
        record("Approvals Audit Trail", "GET", "/audit", st, has_audit, "approval audit logged" if has_audit else "missing approval audit event")
    else:
        record("Approvals Approve", "POST", "/approvals/{id}/approve", 0, False, "Skipped: POST /approvals failed")
        record("Approvals Audit Trail", "GET", "/audit", 0, False, "Skipped: POST /approvals failed")

    # 10. Task 2A.2: Governance Policies, History & Rollback (Module M.1-M.6)
    st, gov_get, raw = http_call(base_url, "GET", "/governance", token=token)
    policies = gov_get.get("policies", []) if isinstance(gov_get, dict) else []
    ec2_before = next((p for p in policies if p.get("service") == "ec2"), {})
    orig_sec = int(ec2_before.get("securityRiskThreshold", 80))
    ok = st == 200 and len(policies) >= 3
    record("Governance Get", "GET", "/governance", st, ok, f"policies={len(policies)}" if ok else raw[:100])

    new_sec = 62 if orig_sec != 62 else 68
    st, gov_post, raw = http_call(
        base_url,
        "POST",
        "/governance",
        token=token,
        payload={
            "service": "ec2",
            "securityRiskThreshold": new_sec,
            "costRiskThreshold": 70,
            "performanceRiskThreshold": 75,
            "availabilityRiskThreshold": 85,
            "automationRules": [
                {
                    "conditions": [{"metric": "CPU_PERCENT", "operator": "LESS_THAN", "value": 5}],
                    "conditionLogic": "ALL",
                    "action": "SUGGEST_STOP",
                    "automationLevel": 2,
                }
            ],
            "workingHoursPolicy": {"timezone": "UTC", "peakStart": "09:00", "peakEnd": "17:00", "weekdaysOnly": True},
            "reason": "Stage 2A.2 smoke update",
        },
    )
    saved_ts = (gov_post.get("history") or {}).get("timestamp") if isinstance(gov_post, dict) else None
    ok = st == 200 and bool(saved_ts)
    record("Governance Save", "POST", "/governance", st, ok, f"security={new_sec}, ts={saved_ts}" if ok else raw[:100])

    st, hist_data, raw = http_call(base_url, "GET", "/governance/history?service=ec2", token=token)
    hist_list = hist_data.get("history", []) if isinstance(hist_data, dict) else []
    ok = st == 200 and any(h.get("timestamp") == saved_ts for h in hist_list)
    record("Governance History", "GET", "/governance/history", st, ok, f"entries={len(hist_list)}" if ok else raw[:100])

    if saved_ts:
        st, rb_data, raw = http_call(
            base_url,
            "POST",
            f"/settings/rollback?service=ec2&to={urllib.parse.quote(saved_ts)}",
            token=token,
        )
        restored_sec = ((rb_data.get("policy") or {}).get("securityRiskThreshold")) if isinstance(rb_data, dict) else None
        ok = st == 200 and int(restored_sec or -1) == orig_sec
        record("Settings Rollback", "POST", "/settings/rollback", st, ok, f"restored={restored_sec} (expected {orig_sec})" if ok else raw[:100])
    else:
        record("Settings Rollback", "POST", "/settings/rollback", 0, False, "Skipped: POST /governance did not return timestamp")

    # 11. Task 2A.3: Security Posture Alias, Scan Cooldown (M.7), Emergency (M.9) & Audit Export (A.10)
    st, data, raw = http_call(base_url, "GET", f"/security/posture?email={encoded_email}", token=token)
    ok = st == 200 and isinstance(data, dict) and "score" in data
    record("Security Posture Alias", "GET", "/security/posture", st, ok, f"score={data.get('score')}" if ok else raw[:100])

    st, scan_data, raw = http_call(base_url, "POST", "/security/scan", token=token)
    if st == 200 and isinstance(scan_data, dict) and scan_data.get("jobId"):
        job_id = scan_data["jobId"]
        record("Security Scan Trigger", "POST", "/security/scan", st, True, f"jobId={job_id}")

        st_p1, p1, _ = http_call(base_url, "GET", f"/security/scan/{job_id}", token=token)
        st_p2, p2, raw_p2 = http_call(base_url, "GET", f"/security/scan/{job_id}", token=token)
        ok_poll = st_p1 == 200 and st_p2 == 200 and isinstance(p2, dict) and p2.get("status") == "COMPLETE"
        record("Security Scan Poll", "GET", f"/security/scan/{job_id}", st_p2, ok_poll, f"status={p2.get('status') if isinstance(p2, dict) else raw_p2[:60]}")

        st_cd, cd_data, raw_cd = http_call(base_url, "POST", "/security/scan", token=token)
        ok_cd = st_cd == 429 and isinstance(cd_data, dict) and int(cd_data.get("retryAfter", 0)) > 0
        record("Scan 1h Cooldown", "POST", "/security/scan", st_cd, ok_cd, f"retryAfter={cd_data.get('retryAfter')}" if ok_cd else raw_cd[:80])
    elif st == 429 and isinstance(scan_data, dict) and int(scan_data.get("retryAfter", 0)) > 0:
        record("Security Scan Trigger", "POST", "/security/scan", st, True, "cooldown active from prior run")
        record("Security Scan Poll", "GET", "/security/scan/{jobId}", 200, True, "skipped during active 1h cooldown")
        record("Scan 1h Cooldown", "POST", "/security/scan", st, True, f"retryAfter={scan_data.get('retryAfter')}")
    else:
        record("Security Scan Trigger", "POST", "/security/scan", st, False, raw[:100])
        record("Security Scan Poll", "GET", "/security/scan/{jobId}", 0, False, "Skipped: scan trigger failed")
        record("Scan 1h Cooldown", "POST", "/security/scan", 0, False, "Skipped: scan trigger failed")

    st, emg_data, raw = http_call(
        base_url,
        "POST",
        "/emergency/action",
        token=token,
        payload={"action": "QUARANTINE_RESOURCE", "resourceId": "i-localdemo00000001"},
    )
    ok = st == 201 and isinstance(emg_data, dict) and bool(emg_data.get("approvalId"))
    record("Emergency Action", "POST", "/emergency/action", st, ok, f"approvalId={emg_data.get('approvalId')}" if ok else raw[:100])

    st, exp_csv, raw_csv = http_call(base_url, "GET", "/audit/export?format=csv", token=token)
    ok = st == 200 and "timestamp,eventId,user,eventType" in raw_csv
    record("Audit Export CSV", "GET", "/audit/export?format=csv", st, ok, f"bytes={len(raw_csv)}" if ok else raw_csv[:100])

    st, exp_json, raw_json = http_call(base_url, "GET", "/audit?export=true&format=json", token=token)
    ok = st == 200 and isinstance(exp_json, dict) and isinstance(exp_json.get("events"), list)
    record("Audit Export JSON", "GET", "/audit?export=true&format=json", st, ok, f"events={len(exp_json.get('events', []))}" if ok else raw_json[:100])

    # 12. Task 2A.4: Optimization Engine & Production Safety Floor (Module N.1-N.4)
    st, rec_data, raw_rec = http_call(base_url, "GET", "/optimize/recommendations", token=token)
    ok = st == 200 and isinstance(rec_data, dict) and len(rec_data.get("recommendations", [])) >= 4
    record("Optimize Recommendations", "GET", "/optimize/recommendations", st, ok, f"count={len(rec_data.get('recommendations', []))}" if ok else raw_rec[:100])

    st, l2_data, raw_l2 = http_call(
        base_url,
        "POST",
        "/optimize/evaluate",
        token=token,
        payload={
            "automationLevel": "LEVEL_2_APPROVAL",
            "action": "EBS_SNAPSHOT_FLAG",
            "reason": "Stage 2A.4 smoke Level 2 queue test",
            "resource": {"resourceId": "vol-smoke-2a4", "resourceType": "EBS_VOLUME", "tags": {"env": "staging"}},
        },
    )
    ok = st == 200 and isinstance(l2_data, dict) and l2_data.get("status") == "PENDING_APPROVAL" and bool(l2_data.get("approvalId"))
    record("Optimize Level 2 Queue", "POST", "/optimize/evaluate", st, ok, f"approvalId={l2_data.get('approvalId')}" if ok else raw_l2[:100])

    st, l3_blk, raw_blk = http_call(
        base_url,
        "POST",
        "/optimize/evaluate",
        token=token,
        payload={
            "automationLevel": "LEVEL_3_AUTO",
            "action": "RDS_STOP_START",
            "resource": {"resourceId": "db-prod-01", "resourceType": "RDS_INSTANCE", "tags": {"env": "production"}},
        },
    )
    ok = st == 200 and isinstance(l3_blk, dict) and l3_blk.get("blocked") is True and l3_blk.get("status") == "BLOCKED_BY_SAFETY_FLOOR"
    record("Safety Floor Block", "POST", "/optimize/evaluate", st, ok, f"reason={str(l3_blk.get('reason', ''))[:45]}" if ok else raw_blk[:100])

    # 13. Task 2B.1: SUPEROWNER Command Center (B.8) & Tenant Kill Switch (O.1-O.2, O.14)
    st, ph_data, raw_ph = http_call(base_url, "GET", "/admin/platform-health", token=token)
    ok = st == 200 and isinstance(ph_data, dict) and ph_data.get("tenantIsolationStatus") == "PASSED"
    record("Admin Platform Health", "GET", "/admin/platform-health", st, ok, f"tenants={ph_data.get('totalTenants')}" if ok else raw_ph[:100])

    st, tn_data, raw_tn = http_call(base_url, "GET", "/admin/tenants", token=token)
    ok = st == 200 and isinstance(tn_data, dict) and len(tn_data.get("tenants", [])) >= 1
    record("Admin Tenants Tree", "GET", "/admin/tenants", st, ok, f"total={tn_data.get('totalTenants')}" if ok else raw_tn[:100])

    # Test plan, quota override, and Kill Switch (suspend -> 403 -> activate) on seeded secondary tenant sandbox-org-002
    disp_email = "sandbox-user@cloudguardian.local"
    disp_tid = "sandbox-org-002"
    st_dl, dl_data, raw_dl = http_call(base_url, "POST", "/login", payload={"email": disp_email, "password": ADMIN_PASSWORD})
    disp_tok = dl_data.get("token") if st_dl == 200 and isinstance(dl_data, dict) else None
    if disp_tok:
        st_pl, pl_data, raw_pl = http_call(
            base_url, "POST", "/admin/tenant-plan", token=token, payload={"tenantId": disp_tid, "plan": "Pro"}
        )
        ok_pl = st_pl == 200 and isinstance(pl_data, dict) and pl_data.get("plan") == "Pro"
        record("Admin Tenant Plan", "POST", "/admin/tenant-plan", st_pl, ok_pl, f"plan={pl_data.get('plan')}" if ok_pl else raw_pl[:80])

        st_qt, qt_data, raw_qt = http_call(
            base_url, "POST", "/admin/tenant-quota", token=token, payload={"tenantId": disp_tid, "quotas": {"maxAlerts": 777}}
        )
        ok_qt = st_qt == 200 and isinstance(qt_data, dict) and (qt_data.get("quotas") or {}).get("maxAlerts") == 777
        record("Admin Tenant Quota", "POST", "/admin/tenant-quota", st_qt, ok_qt, "maxAlerts=777" if ok_qt else raw_qt[:80])

        st_sp, sp_data, raw_sp = http_call(
            base_url, "POST", "/admin/tenant-status", token=token, payload={"tenantId": disp_tid, "action": "suspend"}
        )
        st_403, blk_403, raw_403 = http_call(base_url, "GET", f"/alerts?email={urllib.parse.quote(disp_email)}", token=disp_tok)
        st_ac, ac_data, _ = http_call(
            base_url, "POST", "/admin/tenant-status", token=token, payload={"tenantId": disp_tid, "action": "activate"}
        )
        ok_ks = st_sp == 200 and st_403 == 403 and st_ac == 200
        record("Admin Kill Switch", "POST", "/admin/tenant-status", st_403, ok_ks, f"suspend->403->activate ok={ok_ks}" if ok_ks else f"sp={st_sp} blk={st_403} ({raw_403[:60]}) ac={st_ac}")
    else:
        record("Admin Tenant Plan", "POST", "/admin/tenant-plan", st_dl, False, f"Sandbox login failed: {raw_dl[:80]}")
        record("Admin Tenant Quota", "POST", "/admin/tenant-quota", 0, False, "Skipped: sandbox login failed")
        record("Admin Kill Switch", "POST", "/admin/tenant-status", 0, False, "Skipped: sandbox login failed")

    # 14. Task 2B.2: Admin Intelligence & SRE APIs (O.3-O.11)
    for ep_name, ep_path, key_chk in [
        ("Admin AI Health", "/admin/ai-health", "models"),
        ("Admin Incidents", "/admin/incidents", "totalCritical"),
        ("Admin Alert Trends", "/admin/alert-trends", "topAlertTypes"),
        ("Admin Deployments", "/admin/deployments", "lambdaServices"),
        ("Admin Reliability", "/admin/reliability", "slaStatus"),
        ("Admin User Analytics", "/admin/user-analytics", "featureAdoption"),
        ("Admin Audit (O.10)", "/admin/admin-audit", "retentionDays"),
        ("Admin SOC Overview", "/admin/security-overview", "findingsBySeverity"),
    ]:
        st_ep, ep_data, raw_ep = http_call(base_url, "GET", ep_path, token=token)
        ok_ep = st_ep == 200 and isinstance(ep_data, dict) and key_chk in ep_data
        record(ep_name, "GET", ep_path, st_ep, ok_ep, f"{key_chk} ok" if ok_ep else raw_ep[:80])

    st_rep, rep_data, raw_rep = http_call(
        base_url, "POST", "/admin/reports/generate", token=token, payload={"reportType": "DAILY_HEALTH"}
    )
    ok_rep = st_rep == 200 and isinstance(rep_data, dict) and bool(rep_data.get("reportId"))
    record("Admin Report Gen", "POST", "/admin/reports/generate", st_rep, ok_rep, f"reportId={rep_data.get('reportId')}" if ok_rep else raw_rep[:80])

    # 15. Task 2B.3: Global Broadcast (O.13) & Consent Impersonation (O.12)
    st_bc_post, bc_post_data, raw_bc_post = http_call(
        base_url,
        "POST",
        "/admin/broadcast",
        token=token,
        payload={"active": True, "message": "Smoke Test Maintenance Notice", "severity": "INFO"},
    )
    ok_bc_post = st_bc_post == 200 and isinstance(bc_post_data, dict) and (bc_post_data.get("broadcast") or {}).get("active") is True
    record("Broadcast Publish", "POST", "/admin/broadcast", st_bc_post, ok_bc_post, "active=True" if ok_bc_post else raw_bc_post[:80])

    # Non-admin sandbox user should read GET /admin/broadcast (200)
    reader_tok = disp_tok or token
    st_bc_get, bc_get_data, raw_bc_get = http_call(base_url, "GET", "/admin/broadcast", token=reader_tok)
    ok_bc_get = st_bc_get == 200 and isinstance(bc_get_data, dict) and bc_get_data.get("active") is True
    record("Broadcast Read", "GET", "/admin/broadcast", st_bc_get, ok_bc_get, f"sev={bc_get_data.get('severity')}" if ok_bc_get else raw_bc_get[:80])

    # Clear broadcast so UI starts clean after smoke test
    http_call(base_url, "POST", "/admin/broadcast", token=token, payload={"active": False, "message": ""})

    if disp_tok and disp_tid:
        # Impersonation blocked (403) before tenant grants support access
        st_imp_blk, _, raw_imp_blk = http_call(
            base_url, "POST", "/admin/impersonate", token=token, payload={"tenantId": disp_tid}
        )
        ok_imp_blk = st_imp_blk == 403
        record("Impersonate Blocked", "POST", "/admin/impersonate", st_imp_blk, ok_imp_blk, "403 without consent" if ok_imp_blk else raw_imp_blk[:80])

        # Tenant grants 24h consent
        st_cons, cons_data, raw_cons = http_call(
            base_url, "POST", "/settings/support-access", token=disp_tok, payload={"granted": True}
        )
        ok_cons = st_cons == 200 and isinstance(cons_data, dict) and cons_data.get("supportAccessGranted") is True
        record("Support Consent", "POST", "/settings/support-access", st_cons, ok_cons, "24h granted" if ok_cons else raw_cons[:80])

        # Impersonation succeeds with masked JWT
        st_imp_ok, imp_ok_data, raw_imp_ok = http_call(
            base_url, "POST", "/admin/impersonate", token=token, payload={"tenantId": disp_tid}
        )
        ok_imp = st_imp_ok == 200 and isinstance(imp_ok_data, dict) and imp_ok_data.get("masked") is True and bool(imp_ok_data.get("token"))
        record("Impersonate Allowed", "POST", "/admin/impersonate", st_imp_ok, ok_imp, f"role={imp_ok_data.get('role')}, masked=True" if ok_imp else raw_imp_ok[:80])

        # Revoke consent afterwards so sandbox org starts clean
        http_call(base_url, "POST", "/settings/support-access", token=disp_tok, payload={"granted": False})
    else:
        record("Impersonate Blocked", "POST", "/admin/impersonate", 0, False, "Skipped: sandbox user unavailable")
        record("Support Consent", "POST", "/settings/support-access", 0, False, "Skipped: sandbox user unavailable")
        record("Impersonate Allowed", "POST", "/admin/impersonate", 0, False, "Skipped: sandbox user unavailable")

    # 16. Task 3.5.1: Restored Skill/Career/Roadmap & Profile Ingestion P.1-P.4
    st_sk, sk_data, raw_sk = http_call(base_url, "GET", "/skills", token=token)
    ok_sk = st_sk == 200 and isinstance(sk_data, dict) and isinstance(sk_data.get("skills"), list)
    record("Skills Analysis", "GET", "/skills", st_sk, ok_sk, f"skills={len(sk_data.get('skills', []))}" if ok_sk else raw_sk[:80])

    st_res_p, res_p_data, raw_res_p = http_call(
        base_url,
        "POST",
        "/profile/resume",
        token=token,
        payload={
            "fileName": "smoke_cv.txt",
            "resumeText": "Senior Cloud Engineer with 5 years in AWS, Terraform, Kubernetes, scikit-learn, and Python.",
        },
    )
    ok_res_p = st_res_p == 200 and isinstance(res_p_data, dict) and "Kubernetes" in (res_p_data.get("resumeData") or {}).get("skills", [])
    record("Profile Resume POST", "POST", "/profile/resume", st_res_p, ok_res_p, "Kubernetes extracted" if ok_res_p else raw_res_p[:80])

    st_gh_p, gh_p_data, raw_gh_p = http_call(
        base_url,
        "POST",
        "/profile/github",
        token=token,
        payload={
            "githubUsername": "cloud-smoke-dev",
            "repos": [
                {"name": "infra-tf", "description": "AWS Terraform modules", "language": "HCL", "topics": ["aws", "terraform"]}
            ],
        },
    )
    ok_gh_p = st_gh_p == 200 and isinstance(gh_p_data, dict) and (gh_p_data.get("githubData") or {}).get("hasIaC") is True
    record("Profile GitHub POST", "POST", "/profile/github", st_gh_p, ok_gh_p, "hasIaC=True" if ok_gh_p else raw_gh_p[:80])

    st_li_p, li_p_data, raw_li_p = http_call(
        base_url,
        "POST",
        "/profile/linkedin",
        token=token,
        payload={"headline": "Senior Cloud Architect", "linkedinText": "AWS security automation 6 years"},
    )
    ok_li_p = st_li_p == 200 and isinstance(li_p_data, dict) and bool((li_p_data.get("linkedinData") or {}).get("seniority"))
    record("Profile LinkedIn POST", "POST", "/profile/linkedin", st_li_p, ok_li_p, f"seniority={(li_p_data.get('linkedinData') or {}).get('seniority')}" if ok_li_p else raw_li_p[:80])

    st_kg, kg_data, raw_kg = http_call(base_url, "GET", "/profile/knowledge-graph", token=token)
    kg_nodes = (kg_data.get("nodes") or []) if isinstance(kg_data, dict) else []
    ml_node = next((n for n in kg_nodes if n.get("skill") == "Machine Learning & AI"), None)
    ok_kg = st_kg == 200 and bool(ml_node) and ml_node.get("status") == "CLAIMED_UNVERIFIED"
    record("Knowledge Graph (P.4)", "GET", "/profile/knowledge-graph", st_kg, ok_kg, f"nodes={len(kg_nodes)}, ml=CLAIMED_UNVERIFIED" if ok_kg else raw_kg[:80])

    st_cr, cr_data, raw_cr = http_call(base_url, "GET", "/career", token=token)
    ok_cr = st_cr == 200 and isinstance(cr_data, dict) and isinstance(cr_data.get("career_paths"), list)
    record("Career Intel", "GET", "/career", st_cr, ok_cr, f"paths={len(cr_data.get('career_paths', []))}" if ok_cr else raw_cr[:80])

    st_rm, rm_data, raw_rm = http_call(base_url, "GET", "/roadmap", token=token)
    ok_rm = st_rm == 200 and isinstance(rm_data, dict) and isinstance(rm_data.get("recommendations"), list)
    record("Course Roadmap", "GET", "/roadmap", st_rm, ok_rm, f"recs={len(rm_data.get('recommendations', []))}" if ok_rm else raw_rm[:80])

    # 17. Task 3.5.2: Career V2, Market Intel, Mentor, Interview Prep, Growth Loop, Roadmap V2, Learning Progress & Certs (P.5-P.13)
    st_mkt, mkt_data, raw_mkt = http_call(base_url, "GET", "/market/intelligence?targetRole=senior-devops&location=US", token=token)
    ok_mkt = st_mkt == 200 and isinstance(mkt_data, dict) and bool((mkt_data.get("market") or {}).get("salaryRange"))
    record("Market Intel (P.6)", "GET", "/market/intelligence", st_mkt, ok_mkt, f"salary={(mkt_data.get('market') or {}).get('salaryRange')}" if ok_mkt else raw_mkt[:80])

    st_mnt, mnt_data, raw_mnt = http_call(
        base_url,
        "POST",
        "/profile/mentor-session",
        token=token,
        payload={"persona": "Security Engineer", "targetRole": "senior-devops", "question": "How to verify Terraform IAM modules?"},
    )
    ok_mnt = st_mnt == 200 and isinstance(mnt_data, dict) and (mnt_data.get("session") or {}).get("persona") == "Security Engineer"
    record("Mentor Session (P.7)", "POST", "/profile/mentor-session", st_mnt, ok_mnt, f"id={(mnt_data.get('session') or {}).get('sessionId')}" if ok_mnt else raw_mnt[:80])

    st_int, int_data, raw_int = http_call(
        base_url,
        "POST",
        "/profile/interview-prep",
        token=token,
        payload={"targetRole": "senior-devops", "focusSkill": "Kubernetes"},
    )
    ok_int = st_int == 200 and isinstance(int_data, dict) and len((int_data.get("session") or {}).get("questions", [])) == 3
    record("Interview Prep (P.8)", "POST", "/profile/interview-prep", st_int, ok_int, "3 Q&As generated" if ok_int else raw_int[:80])

    st_ils, ils_data, raw_ils = http_call(base_url, "GET", "/profile/interview-sessions", token=token)
    ok_ils = st_ils == 200 and isinstance(ils_data, dict) and len(ils_data.get("sessions", [])) >= 1
    record("Interview History", "GET", "/profile/interview-sessions", st_ils, ok_ils, f"sessions={len(ils_data.get('sessions', []))}" if ok_ils else raw_ils[:80])

    st_crt, crt_data, raw_crt = http_call(
        base_url,
        "POST",
        "/profile/certifications",
        token=token,
        payload={"name": "AWS Certified Security - Specialty", "provider": "AWS", "status": "EARNED"},
    )
    ok_crt = st_crt == 200 and isinstance(crt_data, dict) and len(crt_data.get("certifications", [])) >= 1
    record("Certifications (P.13)", "POST", "/profile/certifications", st_crt, ok_crt, f"count={len(crt_data.get('certifications', []))}" if ok_crt else raw_crt[:80])

    st_c_before, c_before, _ = http_call(base_url, "GET", "/career?targetRole=senior-devops", token=token)
    before_match = int(c_before.get("matchPercent", 0)) if isinstance(c_before, dict) else 0

    st_gr, gr_data, raw_gr = http_call(base_url, "POST", "/profile/verify-growth?skill=Docker", token=token, payload={})
    ok_gr = st_gr == 200 and isinstance(gr_data, dict) and gr_data.get("verified") is True
    record("Verify Growth (P.9)", "POST", "/profile/verify-growth", st_gr, ok_gr, f"score={gr_data.get('careerScore')}" if ok_gr else raw_gr[:80])

    st_c_after, c_after, raw_c_after = http_call(base_url, "GET", "/career?targetRole=senior-devops", token=token)
    after_match = int(c_after.get("matchPercent", 0)) if isinstance(c_after, dict) else 0
    ok_c_v2 = st_c_after == 200 and isinstance(c_after, dict) and c_after.get("knowledgeGraphBacked") is True and after_match >= before_match
    record("Career V2 (P.5)", "GET", "/career", st_c_after, ok_c_v2, f"match {before_match}%->{after_match}%" if ok_c_v2 else raw_c_after[:80])

    st_prm, prm_data, raw_prm = http_call(base_url, "GET", "/profile/roadmap", token=token)
    ok_prm = st_prm == 200 and isinstance(prm_data, dict) and len(prm_data.get("daily", [])) >= 1 and len(prm_data.get("monthly", [])) >= 1
    record("Rolling Roadmap (P.10)", "GET", "/profile/roadmap", st_prm, ok_prm, f"daily={len(prm_data.get('daily', []))}" if ok_prm else raw_prm[:80])

    st_lp, lp_data, raw_lp = http_call(base_url, "GET", "/profile/learning-progress", token=token)
    ok_lp = st_lp == 200 and isinstance(lp_data, dict) and len(lp_data.get("achievements", [])) >= 1
    record("Learning Progress", "GET", "/profile/learning-progress", st_lp, ok_lp, f"score={lp_data.get('careerScore')}" if ok_lp else raw_lp[:80])

    all_passed = all(r["result"] == "PASS" for r in results)
    return results, all_passed


def print_matrix(results: List[Dict[str, Any]]) -> None:
    print("\n=== Cloud Guardian AI — Stage 1 Local Smoke Test Matrix ===")
    header = f"{'Endpoint':<22} | {'Method':<6} | {'Path':<26} | {'HTTP':<4} | {'Status':<6} | {'Detail'}"
    print(header)
    print("-" * len(header))
    for r in results:
        print(f"{r['endpoint']:<22} | {r['method']:<6} | {r['path']:<26} | {r['status']:<4} | {r['result']:<6} | {r['detail']}")
    passed = sum(1 for r in results if r["result"] == "PASS")
    print(f"\nSummary: {passed}/{len(results)} checks PASSED.\n")


def main() -> int:
    parser = argparse.ArgumentParser(description="Run Stage 1 local smoke tests against FastAPI gateway.")
    parser.add_argument("--base-url", default=DEFAULT_BASE_URL, help="Target API Gateway URL (default: http://localhost:8000)")
    args = parser.parse_args()

    results, all_passed = run_smoke_suite(args.base_url.rstrip("/"))
    print_matrix(results)
    return 0 if all_passed else 1


if __name__ == "__main__":
    sys.exit(main())
