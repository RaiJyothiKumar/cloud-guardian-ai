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
