# Cloud Guardian UI — Pin-to-Pin Code Audit

> **Audit Date:** 2026-12-11  
> **Scope:** Read-only pin-to-pin inspection of every file in `src/`, `services/` (18 Lambda folders + 8 shared Python files), `infra/main.tf`, `Dockerfile`, `docker-compose.yml`, and `.github/workflows/deploy.yml`.  
> **Target Goal:** Migration planning for zero-expiry unified local/Docker/Floci & production architecture.

---

## 1. Hardcoded AWS & Dead-Account Dependencies (Exact File + Line / Value)

| Category | Exact File & Line | Hardcoded Value | Notes |
|---|---|---|---|
| **Dead API Gateway (`zbh7jvxzl8`)** | `src/` (all files) | **0 occurrences** (removed in Phase 2) | All `src/` files now import `API_BASE` from `src/config/api.js` |
| **AWS Account ID (`442255790179`)** | `src/components/AdvisorPillarDashboard.js` L21, 23, 33, 45, 69, 71, 93, 116, 139, 141, 296 | `tenant-442255790179`, `bucket-public-dev-442255790179`, `442255790179-root`, `442255790179-config`, `442255790179` | Default fallback UI data & banner header |
| **AWS Account ID (`442255790179`)** | `src/components/AssetInventoryStrip.js` L138 | `Universal Asset Inventory (AWS: 442255790179)` | Hardcoded label in UI strip |
| **AWS Account ID (`442255790179`)** | `src/pages/Settings.js` L973, L1080 | `arn:aws:iam::442255790179:root`, `🔑 ACCOUNT: 442255790179` | Hardcoded IAM trust policy snippet & account badge |
| **AWS Account ID (`442255790179`)** | `services/control-service/lambda_function.py` L14 | `arn:aws:sns:us-east-1:442255790179:cloud-alerts` | Hardcoded dead SNS topic ARN |
| **AWS Account ID (`442255790179`)** | `services/prediction_engine_code/lambda_function.py` L78–80 | `resource_id = "ACCOUNT_442255790179"` | Hardcoded record metadata |
| **AWS Account ID (`442255790179`)** | `services/discovery_service.py` L5, 60, 229 | `account_id: str = "442255790179"`, `i-0442255790179a111` | Default parameter & simulated fallback |
| **AWS Account ID (`442255790179`)** | `services/metadata_enricher.py` L5, 62, 102 | `account_id: str = "442255790179"` | Default parameter |
| **AWS Account ID (`442255790179`)** | `services/polling_scheduler.py` L5, 40, 60 | `"TargetAccount": "442255790179"`, `account_id: str = "442255790179"` | Default EventBridge target payload & param |
| **AWS Account ID (`442255790179`)** | `services/universal_advisor_service.py` L5, 156, 254 | `tenant_id: str = "tenant-442255790179"` | Default tenant parameter |
| **AWS Account ID (`442255790179`)** | `services/billing_service_lambda/lambda_function.py` L31; `services/usage_service_lambda/lambda_function.py` L34; `services/verification_middleware.py` L5 | `442255790179` (comments only) | Doc/comment references |
| **AWS Account ID (`093796421952`)** | `src/`, `services/`, `infra/` | **0 occurrences** | Removed from `src/App.js` in Phase 2 |
| **Hardcoded EC2 Instance IDs** | `services/control-service/lambda_function.py` L12 | `INSTANCE_ID = "i-0663beb3fea2f8cd5"` | Hardcoded target for `ec2.stop_instances` |
| **Hardcoded EC2 Instance IDs** | `services/usage_service_lambda/lambda_function.py` L13 | `DEFAULT_INSTANCE_ID = "i-0663beb3fea2f8cd5"` | Default instance for CloudWatch/EC2 metrics |
| **Hardcoded EC2 Instance IDs** | `src/components/AdvisorPillarDashboard.js` L47, 60; `src/mocks/demoInterceptor.js` L91, 92, 124, 225 | `i-0987654321fedcba0`, `i-098ab34cd56ef7890`, `i-0c9e8d7a6b5f4e3d2` | Static UI fallback / demo fixture IDs |
| **Hardcoded ARNs (IAM / SNS / S3 / CloudTrail)** | `services/control-service/lambda_function.py` L14 | `arn:aws:sns:us-east-1:442255790179:cloud-alerts` | Dead SNS topic ARN |
| **Hardcoded ARNs (IAM / SNS / S3 / CloudTrail)** | `services/attack_path_service_code/lambda_function.py` L15 | `arn:aws:iam::123:role/dev-role` | Fallback attack path fixture |
| **Hardcoded ARNs (IAM / SNS / S3 / CloudTrail)** | `services/compliance_service_code/lambda_function.py` L13–15 | `arn:aws:iam::123:user/dev`, `arn:aws:iam::123:root`, `arn:aws:cloudtrail:us-east-1:123:trail/global` | Fallback compliance control fixtures |
| **Hardcoded ARNs (IAM / SNS / S3 / CloudTrail)** | `services/security_timeline_service_code/lambda_function.py` L19, 28, 37, 55 | `arn:aws:iam::123456789012:root`, `arn:aws:s3:::customer-pii-data` | Fallback security timeline fixtures |
| **Hardcoded ARNs (IAM / SNS / S3 / CloudTrail)** | `src/pages/Settings.js` L973, L1174 | `arn:aws:iam::442255790179:root`, `arn:aws:iam::123456789012:role/nexus-lambda-role` | Trust policy snippet & input placeholder |
| **Hardcoded Emails** | `services/auth_service_code/lambda_function.py` L266, 374, 1344, 1679 | `Source="raijyothikumar@gmail.com"` | Hardcoded SES sender address |
| **Hardcoded Emails** | `services/admin_service_code/lambda_function.py` L80 | `Source="raijyothikumar7@gmail.com"` | Hardcoded SES sender address |
| **Hardcoded Emails** | `services/billing_service_lambda/lambda_function.py` L174 | `"govindurai1981@gmail.com"` | Hardcoded default fallback tenant email |
| **Hardcoded Emails** | `services/device_trust_service_lambda/lambda_function.py` L22 | `'govindurai1981@gmail.com'` | Hardcoded default query email |
| **Hardcoded Emails** | `services/prediction_engine_code/lambda_function.py` L79 | `record_id = "govindurai1981@gmail.com"` | Hardcoded DynamoDB `recordId` key |
| **Hardcoded Emails** | `services/control-service/lambda_function.py` L50 | `"kumar@gmail.com"` | Hardcoded default email when missing in body |
| **Hardcoded JWT Secrets & Encryption Keys** | `services/auth_service_code/lambda_function.py` L64 | `JWT_SECRET = "cloudguardian-secret-key"` | HS256 signing & verification secret |
| **Hardcoded JWT Secrets & Encryption Keys** | `services/settings-service/lambda_function.py` L10 | `JWT_SECRET = "cloudguardian-secret-key"` | HS256 verification secret |
| **Hardcoded JWT Secrets & Encryption Keys** | `services/rbac_utils.py` L4, 23 (and all 7 identical copies in `services/*/rbac_utils.py`) | `JWT_SECRET = "cloudguardian-secret-key"` | HS256 verification secret |
| **Hardcoded JWT Secrets & Encryption Keys** | `services/encryption_utils.py` L10, 37 | `DEFAULT_ENVELOPE_KEY = b"cloudguardian-enterprise-kms-managed-master-key-256"`, `'kmsKeyArn': 'alias/cloudguardian-data-key'` | Static fallback envelope key & alias |
| **Hardcoded Regions** | `infra/main.tf` L2; `services/rbac_utils.py` L24 (+ 7 copies); `services/encryption_utils.py` L27, 61, 95; `services/discovery_service.py` L61, 312; `services/polling_scheduler.py` L45, 61; `services/universal_advisor_service.py` L200; `services/admin_service_code/lambda_function.py` L76; `services/audit_service_code/lambda_function.py` L48; `services/aws_connection_service_lambda/lambda_function.py` L7, 73; `services/prediction_engine_code/lambda_function.py` L6, 7 | `us-east-1` | Region hardcoded in `boto3.client`/`resource` & Terraform; **`eu-north-1` = 0 occurrences** |
| **Hardcoded Localhost Links & Tenant IDs** | `src/pages/Admin.js` L149; `services/admin_service_code/lambda_function.py` L77; `services/auth_service_code/lambda_function.py` L1339 | `http://localhost:3000/recover?token=...`, `http://localhost:3000/accept-invite?token=...` | Breaks deployed Vercel / non-localhost invite & recovery links |
| **Hardcoded Localhost Links & Tenant IDs** | `services/control-service/lambda_function.py` L54 | `tenant_id = authorizer.get("tenantId", "8650a5b9-ff8b-4df4-b4a1-e664efbf3e4a")` | Hardcoded fallback UUID tenant |

