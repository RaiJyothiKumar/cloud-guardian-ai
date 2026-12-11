# Module E.3 — Enterprise Mode (Customer-Controlled KMS) Architecture Design

**Status:** DEFERRED IN V1 (Design Documented & Forward-Compatible Schema Verified)

## 1. Architectural Overview

CloudGuardian supports two KMS encryption modes in the `cg_encryption_metadata` DynamoDB table:
1. **`MANAGED` (Default for v1):**
   - CloudGuardian manages a unified KMS customer managed key / envelope wrapping key (`alias/cloudguardian-data-key`) for all tenants.
   - Tenant isolation is cryptographically enforced via AWS KMS **EncryptionContext** (`tenantId=<tenant_id>`).
2. **`CUSTOMER_MANAGED` (Enterprise Mode — Deferred for v2):**
   - Enterprise tenants supply their own AWS KMS Customer Managed Key ARN (e.g., `arn:aws:kms:us-east-1:111122223333:key/customer-key-id`).
   - The customer attaches an AWS KMS Key Policy allowing CloudGuardian execution IAM roles (`kms:Encrypt`, `kms:Decrypt`, `kms:GenerateDataKey`) with condition string `aws:PrincipalArn`.
   - If the customer revokes `kms:Decrypt` permission in their KMS Key Policy, CloudGuardian immediately loses access to decrypt that tenant's stored sensitive fields (`externalId`, `refreshTokenHash`), providing instantaneous customer-controlled data kill-switches.

---

## 2. DynamoDB Schema (`cg_encryption_metadata`)

```json
{
  "tenantId": "tenant-enterprise-org-01",
  "mode": "CUSTOMER_MANAGED",
  "kmsKeyArn": "arn:aws:kms:us-east-1:111122223333:key/example-enterprise-key-id",
  "rotationEnabled": true,
  "lastRotatedAt": "2026-08-04T00:00:00Z",
  "enterpriseKeyPolicyStatus": "DESIGN_VERIFIED_DEFERRED_V1"
}
```

---

## 3. Why Deferred in v1
- **Operational Burden:** Requires customer IAM key policy coordination and external AWS account cross-account KMS permissions.
- **RBAC Dependency:** Adds support overhead before Role-Based Access Control (Module A) and multi-tenant billing tiers (Module I) are fully deployed.
- **Forward Compatibility:** Schema and `get_tenant_encryption_metadata()` helper already support `mode: "CUSTOMER_MANAGED"` without any database migrations needed when enabled in v2.
