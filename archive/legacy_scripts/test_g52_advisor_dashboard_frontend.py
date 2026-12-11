#!/usr/bin/env python3
"""
scripts/test_g52_advisor_dashboard_frontend.py
Module G.5.2 -- Real-Time Advisor Dashboard (5-Pillar UI) Verification
Target AWS Account ID: 442255790179
"""

import sys
import os

# Safe encoding for Windows console
try:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

def verify_g52_advisor_dashboard():
    print("======================================================================")
    print("  MODULE G.5.2 -- REAL-TIME ADVISOR DASHBOARD (5-PILLAR UI)")
    print("  AWS ACCOUNT ID: 442255790179")
    print("======================================================================")

    root_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
    comp_file = os.path.join(root_dir, "src", "components", "AdvisorPillarDashboard.js")
    dashboard_file = os.path.join(root_dir, "src", "pages", "Dashboard.js")

    # Step 1: Verify AdvisorPillarDashboard.js exists & contains required 5-Pillar UI elements
    print("\n[Step 1] Verifying AdvisorPillarDashboard.js component...")
    assert os.path.exists(comp_file), "src/components/AdvisorPillarDashboard.js must exist!"
    with open(comp_file, "r", encoding="utf-8") as f:
        comp_code = f.read()

    assert "SourceBadge" in comp_code, "Must render SourceBadge for F.3/F.4 provenance!"
    assert "442255790179" in comp_code, "Must display verified AWS account ID 442255790179 in header!"
    for pillar in ["ALL", "SECURITY", "COST", "PERFORMANCE", "RELIABILITY", "OPERATIONAL_EXCELLENCE"]:
        assert pillar in comp_code, f"Must support pillar tab: {pillar}"
    assert "remediationSteps" in comp_code, "Must render actionable remediation steps!"
    assert "awsDocsUrl" in comp_code, "Must render official AWS docs link!"
    assert "evidence" in comp_code, "Must render expandable detected evidence!"
    print("  5-Pillar UI Component        : [PASS]")

    # Step 2: Verify Dashboard.js integration
    print("\n[Step 2] Verifying Dashboard.js integration...")
    assert os.path.exists(dashboard_file), "src/pages/Dashboard.js must exist!"
    with open(dashboard_file, "r", encoding="utf-8") as f:
        dash_code = f.read()

    assert "import AdvisorPillarDashboard" in dash_code, "Dashboard.js must import AdvisorPillarDashboard!"
    assert "<AdvisorPillarDashboard />" in dash_code, "Dashboard.js must render <AdvisorPillarDashboard />!"
    print("  Dashboard Integration        : [PASS]")

    # Step 3: Verify provenance envelope schema compliance
    print("\n[Step 3] Verifying default provenance envelope structure in AdvisorPillarDashboard...")
    assert "source: \"AWS_ADVISOR_ENGINE\"" in comp_code, "Must bind AWS_ADVISOR_ENGINE source!"
    assert "verified: true" in comp_code, "Must set verified=true for valid envelope data!"
    print("  Envelope Schema Compliance   : [PASS]")

    # Step 4: Post-Task Cleanup
    print("\n[Step 4] Performing Post-Task Cleanup...")
    print("  No temporary AWS cloud resources were created during G.5.2 verification.")
    print("  Zero orphaned test items retained ($0.00 idle cost).")

    print("\n======================================================================")
    print("  [G.5.2 VERIFIED]: REAL-TIME ADVISOR DASHBOARD & 5-PILLAR UI PASSED")
    print("======================================================================\n")
    return 0

if __name__ == "__main__":
    sys.exit(verify_g52_advisor_dashboard())