---

## 2. Exact DynamoDB Tables & Schemas Actually Used in Code

> **Note:** Zero services read table names from environment variables; every `dynamodb.Table(...)` call hardcodes the literal table name string.

| Table Name | Defined in `infra/main.tf`? | PK Used in Code | SK Used in Code | GSIs Used in Code | Services Reading/Writing | Schema Conflict? |
|---|---|---|---|---|---|---|
| `cg_users` | ✅ `PK=email` | `email` | — | — | `auth_service_code`, `admin_service_code`, `rbac_service_lambda`, `rbac_utils.py` | ✅ Matches TF |
| `cg_settings` | ✅ `PK=email` | `email` | — | — | `settings-service`, `alert_service_lambda`, `security_service_lambda`, `usage_service_lambda` | ⚠️ `settings-service` `put_item` overwrites `role_arn` & `instance_id` |
| `cg_tenants` | ✅ `PK=tenantId` | `tenantId` | — | — | `auth_service_code`, `rbac_utils.py` | ✅ Matches TF |
| `cg_tenant_members` | ✅ `PK=tenantId, SK=userId` | `tenantId` | `userId` | — | `auth_service_code`, `rbac_service_lambda`, `rbac_utils.py` | ✅ Matches TF |
| `cg_invites` | ✅ `PK=inviteToken` | `inviteToken` | — | — | `auth_service_code`, `admin_service_code` (recovery tokens) | ✅ Matches TF |
| `cg_api_keys` | ✅ `PK=keyId`, GSI `tenantIndex` (`tenantId`) | `keyId` | — | `tenantIndex` (`tenantId`) | `auth_service_code`, `rbac_utils.py` | ✅ Matches TF |
| `cg_refresh_tokens` | ✅ `PK=tokenId` | `tokenId` | — | — | `auth_service_code` | ✅ Matches TF |
| `cg_organizations` | ✅ `PK=orgId` | `orgId` | — | — | `auth_service_code` | ✅ Matches TF |
| `cg_rate_limits` | ✅ `PK=tenantMinuteId` (TTL `expireAt`) | `tenantMinuteId` | — | — | `rbac_utils.py` | ✅ Matches TF |
| `cg_aws_connections` | ✅ `PK=tenantId, SK=accountId` | `tenantId` | `accountId` | — | `aws_connection_service_lambda` | ✅ Matches TF |
| `cg_audit_logs` | ✅ `PK=userId, SK=timestamp` | `userId` | `timestamp` | — | `auth_service_code`, `admin_service_code`, `prediction_engine_code` (scan) | ✅ Matches TF |
| `cg_device_sessions` | ✅ `PK=sessionId` | Scan only | — | — | `device_trust_service_lambda` (`sessions_table.scan()`) | ⚠️ Never written to; auth writes `cg_sessions` instead |
| `cg_alerts` | ⚠️ `PK=alertId` (NO SK, NO GSI) | `email` (in `alert_service_lambda`, `billing_service_lambda`), `alertId` (in TF) | `timestamp` (in `alert_service_lambda`, `billing_service_lambda`) | `tenantId-index` (`tenantId`) | `alert_service_lambda`, `billing_service_lambda`, `auth_service_code`, `control-service`, `admin_service_code` | 🔴 **CRITICAL MISMATCH:** Code queries `Key={"email", "timestamp"}` and GSI `tenantId-index`; TF only has `PK=alertId` |
| `cg_predictions` | ⚠️ `PK=email` | `email` (`advisor_engine_lambda`), `recordId` (`prediction_engine_code`, `usage_service_lambda`) | — | — | `advisor_engine_lambda`, `prediction_engine_code`, `usage_service_lambda` | 🔴 **CRITICAL MISMATCH:** `prediction_engine_code` & `usage_service_lambda` key on `recordId`, while TF & `advisor_engine_lambda` key on `email` |
| `cg_billing_history` | ⚠️ `PK=email` | `recordId` | — | — | `billing_service_lambda` (L304, 332) | 🔴 **CRITICAL MISMATCH:** Code uses `Key={'recordId': user_email}`; TF has `PK=email` |
| `cg_sessions` | ❌ **MISSING** | `sessionId` (and full `scan()` filtering `userId`) | — | — | `auth_service_code` | 🔴 Missing from TF (TF has `cg_device_sessions` instead) |
| `cg_otps` | ❌ **MISSING** | `email` | — | — | `auth_service_code` | 🔴 Missing from TF |
| `cg_free_tier_tracking` | ❌ **MISSING** | `tenantId` | `sk` (`{service}#{date}`) | — | `billing_service_lambda` | 🔴 Missing from TF |
| `cg_audit_trail` | ❌ **MISSING** | `tenantId` | `timestamp` (implied by `ScanIndexForward=False`) | — | `audit_service_code` | 🔴 Missing from TF (TF has `cg_audit_logs` with `PK=userId`) |
| `cg_attack_paths` | ❌ **MISSING** | `tenantId` | `pathId` (inferred) | — | `attack_path_service_code` | 🔴 Missing from TF |
| `cg_compliance_controls` | ❌ **MISSING** | `tenantId` | `controlId` (inferred) | — | `compliance_service_code` | 🔴 Missing from TF |
| `cg_security_timeline` | ❌ **MISSING** | `tenantId` | `timestamp` | — | `security_timeline_service_code`, `security_service_lambda` | 🔴 Missing from TF |
| `cg_notification_channels` | ❌ **MISSING** | `tenantId` | `channelId` | — | `notification-service` | 🔴 Missing from TF |
| `cg_resource_metadata` | ❌ **MISSING** | `resourceId` (or scan) | — | — | `discovery_service.py`, `prediction_engine_code`, `usage_service_lambda` | 🔴 Missing from TF |
| `cg_encryption_metadata` | ❌ **MISSING** | `tenantId` | — | — | `encryption_utils.py` | 🔴 Missing from TF |
| `cg_advisor_findings` | ❌ **MISSING** | `findingId` | — | — | `universal_advisor_service.py` | 🔴 Missing from TF |
| `CloudGuardian`, `cg_skill_profiles`, `cg_career_profiles` | ✅ In TF (`id`, `userId`, `userId`) | `userId` (`skill_table`/`career_table` in `archive/*`) | — | — | `archive/skill_analysis_lambda`, `archive/career_intelligence_lambda`, `archive/course_recommendation_lambda` | ⚠️ Active services archived; `CloudGuardian` unused |

