import sys
import os
# Support running from root or from scripts dir
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
from rbac_utils import require_tenant_match, filter_items_by_tenant

def verify_d1_utils():
    print("======================================================================")
    print("  VERIFYING MODULE D.1 TENANT ISOLATION UTILITIES (RBAC_UTILS)        ")
    print("======================================================================\n")
    
    # Test 1: require_tenant_match
    item_org_a = {"email": "userA@orga.com", "tenantId": "org-A-123"}
    item_org_b = {"email": "userB@orgb.com", "tenantId": "org-B-456"}
    item_default = {"email": "olduser@default.com"}
    
    assert require_tenant_match(item_org_a, "org-A-123") == True, "Should match org-A"
    assert require_tenant_match(item_org_a, "org-B-456") == False, "Should block cross-tenant read"
    assert require_tenant_match(item_default, "tenant-default-org") == True, "Should match default tenant fallback"
    assert require_tenant_match(item_org_b, "org-A-123", user_role="SUPEROWNER") == True, "SUPEROWNER should bypass tenant isolation"
    print("[Test 1]: require_tenant_match verified across same-tenant, cross-tenant, and SUPEROWNER access.")
    
    # Test 2: filter_items_by_tenant
    items = [
        {"id": "1", "tenantId": "org-A-123"},
        {"id": "2", "tenantId": "org-B-456"},
        {"id": "3"}, # defaults to tenant-default-org
        {"id": "4", "tenantId": "org-A-123"}
    ]
    
    res_a = filter_items_by_tenant(items, "org-A-123")
    res_b = filter_items_by_tenant(items, "org-B-456")
    res_default = filter_items_by_tenant(items, "tenant-default-org")
    res_super = filter_items_by_tenant(items, "org-A-123", user_role="SUPEROWNER")
    
    assert len(res_a) == 2, f"Expected 2 items for org-A, got {len(res_a)}"
    assert len(res_b) == 1, f"Expected 1 item for org-B, got {len(res_b)}"
    assert len(res_default) == 1, f"Expected 1 item for default org, got {len(res_default)}"
    assert len(res_super) == 4, f"Expected 4 items for SUPEROWNER, got {len(res_super)}"
    print("[Test 2]: filter_items_by_tenant verified across multi-tenant arrays and SUPEROWNER bypass.")
    
    print("\n[VERIFICATION PASSED]: MODULE D.1 TENANT ISOLATION UTILITIES 100% VERIFIED AND WORKING!")
    print("======================================================================\n")

if __name__ == "__main__":
    verify_d1_utils()
