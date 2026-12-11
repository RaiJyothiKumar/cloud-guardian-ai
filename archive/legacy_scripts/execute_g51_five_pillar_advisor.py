#!/usr/bin/env python3
"""
scripts/execute_g51_five_pillar_advisor.py
Module G.5.1 -- Universal Advisor Engine (5-Pillar Architecture Expansion) Verification
Target AWS Account ID: 442255790179
"""

import sys
import os
import json

# Add root directory to path to import universal_advisor_service
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
from universal_advisor_service import (
    generate_advisor_findings,
    PILLAR_RULE_CATALOG
)
from verification_envelope import is_envelope_valid

# Safe encoding for Windows console
try:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

def verify_g51_five_pillar_advisor():
    print("======================================================================")
    print("  MODULE G.5.1 -- 5-PILLAR ARCHITECTURE EXPANSION (ADVISOR V3)")
    print("  AWS ACCOUNT ID: 442255790179")
    print("======================================================================")

    # Step 1: Prepare multi-service AWS test inventory covering all 5 pillars
    sample_inventory = [
        {
            "service": "S3",
            "resourceId": "cg-public-test-442255790179",
            "resourceType": "BUCKET",
            "lifecycleState": "PUBLIC_EXPOSED",
            "tags": {"Environment": "dev", "Owner": "security"}
        },
        {
            "service": "EC2",
            "resourceId": "i-0442255790179id01",
            "resourceType": "INSTANCE",
            "lifecycleState": "IDLE",
            "tags": {"Environment": "dev", "Owner": "devops"}
        },
        {
            "service": "LAMBDA",
            "resourceId": "arn:aws:lambda:us-east-1:442255790179:function:throttled-fn",
            "resourceType": "FUNCTION",
            "lifecycleState": "THROTTLED",
            "tags": {"Environment": "prod", "Owner": "backend"}
        },
        {
            "service": "RDS",
            "resourceId": "db-442255790179-main",
            "resourceType": "DB_INSTANCE",
            "lifecycleState": "AVAILABLE",
            "multiAz": False,
            "tags": {"Environment": "prod", "Owner": "dbadmin"}
        },
        {
            "service": "EC2",
            "resourceId": "i-0442255790179untagged",
            "resourceType": "INSTANCE",
            "lifecycleState": "RUNNING",
            "tags": {}  # Missing mandatory tags -> Operational Excellence finding
        }
    ]

    in_memory_db = {}

    # Step 2: Generate findings & verify 5 pillars + Module F wrapper
    print("\n[Step 1] Verifying 5-Pillar finding generation & Module F provenance envelope...")
    env_first = generate_advisor_findings(
        sample_inventory,
        tenant_id="tenant-442255790179",
        in_memory_store=in_memory_db
    )
    assert is_envelope_valid(env_first), "Must return valid Module F verification envelope!"
    assert env_first["verified"] is True, "Must return verified=True for successful advisor run!"
    assert env_first["source"] == "AWS_ADVISOR_ENGINE", "Must specify AWS_ADVISOR_ENGINE source!"

    findings = env_first["value"]
    print(f"  Total Findings Generated : {len(findings)}")
    found_pillars = set(f["pillar"] for f in findings)
    print(f"  Pillars Triggered        : {sorted(list(found_pillars))}")
    assert set(["SECURITY", "COST", "PERFORMANCE", "RELIABILITY", "OPERATIONAL_EXCELLENCE"]).issubset(found_pillars), (
        "Must generate recommendations across all 5 Well-Architected pillars!"
    )
    print("  5-Pillar Rule Coverage   : [PASS]")

    # Step 3: Verify 16-key finding schema compliance
    print("\n[Step 2] Verifying strict 16-key finding schema...")
    required_keys = {
        "findingId", "tenantId", "pillar", "resourceId", "resourceType",
        "title", "description", "impact", "effort", "evidence", "confidence",
        "estimatedSavings", "remediationSteps", "awsDocsUrl", "occurrences",
        "firstSeen", "lastSeen"
    }
    for f in findings:
        missing = required_keys - set(f.keys())
        assert not missing, f"Finding missing required schema keys: {missing}"
        assert isinstance(f["remediationSteps"], list) and len(f["remediationSteps"]) > 0, "Must provide actionable remediation steps!"
        assert f["awsDocsUrl"].startswith("https://docs.aws.amazon.com/"), "Must reference official AWS docs!"
    print(f"  Sample Finding Title     : {findings[0]['title']}")
    print(f"  Sample Remediation Steps : {findings[0]['remediationSteps'][0]}")
    print("  16-Key Finding Schema    : [PASS]")

    # Step 4: Verify deduplication (second pass increments occurrences, zero duplicate rows)
    print("\n[Step 3] Verifying deduplication engine on second advisor execution...")
    initial_count = len(in_memory_db)
    env_second = generate_advisor_findings(
        sample_inventory,
        tenant_id="tenant-442255790179",
        in_memory_store=in_memory_db
    )
    second_findings = env_second["value"]
    assert len(in_memory_db) == initial_count, "Deduplication must prevent duplicate rows in store!"
    assert all(f["occurrences"] == 2 for f in second_findings), "Second pass must increment occurrences to 2!"
    print(f"  Occurrences Count        : {second_findings[0]['occurrences']} (incremented correctly)")
    print("  Deduplication Engine     : [PASS]")

    # Step 5: Verify least-privilege / error envelope guard
    print("\n[Step 4] Verifying error envelope guard without silent demo fallbacks...")
    err_env = generate_advisor_findings("invalid-payload")
    assert err_env["verified"] is False, "Must return verified=False on invalid input!"
    assert err_env["value"] is None, "Must return value=None without silent placeholders!"
    print("  Error Envelope Guard     : [PASS]")

    # Step 6: Post-Task Cleanup
    print("\n[Step 5] Performing Post-Task Cleanup...")
    in_memory_db.clear()
    print("  No temporary AWS cloud resources were mutated during G.5.1 verification.")
    print("  Zero orphaned test findings retained ($0.00 idle cost).")

    print("\n======================================================================")
    print("  [G.5.1 VERIFIED]: 5-PILLAR ARCHITECTURE EXPANSION & ADVISOR PASSED")
    print("======================================================================\n")
    return 0

if __name__ == "__main__":
    sys.exit(verify_g51_five_pillar_advisor())