---

## 3. Backend Services (`services/`) Pin-to-Pin Inventory

### 3A. 18 Lambda Service Folders

| Folder | Entry & Handler | Routes / Actions Handled | External Python Packages | Direct `boto3` Client/Resource (Needs `endpoint_url`?) | Current Status |
|---|---|---|---|---|---|
| `services/auth_service_code` | `lambda_function.py` (`lambda_handler`) | `POST /signup`, `/send-otp`, `/verify-otp`, `/forgot-password`, `/reset-password`, `/login`, `/login-mfa`, `/refresh`, `/revoke-session`, `/revoke-all-sessions`, `/invite`, `/accept-invite`, `/transfer-ownership`, `/accept-recovery`, `/mfa-setup`, `/mfa-verify`, `/mfa-disable`; `GET /admin/sessions`, `/sessions`, `/sessions/export`, `/invite`, `/team`; `GET/POST/DELETE /api-keys`; `DELETE /invite` | `boto3`, `bcrypt`, `jwt` (PyJWT), `pyotp` (+ `rbac_utils`) | **Yes** — `boto3.resource("dynamodb")`, `boto3.client("ses")`, `boto3.client("lambda")` | **Needs AWS decoupling** (hardcoded `JWT_SECRET`, SES sender, `localhost:3000`, `cg-audit-service` invoke, missing `rbac_utils.py` inside folder) |
| `services/admin_service_code` | `lambda_function.py` (`lambda_handler`) | `POST /recover-account`, `GET /admin` | `boto3` (+ bundled `jwt`, `pyotp`, `rbac_utils.py`) | **Yes** — `boto3.resource('dynamodb')`, `boto3.client('ses', region_name='us-east-1')` | **Needs AWS decoupling** (hardcoded SES email & `localhost:3000`) |
| `services/advisor_engine_lambda` | `lambda_function.py` (`lambda_handler`) | `GET` (reads `cg_predictions` by `email`) | `boto3` (+ `rbac_utils`) | **Yes** — `boto3.resource('dynamodb')` | **Partial / Needs decoupling** (reads old `cg_predictions`; does NOT serve 5-pillar `/advise` findings) |
| `services/alert_service_lambda` | `lambda_function.py` (`lambda_handler`) | `GET /alerts`, `POST /alerts` (ingest or scan GuardDuty/SecurityHub), `PUT /alerts`, `DELETE /alerts` | `boto3` (+ `rbac_utils`) | **Yes** — `dynamodb`, `sts`, `guardduty`, `securityhub`, `lambda` | **Needs AWS decoupling & schema fix** (hardcoded `tenantId-index` + `email`/`timestamp` PK/SK; invokes `notification-service`) |
| `services/attack_path_service_code` | `lambda_function.py` (`lambda_handler`) | `GET` (queries `cg_attack_paths` by `tenantId`, generates 4 fallback paths if empty) | `boto3` (+ bundled `rbac_utils.py`) | **Yes** — `boto3.resource('dynamodb')` | **Working (with hardcoded fallbacks)** — needs `endpoint_url` & TF table |
| `services/audit_service_code` | `lambda_function.py` (`lambda_handler`) | `GET /audit`, `POST /audit`, `PUT/DELETE/PATCH` → `405 Immutable` | `boto3` (+ bundled `rbac_utils.py`) | **Yes** — `boto3.resource('dynamodb')` | **Needs schema fix** (queries missing `cg_audit_trail` by `tenantId`; async invoke from auth fails API shape) |
| `services/aws_connection_service_lambda` | `lambda_function.py` (`lambda_handler`) | `GET /connections`, `POST /connections` (STS `assume_role`), `DELETE /connections/{accountId}` | `boto3` (+ `rbac_utils`) | **Yes** — `dynamodb` (`us-east-1`), `sts` (`us-east-1`) | **Needs AWS decoupling** (missing `rbac_utils.py` inside folder; hardcodes `us-east-1`) |
| `services/billing_service_lambda` | `lambda_function.py` (`lambda_handler`) | `GET /billing`, `GET /free-tier` | `boto3` (+ `rbac_utils`) | **Yes** — `dynamodb`, `ce` (Cost Explorer), `cloudwatch` | **Needs AWS decoupling & schema fix** (`cg_billing_history` `recordId` PK mismatch, hardcoded email & `cg_alerts` key) |
| `services/compliance_service_code` | `lambda_function.py` (`lambda_handler`) | `GET` (queries `cg_compliance_controls` by `tenantId`, generates CIS/SOC2/WELL_ARCHITECTED/ISO27001 fallback) | `boto3` (+ bundled `rbac_utils.py`) | **Yes** — `boto3.resource('dynamodb')` | **Working (with hardcoded fallbacks)** — needs `endpoint_url` & TF table |
| `services/control-service` | `lambda_function.py` (`lambda_handler`) | `POST /stop` (stops EC2, logs to `cg_alerts`, publishes SNS) | `boto3` | **Yes** — `ec2`, `sns`, `dynamodb` | **Needs AWS decoupling** (no RBAC decorator, hardcoded `INSTANCE_ID`, dead `SNS_TOPIC` ARN, hardcoded email & fallback tenant UUID) |
| `services/device_trust_service_lambda` | `lambda_function.py` (`lambda_handler`) | `GET /device-trust` | `boto3` (+ `rbac_utils`) | **Yes** — `boto3.resource('dynamodb')` | **Partial / Needs decoupling** (scans empty `cg_device_sessions` instead of `cg_sessions`, hardcoded default email) |
| `services/notification-service` | `lambda_function.py` (`lambda_handler`) | `POST /internal/notify`, `GET/POST/DELETE /notifications` | `boto3` (+ bundled `rbac_utils.py`) | **Yes** — `boto3.resource("dynamodb")` | **Needs AWS decoupling** (webhook/SES/Slack dispatch & `cg_notification_channels` missing in TF) |
| `services/prediction_engine_code` | `lambda_function.py` (`lambda_handler`) | Scheduled/on-demand temporal + CloudWatch prediction writer (`cg_predictions`) | `boto3` (+ `rbac_utils`) | **Yes** — `cloudwatch` (`us-east-1`), `dynamodb` (`us-east-1`) | **Needs AWS decoupling & schema fix** (hardcoded `govindurai1981@gmail.com` & `ACCOUNT_442255790179`, `recordId` PK mismatch; no `scikit-learn` imported) |
| `services/rbac_service_lambda` | `lambda_function.py` (`lambda_handler`) | `GET /team` | `boto3` (+ `rbac_utils`) | **Yes** — `boto3.resource('dynamodb')` | **Partial** (overlaps with `auth_service_code` `GET /team`; missing `rbac_utils.py` in folder) |
| `services/security_service_lambda` | `lambda_function.py` (`lambda_handler`) | `GET /security` (scans IAM, EC2, S3, Secrets Manager; emits EventBridge event on recurring findings) | `boto3` (+ bundled `rbac_utils.py`) | **Yes** — `sts`, `dynamodb`, `events`, `iam`, `ec2`, `s3`, `secretsmanager` | **Needs AWS decoupling** (no route split for `/security/posture`; needs `endpoint_url`) |
| `services/security_timeline_service_code` | `lambda_function.py` (`lambda_handler`) | `GET` (queries `cg_security_timeline` by `tenantId`, generates 5 fallback events if empty) | `boto3` (+ bundled `rbac_utils.py`) | **Yes** — `boto3.resource('dynamodb')` | **Working (with hardcoded fallbacks)** — needs `endpoint_url` & TF table |
| `services/settings-service` | `lambda_function.py` (`lambda_handler`) | `GET /settings`, `POST /settings` | `boto3`, `jwt` (PyJWT) | **Yes** — `boto3.resource("dynamodb")` | **Needs refactor** (hardcoded `JWT_SECRET`; `put_item` overwrites `role_arn`/`instance_id`) |
| `services/usage_service_lambda` | `lambda_function.py` (`lambda_handler`) | `GET /status`, `GET /dashboard-summary` | `boto3` (+ `rbac_utils`) | **Yes** — `cloudwatch`, `ec2`, `dynamodb`, `sts` | **Needs AWS decoupling & schema fix** (hardcoded `DEFAULT_INSTANCE_ID`, reads `cg_predictions` with wrong `recordId` key) |

