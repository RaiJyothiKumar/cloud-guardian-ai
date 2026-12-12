import json
import os
import sys

import jwt

# Add services directory to sys.path so shared/rbac_utils imports cleanly
SERVICES_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "services"))
if SERVICES_DIR not in sys.path:
    sys.path.insert(0, SERVICES_DIR)

# Default to local Floci DynamoDB when running outside AWS Lambda/ECS
if not os.environ.get("AWS_ENDPOINT_URL") and not os.environ.get("AWS_EXECUTION_ENV"):
    os.environ["AWS_ENDPOINT_URL"] = "http://localhost:4566"

from shared.aws_clients import JWT_SECRET, get_resource
from rbac_utils import filter_items_by_tenant, require_tenant_match
from career_intelligence_lambda import lambda_function as career_mod
from profile_intelligence_lambda import lambda_function as profile_mod

dynamodb = get_resource("dynamodb")

TABLES_CONFIG = [
    ("cg_users", "email", None),
    ("cg_settings", "email", None),
    ("cg_alerts", "email", "timestamp"),
    ("cg_audit_logs", "userId", "timestamp"),
    ("cg_sessions", "sessionId", None),
    ("cg_predictions", "recordId", None),
    ("cg_billing_history", "recordId", None),
    ("cg_skill_profiles", "userId", None),
    ("cg_career_profiles", "userId", None),
]

TENANT_A = "tenant-A-test-iso"
TENANT_B = "tenant-B-test-iso"
DEFAULT_TENANT = "tenant-default-org"


def make_test_key(pk_name, sk_name, index, tenant_id):
    key = {pk_name: f"test_d2_{tenant_id.lower()}_{index}@cloudguardian.ai"}
    if sk_name:
        key[sk_name] = f"2026-08-04T00:00:0{index}Z"
    return key


