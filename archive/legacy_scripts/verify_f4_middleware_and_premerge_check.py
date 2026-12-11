#!/usr/bin/env python3
"""
scripts/verify_f4_middleware_and_premerge_check.py
Module F.4 -- Verification Middleware & No-Silent-Fallback Pre-Merge Check
Target AWS Account ID: 442255790179
"""

import sys
import os
import json
import datetime

# Add root directory to path to import verification_middleware
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
from verification_middleware import verify_provenance_envelope, perform_premerge_fallback_audit

# Safe encoding for Windows console
try:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

def verify_f4_middleware():
    print("======================================================================")
    print("  MODULE F.4 -- VERIFICATION MIDDLEWARE & PRE-MERGE CHECK")
    print("  AWS ACCOUNT ID: 442255790179")
    print("======================================================================")

    # Step 1: Verify @verify_provenance_envelope on Successful Collector
    print("\n[Step 1] Verifying middleware on a successful collector function...")
    @verify_provenance_envelope(source="AWS_CLOUDWATCH")
    def mock_successful_collector():
        return {"cpu_percent": 24.5, "status": "OK", "dataPoints": 12}
    
    success_result = mock_successful_collector()
    print("  Successful Collector Output:", json.dumps(success_result, indent=2))
    assert success_result["verified"] is True, "Must be verified=True for successful collector!"
    assert success_result["source"] == "AWS_CLOUDWATCH", "Must preserve source provenance!"
    assert success_result["dataPoints"] == 12, "Must preserve dataPoints count!"
    assert success_result["error"] is None, "Must have null error field!"
    print("  Middleware Success Check   : [PASS]")

    # Step 2: Verify @verify_provenance_envelope on Failing Collector (No Silent Fallback)
    print("\n[Step 2] Verifying no-silent-fallback on a collector that raises an AWS SDK error...")
    @verify_provenance_envelope(source="AWS_CONFIG")
    def mock_failing_collector():
        raise RuntimeError("AccessDeniedException: User is not authorized to perform config:DescribeConfigurationRecorders")

    error_result = mock_failing_collector()
    print("  Failing Collector Output   :", json.dumps(error_result, indent=2))
    assert error_result["verified"] is False, "Must be verified=False when exception raised!"
    assert error_result["value"] is None, "Must return value=None without any demo/fallback data!"
    assert "AccessDeniedException" in error_result["error"], "Must preserve error description in envelope!"
    print("  No-Silent-Fallback Enforcement: [PASS]")

    # Step 3: Verify Minimum Datapoints Gate for AI Prediction Engine
    print("\n[Step 3] Verifying AI minimum datapoints gate via middleware (min_datapoints=100)...")
    @verify_provenance_envelope(source="AI_PREDICTION_ENGINE", min_datapoints=100)
    def mock_ai_prediction(dp_count):
        return {"prediction": "LOW_RISK", "dataPoints": dp_count}

    low_dp_result = mock_ai_prediction(45)
    print("  Low Datapoints (<100) Result:", json.dumps(low_dp_result, indent=2))
    assert low_dp_result["verified"] is False, "Must reject prediction with verified=False when <100 datapoints!"
    assert "Insufficient data" in low_dp_result["error"], "Must specify insufficient datapoints reason!"

    valid_dp_result = mock_ai_prediction(150)
    assert valid_dp_result["verified"] is True, "Must accept prediction with verified=True when >=100 datapoints!"
    print("  AI Minimum Datapoint Gate   : [PASS]")

    # Step 4: Perform Pre-Merge Fallback Audit across backend Python scripts
    print("\n[Step 4] Running mandatory pre-merge audit across backend scripts...")
    root_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
    audit_report = perform_premerge_fallback_audit([root_dir])
    print(f"  Scanned backend files count : {audit_report['scanned_files']}")
    print(f"  Forbidden fallback hits     : {audit_report['hits_count']}")
    if audit_report["hits_count"] > 0:
        for h in audit_report["hits"]:
            print(f"    - Violation: {h['file']}:{h['line']} -> {h['content']}")
    assert audit_report["status"] == "PASS", f"Pre-merge audit failed! Hits found: {audit_report['hits']}"
    print("  Pre-Merge Fallback Audit    : [PASS] (0 hardcoded metric fallbacks found in production code)")

    # Step 5: Post-Task Cleanup
    print("\n[Step 5] Performing Post-Task Cleanup...")
    print("  No temporary AWS cloud resources were created during F.4 verification.")
    print("  Zero orphaned test items retained ($0.00 idle cost).")

    print("\n======================================================================")
    print("  [F.4 VERIFIED]: VERIFICATION MIDDLEWARE & PRE-MERGE CHECK PASSED")
    print("======================================================================\n")
    return 0

if __name__ == "__main__":
    sys.exit(verify_f4_middleware())