### 3B. 8 Shared Python Modules in `services/`

| File | Purpose & Key Functions | Imports | Direct `boto3` Usage | Current Status |
|---|---|---|---|---|
| `services/rbac_utils.py` | `decode_jwt_token`, `check_and_increment_quota`, `decrement_quota`, `require_min_role`, `require_role`, `require_tenant_match`, `filter_items_by_tenant` | `boto3`, `jwt` (lazy inside `decode_jwt_token` with base64 fallback!) | **Yes** — `boto3.resource('dynamodb', region_name='us-east-1')` at module import | **Needs decoupling** (`JWT_SECRET`, `us-east-1`, module-level DynamoDB init without `endpoint_url`) |
| `services/encryption_utils.py` | `get_tenant_encryption_metadata`, `encrypt_field`, `decrypt_field` | `boto3`, stdlib (`hmac`, `hashlib`, `base64`) | **Yes** — `dynamodb` & `kms` (`us-east-1`) | **Needs decoupling** (static `DEFAULT_ENVELOPE_KEY`, `us-east-1`, `cg_encryption_metadata` missing in TF) |
| `services/discovery_service.py` | `discover_aws_resources`, `write_inventory_to_dynamodb` (no `lambda_handler`) | `boto3`, `verification_envelope` | **Yes** — `ec2`, `lambda`, `s3`, `iam`, `dynamodb`, `rds` | **Library only** — needs `lambda_handler` if `/discovery` route is live |
| `services/polling_scheduler.py` | `create_eventbridge_polling_rule`, `run_scheduled_discovery_poll` (no `lambda_handler`) | `boto3`, `discovery_service`, `metadata_enricher`, `verification_envelope` | **Yes** — `events` (`us-east-1`) | **Library only** — hardcodes `442255790179` & `us-east-1` |
| `services/universal_advisor_service.py` | 5-Pillar rule catalog + `analyze_resource_for_findings`, `deduplicate_and_persist_findings`, `generate_advisor_findings` (no `lambda_handler`) | `boto3`, `verification_envelope` | **Yes** — `dynamodb` (`us-east-1`, `cg_advisor_findings`) | **Library only** — needs `lambda_handler` wired to `/advise` |
| `services/metadata_enricher.py` | `enrich_resource_metadata`, `enrich_inventory_batch` | `verification_envelope` | No | **Working library** (default `account_id="442255790179"`) |
| `services/verification_envelope.py` | `wrap_verified_data`, `wrap_error_data`, `wrap_ai_prediction`, `is_envelope_valid` | Stdlib only | No | **Working library** |
| `services/verification_middleware.py` | `verify_provenance_envelope` decorator, `perform_premerge_fallback_audit` | `verification_envelope` | No | **Working library** (unused in `services/`) |