def run_isolation_suite():
    print("======================================================================")
    print("  MODULE D.2 -- AUTOMATED MULTI-TENANT ISOLATION TEST SUITE           ")
    print(f"  Endpoint: {os.environ.get('AWS_ENDPOINT_URL', 'AWS Default')}         ")
    print("======================================================================\n")

    total_assertions = 0
    passed_assertions = 0
    seeded_items = []

    try:
        # Step 1: Seed temporary test items for Tenant A and Tenant B across all 9 tables
        print("[Step 1] Seeding test records for Tenant A and Tenant B across 9 tables...\n")
        print(f"{'TABLE NAME':<22} {'TENANT A ITEM':<20} {'TENANT B ITEM':<20} {'STATUS'}")
        print("-" * 75)

        for tname, pk_name, sk_name in TABLES_CONFIG:
            table = dynamodb.Table(tname)

            key_a = make_test_key(pk_name, sk_name, 1, TENANT_A)
            item_a = dict(key_a)
            item_a["tenantId"] = TENANT_A
            item_a["testTag"] = "d2_isolation_test"

            key_b = make_test_key(pk_name, sk_name, 2, TENANT_B)
            item_b = dict(key_b)
            item_b["tenantId"] = TENANT_B
            item_b["testTag"] = "d2_isolation_test"

            table.put_item(Item=item_a)
            table.put_item(Item=item_b)

            seeded_items.append((table, key_a))
            seeded_items.append((table, key_b))

            print(f"{tname:<22} {'SEEDED':<20} {'SEEDED':<20} [OK]")

        # Seed tenant membership + tenant status so Lambda cross-tenant tests execute end-to-end
        tenants_tbl = dynamodb.Table("cg_tenants")
        members_tbl = dynamodb.Table("cg_tenant_members")
        for tid, email, role in [
            (TENANT_A, f"test_d2_{TENANT_A.lower()}_1@cloudguardian.ai", "ADMIN"),
            (TENANT_B, f"test_d2_{TENANT_B.lower()}_2@cloudguardian.ai", "ADMIN"),
        ]:
            tenants_tbl.put_item(Item={"tenantId": tid, "name": tid, "status": "ACTIVE", "plan": "Free"})
            members_tbl.put_item(Item={"tenantId": tid, "userId": email, "role": role, "status": "ACTIVE"})
            seeded_items.append((tenants_tbl, {"tenantId": tid}))
            seeded_items.append((members_tbl, {"tenantId": tid, "userId": email}))

        print("-" * 75)
        print(f"Total test items seeded in DynamoDB: {len(seeded_items)}\n")

        # Step 2: Execute Isolation Assertions Across All 9 Tables
        print("[Step 2] Executing cross-tenant read & filtering assertions...\n")
        print(f"{'TABLE NAME':<22} {'CROSS-READ BLOCK':<18} {'FILTER SCOPE':<18} {'RESULT'}")
        print("-" * 75)

        for tname, pk_name, sk_name in TABLES_CONFIG:
            table = dynamodb.Table(tname)

            resp = table.scan()
            all_items = [i for i in resp.get("Items", []) if i.get("testTag") == "d2_isolation_test"]

            # Assertion 1: filter_items_by_tenant for Tenant A returns ONLY Tenant A items
            filtered_a = filter_items_by_tenant(all_items, TENANT_A)
            has_b_in_a = any(i.get("tenantId") == TENANT_B for i in filtered_a)

            total_assertions += 1
            if not has_b_in_a and len(filtered_a) >= 1:
                passed_assertions += 1
                filter_status = "PASS (0 LEAKAGE)"
            else:
                filter_status = "FAIL"

            # Assertion 2: require_tenant_match blocks Tenant A user from accessing Tenant B item
            item_b_sample = next(i for i in all_items if i.get("tenantId") == TENANT_B)
            blocked_cross_read = not require_tenant_match(item_b_sample, TENANT_A)

            total_assertions += 1
            if blocked_cross_read:
                passed_assertions += 1
                cross_status = "PASS (BLOCKED)"
            else:
                cross_status = "FAIL"

            # Assertion 3: SUPEROWNER bypasses tenant check
            filtered_super = filter_items_by_tenant(all_items, TENANT_A, user_role="SUPEROWNER")
            total_assertions += 1
            if len(filtered_super) == len(all_items):
                passed_assertions += 1

            print(f"{tname:<22} {cross_status:<18} {filter_status:<18} [PASSED]")

        # Step 2B: Module P Career & Skill Cross-Tenant Endpoint Read/Overwrite Checks
        print("\n[Step 2B] Verifying P.1-P.13 Cross-Tenant Read & Overwrite Protections...")
        email_a = f"test_d2_{TENANT_A.lower()}_1@cloudguardian.ai"
        email_b = f"test_d2_{TENANT_B.lower()}_2@cloudguardian.ai"
        tok_a = jwt.encode({"email": email_a, "tenantId": TENANT_A, "role": "ADMIN"}, JWT_SECRET, algorithm="HS256")

        # Attempt cross-tenant GET /career?userId=<Tenant B user>
        res_cross_career = career_mod.lambda_handler(
            {
                "httpMethod": "GET",
                "path": "/career",
                "queryStringParameters": {"userId": email_b},
                "headers": {"Authorization": f"Bearer {tok_a}"},
                "requestContext": {"identity": {"sourceIp": "127.0.0.1"}},
            },
            None,
        )
        total_assertions += 1
        if res_cross_career["statusCode"] == 403:
            passed_assertions += 1
            print(f"Cross-tenant GET /career?userId={email_b}: [PASS - 403 BLOCKED]")
        else:
            print(f"Cross-tenant GET /career?userId={email_b}: [FAIL - {res_cross_career['statusCode']}]")

        # Attempt forged token claiming TENANT_A email_b to overwrite Tenant B cg_career_profiles
        tok_forged = jwt.encode({"email": email_b, "tenantId": TENANT_A, "role": "VIEWER"}, JWT_SECRET, algorithm="HS256")
        members_tbl.put_item(Item={"tenantId": TENANT_A, "userId": email_b, "role": "VIEWER", "status": "ACTIVE"})
        seeded_items.append((members_tbl, {"tenantId": TENANT_A, "userId": email_b}))

        res_cross_write = profile_mod.lambda_handler(
            {
                "httpMethod": "POST",
                "path": "/profile/resume",
                "headers": {"Authorization": f"Bearer {tok_forged}"},
                "body": json.dumps({"resumeText": "Attempted overwrite of Tenant B profile"}),
                "requestContext": {"identity": {"sourceIp": "127.0.0.1"}},
            },
            None,
        )
        total_assertions += 1
        b_after = dynamodb.Table("cg_career_profiles").get_item(Key={"userId": email_b}).get("Item", {})
        if res_cross_write["statusCode"] == 403 and b_after.get("tenantId") == TENANT_B:
            passed_assertions += 1
            print("Cross-tenant cg_career_profiles overwrite: [PASS - 403 BLOCKED & INTACT]")
        else:
            print(f"Cross-tenant cg_career_profiles overwrite: [FAIL - {res_cross_write['statusCode']}]")

        print("-" * 75)
        print(f"Total Assertions Passed: {passed_assertions} / {total_assertions}\n")

        # Step 3: Verify existing single-tenant data returns correctly
        sample_default = {"email": "legacy_user@cloudguardian.ai", "tenantId": DEFAULT_TENANT}
        assert require_tenant_match(sample_default, DEFAULT_TENANT) is True, "Default tenant read failed"
        print("Legacy/Default tenant single-item access: [PASS - VERIFIED]\n")

    finally:
        print("[Step 4] Cleaning up seeded test records from DynamoDB...\n")
        cleaned_count = 0
        for table, key in seeded_items:
            try:
                table.delete_item(Key=key)
                cleaned_count += 1
            except Exception as exc:
                print(f"Warning: could not delete key {key}: {exc}")
        print(f"Cleaned up {cleaned_count} / {len(seeded_items)} temporary test records.")

    print("\n======================================================================")
    if passed_assertions == total_assertions and total_assertions > 0:
        print("  [D.2 ISOLATION TEST SUITE PASSED]: ZERO CROSS-TENANT LEAKAGE!       ")
        return 0
    print("  [D.2 ISOLATION TEST SUITE FAILED]: ASSERTION MISMATCH DETECTED.     ")
    return 1


if __name__ == "__main__":
    sys.exit(run_isolation_suite())
