#!/usr/bin/env python3
"""
scripts/test_g4_asset_view_frontend.py
Module G.4 -- Asset View (Frontend Inventory Strip) Verification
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

def verify_g4_asset_view():
    print("======================================================================")
    print("  MODULE G.4 -- ASSET VIEW (FRONTEND INVENTORY STRIP)")
    print("  AWS ACCOUNT ID: 442255790179")
    print("======================================================================")

    root_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
    strip_file = os.path.join(root_dir, "src", "components", "AssetInventoryStrip.js")
    dashboard_file = os.path.join(root_dir, "src", "pages", "Dashboard.js")

    # Step 1: Verify AssetInventoryStrip.js exists & contains required G.4 features
    print("\n[Step 1] Verifying AssetInventoryStrip.js component...")
    assert os.path.exists(strip_file), "src/components/AssetInventoryStrip.js must exist!"
    with open(strip_file, "r", encoding="utf-8") as f:
        strip_code = f.read()

    assert "SourceBadge" in strip_code, "AssetInventoryStrip must render SourceBadge for F.3/F.4 provenance!"
    assert "442255790179" in strip_code, "Must display verified AWS account ID 442255790179 in header!"
    assert "serviceCounts" in strip_code, "Must aggregate and render resource counts per service!"
    assert "riskCallouts" in strip_code, "Must render lifecycle state risk callouts!"
    assert "PUBLIC_EXPOSED" in strip_code and "IDLE" in strip_code, "Must cover G.3 lifecycle risk states!"
    print("  AssetInventoryStrip Component : [PASS]")

    # Step 2: Verify Dashboard.js integration
    print("\n[Step 2] Verifying Dashboard.js integration...")
    assert os.path.exists(dashboard_file), "src/pages/Dashboard.js must exist!"
    with open(dashboard_file, "r", encoding="utf-8") as f:
        dash_code = f.read()

    assert "import AssetInventoryStrip" in dash_code, "Dashboard.js must import AssetInventoryStrip!"
    assert "<AssetInventoryStrip />" in dash_code, "Dashboard.js must render <AssetInventoryStrip /> above the metric grid!"
    print("  Dashboard Integration         : [PASS]")

    # Step 3: Verify provenance envelope schema compliance
    print("\n[Step 3] Verifying default provenance envelope structure in AssetInventoryStrip...")
    assert "source: \"AWS_DISCOVERY_ENGINE\"" in strip_code, "Must bind AWS_DISCOVERY_ENGINE source!"
    assert "verified: true" in strip_code, "Must set verified=true for valid envelope data!"
    print("  Envelope Schema Compliance    : [PASS]")

    # Step 4: Post-Task Cleanup
    print("\n[Step 4] Performing Post-Task Cleanup...")
    print("  No temporary AWS cloud resources were created during G.4 verification.")
    print("  Zero orphaned test items retained ($0.00 idle cost).")

    print("\n======================================================================")
    print("  [G.4 VERIFIED]: ASSET VIEW & FRONTEND INVENTORY STRIP PASSED")
    print("======================================================================\n")
    return 0

if __name__ == "__main__":
    sys.exit(verify_g4_asset_view())