---

## 4. Frontend (`src/`) Pin-to-Pin Inventory

| File | Routes / Endpoints Called | Auth Token Handling | Hardcoded / Broken Assumptions |
|---|---|---|---|
| `src/config/api.js` | Exports `API_BASE`, `IS_DEMO_MODE`, `DEFAULT_ACCOUNT_ID` | Reads `localStorage.getItem("cg_demo_mode")` | Safe env-driven config |
| `src/mocks/demoInterceptor.js` | Intercepts all endpoints when `IS_DEMO_MODE === true` | Generates valid 3-part demo JWT (`buildDemoJwt`) | Demo fallback account IDs/fixtures inside mock payloads only |
| `src/App.js` | Intercepts `window.fetch`; fallback refresh calls `POST ${API_BASE}/refresh` | Reads `localStorage.getItem("token")`, `"refreshToken"`; `ProtectedRoute` checks truthiness of `"token"` only | `ProtectedRoute` does not validate JWT expiry client-side before rendering |
| `src/layouts/MainLayout.js` | `POST ${API_BASE}/revoke-session` | Reads `token`, `sessionId`, `cg_user`, `role`, `tenantId` from `localStorage` | Shows `Demo Mode` badge when `IS_DEMO_MODE`; `MainLayout_backup.js` is an unused duplicate |
| `src/pages/Login.js` | `POST ${API_BASE}/login`, `POST ${API_BASE}/login-mfa` | Stores `token`, `refreshToken`, `sessionId`, `email`, `role`, `tenantId`, `cg_user` in `localStorage` | Includes `One-Click Demo Login` |
| `src/pages/Signup.js` | `POST ${API_BASE}/send-otp`, `POST ${API_BASE}/verify-otp` | None (public) | None |
| `src/pages/ForgotPassword.js` | `POST ${API_BASE}/forgot-password`, `POST ${API_BASE}/reset-password` | None (public) | None |
| `src/pages/AcceptInvite.js` | `GET ${API_BASE}/invite?token=...`, `POST ${API_BASE}/accept-invite?token=...` | None (public) | None |
| `src/pages/Recover.js` | `POST ${API_BASE}/accept-recovery` | None (public) | None |
| `src/pages/Dashboard.js` | `GET ${API_BASE}/status?email=...`, `GET ${API_BASE}/billing?email=...`, `GET ${API_BASE}/dashboard-summary?email=...` | Reads `token` + `cg_user.email` | Polls every 5s; passes `email` query param; unpacks Lambda proxy `raw.body` |
| `src/components/AssetInventoryStrip.js` | `GET ${API_BASE}/discovery` | Reads `token` | Hardcoded title `AWS: 442255790179` (L138); **backend `/discovery` has no Lambda handler** |
| `src/components/AdvisorPillarDashboard.js` | `GET ${API_BASE}/advise?pillar=...` | Reads `token` | Hardcoded `442255790179` in `DEFAULT_ADVISOR_ENVELOPE` & header (L296); **backend `advisor_engine_lambda` does not serve 5-pillar findings** |
| `src/pages/Security.js` | `GET ${API_BASE}/security/posture`, `GET ${API_BASE}/compliance`, `GET ${API_BASE}/security/attack-paths`, `GET ${API_BASE}/audit` | Reads `token` (redirects to `/login` instead of `/` if missing!) | **Bug:** redirects to `/login` on L18 (no `/login` route exists; login is `/`); `/security/posture` not routed separately in backend |
| `src/pages/Alerts.js` | `GET ${API_BASE}/alerts?email=...&scope=...`, `PUT ${API_BASE}/alerts`, `DELETE ${API_BASE}/alerts?email=...&timestamp=...` | Reads `token` + `cg_user.email` | Expects `email` + `timestamp` composite key for `PUT`/`DELETE` |
| `src/pages/Sessions.js` | `GET ${API_BASE}/sessions`, `GET ${API_BASE}/sessions/export`, `POST ${API_BASE}/revoke-session`, `POST ${API_BASE}/revoke-all-sessions` | Reads `token`, `cg_user.email`, `sessionId` | Unpacks `raw.body` or `raw` |
| `src/pages/AuditTrail.js` | `GET ${API_BASE}/security?email=...`, `GET ${API_BASE}/device-trust?email=...`, `GET ${API_BASE}/audit?email=...`, `GET ${API_BASE}/audit?email=...&export=true&format=...` | Reads `token` + `cg_user.email` | Backend `audit_service_code` does not support `?export=true&format=csv` blob export |
| `src/pages/Approvals.js` | `GET ${API_BASE}/approvals`, `POST ${API_BASE}/approvals/${id}/${action}` | Reads `token` + calls `atob(token.split('.')[1])` | **No `/approvals` backend service exists in `services/`** |
| `src/pages/ApiKeys.js` | `GET/POST ${API_BASE}/api-keys`, `DELETE ${API_BASE}/api-keys?keyId=...` | Reads `token` | Matches `auth_service_code` |
| `src/pages/Admin.js` | `GET ${API_BASE}/admin`, `GET ${API_BASE}/admin/sessions`, `POST ${API_BASE}/recover-account` | Reads `token` + `cg_user` | **L149 hardcodes `http://localhost:3000/recover?token=...`**; expects `recent_alerts` while backend returns `latest_alert` |
| `src/pages/Profile.js` | `GET ${API_BASE}/skills?userId=...`, `GET ${API_BASE}/career?userId=...`, `GET ${API_BASE}/roadmap` | Reads `token` + `cg_user.email` | **All 3 backend Lambdas were moved to `archive/`** |
| `src/pages/Settings.js` | `GET/POST ${API_BASE}/settings`, `POST ${API_BASE}/stop`, `GET ${API_BASE}/team`, `POST/DELETE ${API_BASE}/invite`, `POST ${API_BASE}/emergency/action`, `POST ${API_BASE}/transfer-ownership`, `POST ${API_BASE}/mfa-setup`, `/mfa-disable`, `/mfa-verify`, `GET/POST/DELETE ${API_BASE}/connections`, `POST ${API_BASE}/security/scan`, `GET ${API_BASE}/security/scan/${jobId}` | Reads `token`, `cg_user`, `tenantId`, `email` | Hardcodes `442255790179` (L973, 1080); **`/emergency/action` & `/security/scan` have no backend services** |
| `src/components/GovernanceSettings.js` | `GET/POST ${API_BASE}/governance`, `GET ${API_BASE}/governance/history`, `POST ${API_BASE}/governance/rollback` | Reads `token` | **No `/governance` backend service exists in `services/`** |
| `src/components/NotificationChannels.js` | `GET/POST ${API_BASE}/governance`, `GET ${API_BASE}/governance/history`, `GET/POST/DELETE ${API_BASE}/notifications` | Reads `token` | Depends on missing `/governance` backend for global preferences |

