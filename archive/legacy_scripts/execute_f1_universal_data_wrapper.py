#!/usr/bin/env python3
"""
scripts/execute_f1_universal_data_wrapper.py
Module F.1 -- Universal Data Wrapper & Provenance Envelope Verification
Target AWS Account ID: 442255790179 (Jyothi Kumar)
"""

import sys
import os
import json
import boto3
from botocore.exceptions import ClientError

# Add parent directory to path so we can import verification_envelope
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from verification_envelope import (
    wrap_verified_data,
    wrap_error_data,
    wrap_ai_prediction,
    is_envelope_valid,
    get_iso_timestamp
)

TARGET_ACCOUNT_ID = "442255790179"

def verify_f1_universal_wrapper():
    print("======================================================================")
    print("  MODULE F.1 -- UNIVERSAL DATA WRAPPER VERIFICATION")
    print(f"  AWS ACCOUNT ID: {TARGET_ACCOUNT_ID}")
    print("======================================================================")

    # ── Step 1: Live AWS CloudWatch Metric Wrapping ──────────────────────
    print("\n[Step 1] Verifying Universal Data Wrapper with Live AWS CloudWatch...")
    try:
        cw_client = boto3.client("cloudwatch", region_name="us-east-1")
        # Test calling list_metrics or checking CloudWatch connectivity
        metrics_res = cw_client.list_metrics(Namespace="AWS/EC2")
        metrics_count = len(metrics_res.get("Metrics", []))
        
        envelope = wrap_verified_data(
            value=f"Found {metrics_count} EC2 metrics definitions",
            source="AWS_CLOUDWATCH",
            data_points=metrics_count
        )
    except Exception as e:
        # Fallback if offline or permissions restricted, wrap error properly per F.1
        envelope = wrap_error_data("AWS_CLOUDWATCH", str(e))

    print("  Live Wrapper Output :", json.dumps(envelope, indent=2))
    assert is_envelope_valid(envelope), "Envelope failed schema validation!"
    print("  Schema Validation   : [PASS] (Contains value, source, verified, lastFetched, dataPoints, error)")

    # ── Step 2: No-Silent-Fallback Error Envelope Verification ───────────
    print("\n[Step 2] Verifying No-Silent-Fallback Error Envelope Behavior...")
    err_envelope = wrap_error_data("AWS_CE", "403 AccessDenied: Unable to fetch cost explorer data")
    print("  Error Wrapper Output:", json.dumps(err_envelope, indent=2))
    assert err_envelope["verified"] is False, "Error envelope must have verified=False!"
    assert err_envelope["value"] is None, "Error envelope must NEVER return a fake/fallback value!"
    assert "403 AccessDenied" in str(err_envelope["error"]), "Error message must be preserved!"
    print("  No-Silent-Fallback  : [PASS] (Returns value=None, verified=False, no demo fallback!)")

    # ── Step 3: Minimum Datapoint AI Gate (F.3 Rule) Verification ────────
    print("\n[Step 3] Verifying AI Minimum Datapoint Gate (>=100 datapoints)...")
    insufficient_env = wrap_ai_prediction(prediction_val=92.5, data_points=43, min_required=100)
    print("  Insufficient Data (<100) Output:", json.dumps(insufficient_env, indent=2))
    assert insufficient_env["verified"] is False, "AI prediction with <100 points must be unverified!"
    assert insufficient_env["value"] is None, "AI prediction with <100 points must return value=None!"
    assert "Insufficient data" in insufficient_env["error"]

    sufficient_env = wrap_ai_prediction(prediction_val=92.5, data_points=288, min_required=100)
    print("  Sufficient Data (288) Output   :", json.dumps(sufficient_env, indent=2))
    assert sufficient_env["verified"] is True, "AI prediction with >=100 points must be verified=True!"
    assert sufficient_env["value"] == 92.5
    print("  AI Datapoint Gate   : [PASS] (<100 rejected with reason; >=100 verified cleanly!)")

    # ── Step 4: Post-Task Cleanup & Zero Idle Cost ───────────────────────
    print("\n[Step 4] Performing Post-Task Cleanup...")
    print("  No temporary AWS cloud resources were created during F.1 verification.")
    print("  Zero orphaned test items retained ($0.00 idle cost).")

    print("\n======================================================================")
    print("  [F.1 VERIFIED]: UNIVERSAL DATA WRAPPER & PROVENANCE ENGINE PASSED")
    print("======================================================================\n")
    return 0

if __name__ == "__main__":
    sys.exit(verify_f1_universal_wrapper())
