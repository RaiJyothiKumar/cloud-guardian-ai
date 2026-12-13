"""
scripts/perf_check.py
Module Q.4 Performance & Bundle Gate:
1. Built JS bundle gzipped size (build/static/js/main.*.js) < 500 KB.
2. Lambda memory sizing (>= 256 MB baseline, >= 512 MB ML/parsing/security) & timeouts in infra/lambdas.tf.
3. Concurrency burst HTTP benchmark against local FastAPI gateway asserting p95 < 500ms.
"""

from __future__ import annotations

import argparse
import concurrent.futures
import gzip
import json
import os
import re
import statistics
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Dict, List, Tuple

REPO_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_BASE_URL = os.environ.get("CG_API_BASE", "http://localhost:8000").rstrip("/")
DEFAULT_EMAIL = os.environ.get("DEFAULT_ADMIN_EMAIL", "admin@cloudguardian.local")
DEFAULT_PASSWORD = os.environ.get("DEFAULT_ADMIN_PASSWORD", "Admin@12345")


def check_bundle_size(max_kb: float = 500.0) -> Tuple[bool, str]:
    js_dir = REPO_ROOT / "build" / "static" / "js"
    candidates = sorted(js_dir.glob("main.*.js")) if js_dir.exists() else []
    if not candidates:
        return False, "Missing build/static/js/main.*.js (run npm run build first)"

    target = candidates[0]
    raw_bytes = target.read_bytes()
    gz_kb = len(gzip.compress(raw_bytes)) / 1024.0
    ok = gz_kb < max_kb
    return ok, f"{target.name}: {gz_kb:.2f} KB gzip (limit < {max_kb:.0f} KB)"


def check_lambda_sizing() -> Tuple[bool, str]:
    tf_path = REPO_ROOT / "infra" / "lambdas.tf"
    if not tf_path.exists():
        return False, "Missing infra/lambdas.tf"

    text = tf_path.read_text(encoding="utf-8")
    sizes: List[Tuple[str, int, int]] = []

    for m in re.finditer(
        r"(\w+)\s*=\s*\{\s*dir\s*=\s*\"[^\"]+\"\s*,\s*handler\s*=\s*\"[^\"]+\"\s*,\s*memory\s*=\s*(\d+)\s*,\s*timeout\s*=\s*(\d+)\s*\}",
        text,
    ):
        sizes.append((m.group(1), int(m.group(2)), int(m.group(3))))

    for m in re.finditer(
        r'resource\s+"aws_lambda_function"\s+"(\w+)"\s*\{[^}]*?memory_size\s*=\s*(\d+)\s*\n\s*timeout\s*=\s*(\d+)',
        text,
        re.DOTALL,
    ):
        sizes.append((m.group(1), int(m.group(2)), int(m.group(3))))

    if not sizes:
        return False, "No Lambda memory/timeout definitions parsed from infra/lambdas.tf"

    under_sized = [name for name, mem, tout in sizes if mem < 256 or tout < 10]
    heavy = {name: mem for name, mem, _ in sizes if name in ("prediction_engine_code", "profile_intelligence_lambda", "security_service_lambda")}
    heavy_ok = all(mem >= 512 for mem in heavy.values()) and len(heavy) == 3

    ok = not under_sized and heavy_ok
    detail = f"{len(sizes)} Lambdas verified (min memory={min(m for _, m, _ in sizes)} MB, heavy={heavy})"
    if under_sized:
        detail = f"Under-sized Lambdas (<256MB): {under_sized}"
    elif not heavy_ok:
        detail = f"Heavy ML/Security/Profile Lambdas require >= 512 MB: {heavy}"
    return ok, detail


def _http_req(url: str, method: str = "GET", token: str = "", payload: dict | None = None) -> Tuple[int, float]:
    headers = {"Content-Type": "application/json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    t0 = time.perf_counter()
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            resp.read()
            ms = (time.perf_counter() - t0) * 1000.0
            return resp.status, ms
    except urllib.error.HTTPError as exc:
        ms = (time.perf_counter() - t0) * 1000.0
        return exc.code, ms


def run_latency_burst(base_url: str, max_p95_ms: float = 500.0) -> Tuple[bool, str, Dict[str, float]]:
    status, _ = _http_req(f"{base_url}/health")
    if status != 200:
        return False, f"/health returned HTTP {status}", {}

    login_req = urllib.request.Request(
        f"{base_url}/login",
        data=json.dumps({"email": DEFAULT_EMAIL, "password": DEFAULT_PASSWORD}).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(login_req, timeout=10) as resp:
        token = json.loads(resp.read().decode("utf-8"))["token"]

    paths = [
        "/health",
        "/alerts",
        "/approvals",
        "/governance",
        "/career",
        "/admin/platform-health",
    ]
    tasks = [f"{base_url}{paths[i % len(paths)]}" for i in range(24)]

    latencies: List[float] = []
    errors: List[int] = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool:
        futures = [pool.submit(_http_req, url, "GET", token) for url in tasks]
        for fut in concurrent.futures.as_completed(futures):
            code, ms = fut.result()
            latencies.append(ms)
            if code >= 500 or code in (401, 403, 404):
                errors.append(code)

    latencies.sort()
    p50 = statistics.median(latencies)
    p95_idx = min(len(latencies) - 1, max(0, int(len(latencies) * 0.95) - 1))
    p95 = latencies[p95_idx]
    max_ms = max(latencies)
    ok = (not errors) and (p95 < max_p95_ms)
    metrics = {"p50_ms": round(p50, 2), "p95_ms": round(p95, 2), "max_ms": round(max_ms, 2), "requests": len(tasks)}
    detail = f"n={len(tasks)}, errors={len(errors)}, p50={p50:.1f}ms, p95={p95:.1f}ms, max={max_ms:.1f}ms (limit < {max_p95_ms:.0f}ms)"
    return ok, detail, metrics


def main() -> int:
    parser = argparse.ArgumentParser(description="Run Module Q.4 Performance & Bundle checks.")
    parser.add_argument("--base-url", default=DEFAULT_BASE_URL)
    parser.add_argument("--skip-http", action="store_true", help="Run bundle + Terraform sizing checks only")
    args = parser.parse_args()

    checks: List[Tuple[str, bool, str]] = []
    b_ok, b_msg = check_bundle_size()
    checks.append(("Frontend Gzip Bundle (<500KB)", b_ok, b_msg))

    l_ok, l_msg = check_lambda_sizing()
    checks.append(("Terraform Lambda Sizing (Q.4)", l_ok, l_msg))

    if not args.skip_http:
        try:
            h_ok, h_msg, _ = run_latency_burst(args.base_url.rstrip("/"))
            checks.append(("API Burst Latency (p95<500ms)", h_ok, h_msg))
        except Exception as exc:
            checks.append(("API Burst Latency (p95<500ms)", False, f"Gateway unreachable: {exc}"))

    print("\n=== Cloud Guardian AI — Module Q.4 Performance Gate ===")
    for name, ok, msg in checks:
        print(f"{name:<32} | {'PASS' if ok else 'FAIL':<4} | {msg}")
    print("=" * 88)
    return 0 if all(c[1] for c in checks) else 1


if __name__ == "__main__":
    sys.exit(main())