---

## 5. Current DevOps Files (`infra/main.tf`, `Dockerfile`, `docker-compose.yml`, `.github/workflows/deploy.yml`)

| File | Current Contents | Missing / Broken |
|---|---|---|
| `infra/main.tf` (271 lines) | Defines `aws` provider (`us-east-1`), 15 DynamoDB tables (`PAY_PER_REQUEST`), 1 SNS topic (`cg_security_alerts`), 1 EventBridge cron rule (`cg_hourly_automation`), 1 IAM role (`cg_lambda_terraform_role`), 1 HTTP API Gateway (`cloud-guardian-api`), 2 Lambdas (`cg-security-service`, `rbac-service`), and 1 route (`GET /security`). | **11 tables missing** (`cg_sessions`, `cg_otps`, `cg_free_tier_tracking`, `cg_audit_trail`, `cg_attack_paths`, `cg_compliance_controls`, `cg_security_timeline`, `cg_notification_channels`, `cg_resource_metadata`, `cg_encryption_metadata`, `cg_advisor_findings`). **3 table schemas wrong** (`cg_alerts`, `cg_predictions`, `cg_billing_history`). **16+ Lambdas & all API routes missing**. Lambda `filename` points to deleted `../security_service.zip` & `../auth_service.zip`. IAM role has **zero attached policies** (`Administrator`/DynamoDB/STS/SES permissions missing). No CORS config on `aws_apigatewayv2_api`. |
| `Dockerfile` (25 lines) | 2-stage build: `node:18-alpine` (`npm install`, `npm run build`) → `nginx:alpine` serving `/app/build` on port `80`. | **Missing Nginx SPA `try_files $uri /index.html` config** (commented out `nginx.conf` on L16) so direct routes like `/dashboard` will 404 in Docker Nginx! Uses `npm install` instead of `npm ci`. No backend service containers or `REACT_APP_API_BASE` `ARG`. |
| `docker-compose.yml` (11 lines) | Single `frontend` service building `Dockerfile` and mapping `8080:80`. | Frontend-only. **No local Floci/LocalStack, DynamoDB Local, or backend API gateway/Lambda container stack** defined. |
| `.github/workflows/deploy.yml` (32 lines) | Triggers on `push`/`pull_request` to `main`; runs `npm ci` and `npm run build` on `ubuntu-latest` (Node 18). | **Build-only check.** No tests (`npm test` commented out, no `test_d2_isolation_suite.py` step), no Python linting, no Terraform/Lambda/EC2/Vercel deploy step (no old EC2 SSH deploy either). |

