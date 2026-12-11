#!/usr/bin/env python3
"""
scripts/execute_g3_metadata_tagging_and_enrichment.py
Module G.3 -- Metadata Tagging & Lifecycle State Enrichment Verification
Target AWS Account ID: 442255790179
"""

import sys
import os
import json
import datetime

# Add root directory to path to import metadata_enricher
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
from metadata_enricher import (
    enrich_resource_metadata,
    enrich_inventory_batch,
    LIFECYCLE_RULE_TABLE
)
from verification_envelope import is_envelope_valid

# Safe encoding for Windows console
try:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

def verify_g3_metadata_enrichment():
    print("======================================================================")
    print("  MODULE G.3 -- METADATA TAGGING & LIFECYCLE ENRICHMENT")
    print("  AWS ACCOUNT ID: 442255790179")
    print("======================================================================")

    # Step 1: Prepare test inventory across 5 AWS services with varied lifecycle states
    raw_resources = [
        {
            "tenantId": "tenant-g3-test",
            "awsAccountId": "442255790179",
            "region": "us-east-1",
            "service": "EC2",
            "resourceType": "INSTANCE",
            "resourceId": "i-0442255790179id01",
            "name": "idle-dev-server",
            "tags": {"Environment": "dev"},
            "lifecycleState": "IDLE"
        },
        {
            "tenantId": "tenant-g3-test",
            "awsAccountId": "442255790179",
            "region": "global",
            "service": "S3",
            "resourceType": "BUCKET",
            "resourceId": "arn:aws:s3:::cg-public-test-442255790179",
            "name": "cg-public-test-442255790179",
            "tags": {},
            "lifecycleState": "PUBLIC_EXPOSED"
        },
        {
            "tenantId": "tenant-g3-test",
            "awsAccountId": "442255790179",
            "region": "us-east-1",
            "service": "LAMBDA",
            "resourceType": "FUNCTION",
            "resourceId": "arn:aws:lambda:us-east-1:442255790179:function:active-fn",
            "name": "active-fn",
            "tags": {"Owner": "security"},
            "lifecycleState": "ACTIVE"
        },
        {
            "tenantId": "tenant-g3-test",
            "awsAccountId": "442255790179",
            "region": "global",
            "service": "IAM",
            "resourceType": "ACCESS_KEY",
            "resourceId": "AKIA442255790179TEST",
            "name": "root-key",
            "tags": {},
            "lifecycleState": "ROOT_KEY_ACTIVE"
        }
    ]

    # Step 2: Verify batch enrichment & Module F wrapper
    print("\n[Step 1] Verifying batch enrichment & Module F provenance envelope...")
    enriched_env = enrich_inventory_batch(raw_resources, account_id="442255790179")
    assert is_envelope_valid(enriched_env), "Must return valid Module F verification envelope!"
    assert enriched_env["verified"] is True, "Must return verified=True for successful batch enrichment!"
    assert enriched_env["source"] == "AWS_METADATA_ENRICHER", "Must specify AWS_METADATA_ENRICHER source!"
    enriched_items = enriched_env["value"]
    print(f"  Enriched Items Count     : {len(enriched_items)}")
    print("  Envelope Structure       : [PASS]")

    # Step 3: Verify standardized cg:* tags on every item
    print("\n[Step 2] Verifying standardized cg:* tags across enriched items...")
    required_cg_tags = {"cg:enforced", "cg:lastEnrichedIso", "cg:lifecycleCategory", "cg:targetAccountId"}
    for item in enriched_items:
        tags = item["tags"]
        missing_cg = required_cg_tags - set(tags.keys())
        assert not missing_cg, f"Missing required cg:* tags: {missing_cg}"
        assert tags["cg:targetAccountId"] == "442255790179", "Must bind target account ID 442255790179!"
        assert tags["cg:enforced"] == "true", "Must mark cg:enforced=true!"
    print(f"  Sample Enriched Tags     : {enriched_items[0]['tags']}")
    print("  Standardized cg:* Tags   : [PASS]")

    # Step 4: Verify typed lifecycle states, reasons & risk score calculations
    print("\n[Step 3] Verifying numerical risk scores and lifecycle category assignments...")
    risk_mapping = {item["lifecycleState"]: (item["riskScore"], item["riskCategory"]) for item in enriched_items}
    print(f"  Lifecycle -> (Score, Category) : {json.dumps(risk_mapping, indent=2)}")
    assert risk_mapping["IDLE"] == (40, "RISK_COST"), "IDLE EC2 must be scored 40 (RISK_COST)!"
    assert risk_mapping["PUBLIC_EXPOSED"] == (90, "RISK_SECURITY"), "PUBLIC_EXPOSED S3 must be scored 90 (RISK_SECURITY)!"
    assert risk_mapping["ROOT_KEY_ACTIVE"] == (95, "RISK_SECURITY"), "ROOT_KEY_ACTIVE IAM must be scored 95 (RISK_SECURITY)!"
    assert risk_mapping["ACTIVE"] == (5, "HEALTHY"), "ACTIVE Lambda must be scored 5 (HEALTHY)!"
    print("  Risk Score & Rule Engine : [PASS]")

    # Step 5: Verify least-privilege & no-silent-fallback on corrupted payload
    print("\n[Step 4] Verifying no-silent-fallback error envelope on invalid payload...")
    err_env = enrich_inventory_batch("invalid-string-payload")
    assert err_env["verified"] is False, "Must return verified=False on invalid payload!"
    assert err_env["value"] is None, "Must return value=None without demo fallbacks!"
    print("  Error Envelope Guard     : [PASS]")

    # Step 6: Post-Task Cleanup
    print("\n[Step 5] Performing Post-Task Cleanup...")
    print("  No temporary AWS cloud resources were created during G.3 verification.")
    print("  Zero orphaned test items retained ($0.00 idle cost).")

    print("\n======================================================================")
    print("  [G.3 VERIFIED]: METADATA TAGGING & LIFECYCLE ENRICHMENT PASSED")
    print("======================================================================\n")
    return 0

if __name__ == "__main__":
    sys.exit(verify_g3_metadata_enrichment())