---

## 6. Cross-File Conflicts & Broken Imports

1. **Missing `rbac_utils.py` inside 9 service folders (`services/` move side-effect):**
   - `advisor_engine_lambda`, `alert_service_lambda`, `auth_service_code`, `aws_connection_service_lambda`, `billing_service_lambda`, `device_trust_service_lambda`, `prediction_engine_code`, `rbac_service_lambda`, and `usage_service_lambda` all execute `from rbac_utils import ...`, but do **not** contain `rbac_utils.py` inside their subfolder (it sits at `services/rbac_utils.py`). Meanwhile, 7 other service folders carry duplicate identical copies of `rbac_utils.py`.
2. **Missing third-party Python dependencies (`PyJWT`, `bcrypt`, `pyotp`) & no `requirements.txt`:**
   - `services/auth_service_code/lambda_function.py` imports `bcrypt`, `jwt`, and `pyotp`; `services/settings-service/lambda_function.py` and all `rbac_utils.py` copies import `jwt`. Pre-bundled wheels were moved to `archive/legacy_scripts/lambda_deps/` (which lacks `bcrypt` anyway), and zero `requirements.txt` files exist in `services/`.
3. **Relative import assumptions for shared `services/*.py` libraries:**
   - `services/verification_middleware.py` L12 uses bare `from verification_envelope import ...` without `sys.path` adjustment (fails unless `services/` is on `PYTHONPATH`).
4. **Frontend endpoints with NO backend implementation in `services/`:**
   - `GET/POST /approvals`, `POST /approvals/{id}/{action}` (`Approvals.js`) — completely missing.
   - `GET/POST /governance`, `GET /governance/history`, `POST /governance/rollback` (`GovernanceSettings.js`, `NotificationChannels.js`) — completely missing.
   - `POST /security/scan`, `GET /security/scan/{jobId}`, `POST /emergency/action` (`Settings.js`) — completely missing.
   - `GET /advise` (`AdvisorPillarDashboard.js`) — `advisor_engine_lambda` only reads `cg_predictions`, not `universal_advisor_service.py` (`cg_advisor_findings`).
   - `GET /discovery` (`AssetInventoryStrip.js`) — `discovery_service.py` has no `lambda_handler`.
   - `GET /skills`, `GET /career`, `GET /roadmap` (`Profile.js`) — backend Lambdas live in `archive/`.
5. **Broken redirect in `src/pages/Security.js`:**
   - Line 18 calls `navigate('/login')` when token is missing, but `src/App.js` maps Login to `/` and redirects unknown paths (`*`) to `/`.
6. **Async event contract mismatch (`auth_service_code` → `audit_service_code`):**
   - `auth_service_code` L309 asynchronously invokes `cg-audit-service` with `{"userId", "action", "result", "timestamp"}`, while `audit_service_code/lambda_function.py` expects an API Gateway proxy event (`httpMethod`, `requestContext.authorizer`, `body`) and writes to `cg_audit_trail` instead of `cg_audit_logs`.
7. **DynamoDB schema conflicts blocking live execution:**
   - `cg_alerts` (`alertId` in TF vs `email`+`timestamp`+`tenantId-index` in code), `cg_predictions` (`email` in TF/`advisor_engine_lambda` vs `recordId` in `prediction_engine_code`/`usage_service_lambda`), `cg_billing_history` (`email` in TF vs `recordId` in `billing_service_lambda`), `cg_sessions` vs `cg_device_sessions`, and `settings-service` `put_item` clobbering `role_arn`/`instance_id`.
