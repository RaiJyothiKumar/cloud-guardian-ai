# Cloud Guardian UI — Local Workspace Audit Report

> **Audit Date:** 2026-11-27  
> **Auditor:** Antigravity (Read-only, no AWS calls, no file modifications)  
> **Assumption:** Previous AWS account is completely gone. All live API endpoints / ARNs are dead.

---

## 1. Workspace & Git Health

### 1.1 Top-Level Directory Tree (abbreviated — excludes `node_modules`, `.git`, `__pycache__`, `build`)

```
cloud-guardian-ui/
├── .agents/                        # Antigravity agent skills
├── .claude/                        # Claude agent config
├── .github/workflows/deploy.yml    # CI/CD pipeline
├── terraform/main.tf               # Single Terraform file (all resources)
│
├── src/                            # React frontend source
│   ├── App.js                      # Router, global fetch interceptor
│   ├── index.js / index.css
│   ├── pages/                      # 11 page components
│   ├── layouts/                    # MainLayout
│   └── components/                 # Shared UI components
│
├── [Lambda / Service folders — 27 total]
│   ├── admin_service_code          # ⚠️ Duplicate group #1 (most complete — Aug 17)
│   ├── admin_service_lambda        # ⚠️ Duplicate group #1 (older — Jun 30)
│   ├── admin-service               # ⚠️ Duplicate group #1 (Aug 12 build artefact)
│   ├── audit_service_code          # ⚠️ Duplicate group #2 (most complete — Aug 19)
│   ├── audit_service_lambda        # ⚠️ Duplicate group #2 (older — Jun 22)
│   ├── notification_service_lambda # ⚠️ Duplicate group #3 (older)
│   ├── notification-service        # ⚠️ Duplicate group #3 (Aug 12)
│   ├── auth_service_code
│   ├── aws_connection_service_lambda
│   ├── billing_service_lambda
│   ├── usage_service_lambda
│   ├── security_service_lambda
│   ├── security_timeline_service_code
│   ├── compliance_service_code
│   ├── attack_path_service_code
│   ├── prediction_engine_code
│   ├── rbac_service_lambda
│   ├── device_trust_service_lambda
│   ├── alert_service_lambda
│   ├── advisor_engine_lambda
│   ├── skill_analysis_lambda
│   ├── career_intelligence_lambda
│   ├── course_recommendation_lambda
│   ├── control-service
│   ├── dashboard-service           # ⚠️ EMPTY (no files!)
│   └── settings-service
│
├── scripts/                        # 28 Python test/backfill/verify scripts (all require live AWS)
├── lambda_deps/                    # Shared Python deps (PyJWT, pyotp)
├── docs/
├── public/
│
├── [Root-level artefacts — NOT clean]
│   ├── *.zip (20+ deployment zips)
│   ├── *.txt (url.txt, token.txt, admin_url.txt etc.)
│   ├── *.json (test payloads, out.json, response*.json)
│   ├── *.ps1 (setup scripts)
│   ├── *.py (utility/test scripts at root level)
│   └── token.txt ⚠️ SENSITIVE — may contain a live JWT token
│
├── package.json
├── package-lock.json
├── terraform/main.tf
├── deploy_lambdas.py
├── LOCAL_AUDIT_REPORT.md           # This file
└── [many doc/plan/tracker files]
```

### 1.2 Git Status

| Property | Value |
|---|---|
| **Git repository** | ❌ **NOT a Git repository** — `fatal: not a git repository` |
| **Active branch** | N/A |
| **Remote URL** | N/A |
| **`.gitignore` present** | ✅ Yes (standard CRA `.gitignore`) |
| **`.env` files tracked/untracked** | No `.env` file exists at all |
| **`.zip` files at root** | ✅ 20+ `.zip` deployment artefacts sitting in root — not ignored |
| **`token.txt` at root** | ⚠️ **Present and untracked/unignored** — may contain a real JWT |
| **`response*.json`, `out.json`** | ⚠️ Test output files with potential live API responses at root |

> [!CAUTION]
> This workspace has **no Git repository**. The `.gitignore` is present but meaningless without a repo. `token.txt` and `*.zip` deployment artefacts are sitting unprotected at the root.

---

## 2. Frontend & UI Inventory

### 2.1 Framework & Build

| Property | Value |
|---|---|
| **Framework** | React 19.2.5 (Create React App, `react-scripts` 5.0.1) |
| **Package manager** | npm (uses `package-lock.json`) |
| **Router** | react-router-dom v7.14.1 |
| **UI / Animation** | framer-motion v12, lucide-react v1.16, recharts v3.8 |
| **Auth** | Custom JWT (jsonwebtoken v9), pyotp-based TOTP MFA |
| **QR Code** | qrcode.react v4 |
| **Testing** | @testing-library/react v16 (no test files actually authored) |
| **Entry point** | `src/index.js` → `src/App.js` |
| **Build output** | `build/` (present, last built Aug 27 2026) |

### 2.2 Pages & Routes

| Route | Component | Auth |
|---|---|---|
| `/` | `Login.js` | Public |
| `/signup` | `Signup.js` | Public |
| `/forgot-password` | `ForgotPassword.js` | Public |
| `/accept-invite` | `AcceptInvite.js` | Public |
| `/recover` | `Recover.js` | Public |
| `/dashboard` | `Dashboard.js` | 🔒 Protected |
| `/settings` | `Settings.js` | 🔒 Protected |
| `/alerts` | `Alerts.js` | 🔒 Protected |
| `/admin` | `Admin.js` | 🔒 Protected |
| `/sessions` | `Sessions.js` | 🔒 Protected |
| `/profile` | `Profile.js` | 🔒 Protected |
| `/audit` | `AuditTrail.js` | 🔒 Protected |
| `/api-keys` | `ApiKeys.js` | 🔒 Protected |
| `/security` | `Security.js` | 🔒 Protected |
| `/approvals` | `Approvals.js` | 🔒 Protected |

### 2.3 Hardcoded API Endpoints & AWS URLs

> [!CAUTION]
> **Every single API call in the frontend is hardcoded to a dead API Gateway endpoint.** No `.env` file or environment variable is used anywhere in the frontend.

| File | Hardcoded URL |
|---|---|
| `src/App.js` | `https://zbh7jvxzl8.execute-api.us-east-1.amazonaws.com/prod/refresh` |
| `src/App.js` | Fallback Account ID hardcoded: `"093796421952"` |
| `src/pages/Login.js` | `.../prod/login` |
| `src/pages/Login.js` | `.../prod/login-mfa` |
| `src/pages/Sessions.js` | `.../prod/sessions?email=...` (with real test email addresses) |
| `src/pages/Sessions.js` | `.../prod/revoke-session` |
| `src/pages/Sessions.js` | `.../prod/revoke-all-sessions` |
| `src/pages/Dashboard.js` | `.../prod/dashboard-summary?email=...` |
| `src/pages/Dashboard.js` | `.../prod/status?email=...` |
| `src/pages/Dashboard.js` | `.../prod/billing?email=...` |
| `src/pages/Recover.js` | `.../prod/accept-recovery` |
| Multiple pages | `const API = "https://zbh7jvxzl8.execute-api.us-east-1.amazonaws.com/prod"` |
| Multiple pages | `const API_BASE = 'https://zbh7jvxzl8.execute-api.us-east-1.amazonaws.com/prod'` |
| `src/pages/ForgotPassword.js` | `.../prod/forgot-password`, `.../prod/send-otp`, `.../prod/verify-otp`, `.../prod/reset-password` |

**Base API Gateway ID:** `zbh7jvxzl8` (us-east-1) — **DEAD**

> [!NOTE]
> `App.js` does include a local mock interceptor for `/connections` endpoints that bypasses the fetch to localStorage. This is the **only** locally-functional API path.

---

## 3. Backend Services & Duplicate Resolution

### 3.1 Complete Lambda/Service Inventory

| Folder | Entry File | Runtime | In `deploy_lambdas.py` | Last Modified |
|---|---|---|---|---|
| `auth_service_code` | `lambda_function.py` | Python 3.12 | ✅ Yes (`auth-service`) | Aug 14 2026 |
| `usage_service_lambda` | `lambda_function.py` | Python 3.12 | ✅ Yes (`usage-service`) | Jun 30 2026 |
| `prediction_engine_code` | `lambda_function.py` | Python 3.12 | ✅ Yes (`prediction-engine`) | Aug 5 2026 |
| `billing_service_lambda` | `lambda_function.py` | Python 3.12 | ✅ Yes (`billing-service`) | Jun 22 2026 |
| `skill_analysis_lambda` | `lambda_function.py` | Python 3.12 | ✅ Yes (`skill-analysis-service`) | Jun 22 2026 |
| `career_intelligence_lambda` | `lambda_function.py` | Python 3.12 | ✅ Yes (`career-intelligence-engine`) | Jun 22 2026 |
| `course_recommendation_lambda` | `lambda_function.py` | Python 3.12 | ✅ Yes (`course-recommendation-engine`) | Jun 22 2026 |
| `security_service_lambda` | `lambda_function.py` | Python 3.12 | ✅ Yes (`security-service`) | Aug 18 2026 |
| `device_trust_service_lambda` | `lambda_function.py` | Python 3.12 | ✅ Yes (`device-trust-service`) | Jun 22 2026 |
| `alert_service_lambda` | `lambda_function.py` | Python 3.12 | ✅ Yes (`alert-service`) | Jun 30 2026 |
| `aws_connection_service_lambda` | `lambda_function.py` | Python 3.12 | ✅ Yes (`aws-connection-service`) | Jul 23 2026 |
| `notification_service_lambda` | `lambda_function.py` | Python 3.12 | ✅ Yes (`notification-service`) | Aug 7 2026 |
| `rbac_service_lambda` | `lambda_function.py` | Python 3.12 | ❌ No | Jul 7 2026 |
| `advisor_engine_lambda` | `lambda_function.py` | Python 3.12 | ❌ No | Jun 22 2026 |
| `compliance_service_code` | `lambda_function.py` | Python 3.12 | ❌ No | Aug 18 2026 |
| `attack_path_service_code` | `lambda_function.py` | Python 3.12 | ❌ No | Aug 19 2026 |
| `security_timeline_service_code` | `lambda_function.py` | Python 3.12 | ❌ No | Aug 19 2026 |
| `control-service` | `lambda_function.py` | Python 3.12 | ❌ No | Aug 12 2026 |
| `settings-service` | `lambda_function.py` | Python 3.12 | ❌ No | Aug 12 2026 |
| `notification-service` | `lambda_function.py` | Python 3.12 | ❌ No | Aug 12 2026 |
| `dashboard-service` | ⚠️ **EMPTY — no files** | N/A | ❌ No | Aug 13 2026 |

### 3.2 Duplicate Folder Resolution

#### Group 1 — Admin Service (3 copies)

| Folder | Last Modified | Contents | Verdict |
|---|---|---|---|
| `admin_service_code` | **Aug 17 2026** | `lambda_function.py` + `rbac_utils.py` + bundled `jwt`/`pyotp` | ✅ **CANONICAL — most complete** |
| `admin-service` | Aug 12 2026 | `lambda_function.py` + `rbac_utils.py` + bundled deps | Intermediate build artefact |
| `admin_service_lambda` | Jun 30 2026 | `lambda_function.py` only | ❌ **Dead/old — no deps bundled** |

#### Group 2 — Audit Service (2 copies)

| Folder | Last Modified | Contents | Verdict |
|---|---|---|---|
| `audit_service_code` | **Aug 19 2026** | `lambda_function.py` + `rbac_utils.py` | ✅ **CANONICAL** |
| `audit_service_lambda` | Jun 22 2026 | `lambda_function.py` only | ❌ **Dead/old** |

#### Group 3 — Notification Service (2 copies)

| Folder | Last Modified | Contents | Verdict |
|---|---|---|---|
| `notification-service` | **Aug 12 2026** | `lambda_function.py` + `rbac_utils.py` | ✅ **CANONICAL** |
| `notification_service_lambda` | Aug 7 2026 | `lambda_function.py` only | ❌ **Near-duplicate, older** |

> [!WARNING]
> `deploy_lambdas.py` references `admin_service_lambda/lambda_function.py` — the **old dead copy**. It does NOT reference the canonical `admin_service_code`. Same mismatch for `audit_service_lambda` vs `audit_service_code`.

---

## 4. Infrastructure as Code (Terraform) vs. Reality

### 4.1 IaC Coverage Table

| Service | Terraform (`main.tf`) | `deploy_lambdas.py` | `.github/workflows/deploy.yml` | Missing from IaC? |
|---|---|---|---|---|
| `auth-service` | ❌ No Lambda defined | ✅ Yes | ❌ Not deployed | ⚠️ Lambda missing from TF |
| `usage-service` | ❌ No | ✅ Yes | ❌ | ⚠️ |
| `prediction-engine` | ❌ No | ✅ Yes | ❌ | ⚠️ |
| `billing-service` | ❌ No | ✅ Yes | ❌ | ⚠️ |
| `skill-analysis-service` | ❌ No | ✅ Yes | ❌ | ⚠️ |
| `career-intelligence-engine` | ❌ No | ✅ Yes | ❌ | ⚠️ |
| `course-recommendation-engine` | ❌ No | ✅ Yes | ❌ | ⚠️ |
| `security-service` | ✅ Partial (no zip path) | ✅ Yes | ❌ | ⚠️ Partial — references wrong zip |
| `device-trust-service` | ❌ No | ✅ Yes | ❌ | ⚠️ |
| `alert-service` | ❌ No | ✅ Yes | ❌ | ⚠️ |
| `aws-connection-service` | ❌ No | ✅ Yes | ❌ | ⚠️ |
| `notification-service` | ❌ No | ✅ Yes | ❌ | ⚠️ |
| `admin-service` | ❌ No | ✅ Yes | ❌ | ⚠️ |
| `rbac-service` | ✅ Partial (rbac_service) | ❌ No | ❌ | ⚠️ Points to wrong zip |
| `compliance_service_code` | ❌ No | ❌ No | ❌ | ❌ **Completely missing** |
| `attack_path_service_code` | ❌ No | ❌ No | ❌ | ❌ **Completely missing** |
| `security_timeline_service_code` | ❌ No | ❌ No | ❌ | ❌ **Completely missing** |
| `control-service` | ❌ No | ❌ No | ❌ | ❌ **Completely missing** |
| `settings-service` | ❌ No | ❌ No | ❌ | ❌ **Completely missing** |
| `API Gateway` | ✅ Yes (`cloud-guardian-api`) | N/A | ❌ | Only 1 route defined (`GET /security`) |
| DynamoDB Tables (15) | ✅ Yes | N/A | N/A | ✅ Defined |
| SNS Topic | ✅ Yes | N/A | N/A | ✅ Defined |
| EventBridge Rule | ✅ Yes | N/A | N/A | ✅ Defined |
| IAM Role | ✅ Yes | N/A | N/A | ✅ Single shared role |

### 4.2 GitHub Actions Workflow (`deploy.yml`)

```yaml
# CI/CD Pipeline — triggered on push/PR to main
# Steps: checkout → setup Node 18 → npm ci → npm run build
# ⚠️ NO Lambda deployment, NO Terraform apply, NO AWS credentials configured
```

**Assessment:** The workflow is **frontend-only** (build check). No backend CI/CD pipeline exists.

### 4.3 Hardcoded AWS Account IDs, ARNs & Region Values

| Value | Location | Type |
|---|---|---|
| `442255790179` | `universal_advisor_service.py`, `alert_service_lambda/lambda_function.py`, `security_service_lambda/lambda_function.py` | Old AWS Account ID |
| `093796421952` | `src/App.js` (line: `accIdMatch[1] : "093796421952"`), `scripts/check_kms_keys.py` | Fallback Account ID |
| `arn:aws:sns:us-east-1:442255790179:cloud-alerts` | `alert_service_lambda/lambda_function.py` | Hardcoded dead SNS ARN |
| `arn:aws:kms:us-east-1:111122223333:key/simulated-enterprise-key` | `scripts/test_e1_kms_encryption.py` | Simulated KMS ARN |
| `us-east-1` | Everywhere — every `boto3.client(...)` call | Region hardcoded |
| `zbh7jvxzl8` | All frontend JS files | Old API Gateway ID (dead) |

---

## 5. Database, Storage & Event Schemas

### 5.1 DynamoDB Tables

All tables use `PAY_PER_REQUEST` billing. All defined in `terraform/main.tf` and referenced in Lambda code.

| Table Name | Hash Key | Range Key | GSI | Referenced In |
|---|---|---|---|---|
| `cg_tenants` | `tenantId` (S) | — | — | admin, auth service |
| `cg_invites` | `inviteToken` (S) | — | — | admin, auth service |
| `cg_tenant_members` | `tenantId` (S) | `userId` (S) | — | admin, rbac service |
| `cg_api_keys` | `keyId` (S) | — | `tenantIndex` (tenantId) | admin service |
| `cg_refresh_tokens` | `tokenId` (S) | — | — | auth service |
| `cg_organizations` | `orgId` (S) | — | — | admin service |
| `cg_audit_logs` | `userId` (S) | `timestamp` (S) | — | audit, prediction engine |
| `cg_device_sessions` | `sessionId` (S) | — | — | device trust, sessions |
| `cg_users` | `email` (S) | — | — | auth, admin, settings |
| `cg_settings` | `email` (S) | — | — | settings service |
| `cg_alerts` | `alertId` (S) | — | — | alert service |
| `CloudGuardian` | `id` (S) | — | — | legacy reference |
| `cg_predictions` | `email` (S) | — | — | prediction engine |
| `cg_billing_history` | `email` (S) | — | — | billing service |
| `cg_skill_profiles` | `userId` (S) | — | — | skill analysis |
| `cg_career_profiles` | `userId` (S) | — | — | career intelligence |
| `cg_rate_limits` | `tenantMinuteId` (S) | — | — | TTL: `expireAt` |
| `cg_aws_connections` | `tenantId` (S) | `accountId` (S) | — | aws-connection service |
| `cg_resource_metadata` | (inferred: `id`) | — | — | prediction engine, scripts |
| `cg_encryption_metadata` | (inferred) | — | — | scripts only (not in TF!) |
| `cg_advisor_findings` | (inferred) | — | — | advisor service (not in TF!) |
| `cg_security_timeline` | (inferred) | — | — | security_timeline_service |
| `cg_audit_trail` | (inferred) | — | — | Referenced (spelling variant of `cg_audit_logs`) |

> [!WARNING]
> `cg_encryption_metadata`, `cg_advisor_findings`, `cg_security_timeline`, and `cg_resource_metadata` are **referenced in code but NOT defined in `terraform/main.tf`**. They must be created manually.

### 5.2 S3 Buckets

No dedicated application S3 bucket is defined in Terraform. References to S3 in code are:
- **Advisor engine / Well-Architected scanner:** scans customer-connected AWS accounts for public S3 buckets (live AWS read operations)
- **Mocked examples:** `s3://web-assets`, `s3://customer-pii-data` (used in demo/test data only)
- **No application-owned S3 bucket** (e.g., for frontend hosting) is defined anywhere in IaC.

### 5.3 SQS Queues

No SQS queue is defined or referenced in Terraform. One mention of Dead-Letter Queue concept in advisor rule text only — **no SQS integration implemented**.

### 5.4 SNS Topics

| Topic Name | ARN | Defined In |
|---|---|---|
| `cg_security_alerts` | (Terraform-managed) | `terraform/main.tf` |
| `cloud-alerts` | `arn:aws:sns:us-east-1:442255790179:cloud-alerts` | Hardcoded in `alert_service_lambda/lambda_function.py` — **DEAD** |

### 5.5 EventBridge Rules

| Rule Name | Schedule | Target |
|---|---|---|
| `cg_hourly_automation` | `rate(1 hour)` | Targets `security_service` Lambda ARN (placeholder comment in TF) |
| Polling scheduler | Programmatic (via `polling_scheduler.py`) | Triggers `aws-connection-service` / discovery hourly |

---

## 6. AI / ML & Agentic Components

### 6.1 ML / Prediction Engine

| Component | Location | Status | Notes |
|---|---|---|---|
| **Temporal Working-Hour Profile** | `prediction_engine_code/lambda_function.py` | ✅ Implemented | Scans `cg_audit_logs`, computes peak/quiet hours from real data |
| **CPU-based Security Prediction** | `prediction_engine_code/lambda_function.py` | ✅ Implemented | Calls CloudWatch `GetMetricStatistics` for CPU %, generates text prediction |
| **AI Score** | `prediction_engine_code/lambda_function.py` | ✅ Implemented | Stored in `cg_predictions` DynamoDB |
| **5-Pillar Well-Architected Advisor** | `universal_advisor_service.py` | ✅ Implemented | Rule-based, not ML; inspects live AWS resources |
| **Asset Inventory / Resource Scan** | `scripts/execute_g1_universal_asset_inventory.py` | ✅ Implemented | Scans EC2, S3, IAM, Lambda, DynamoDB via boto3 |
| **Continuous Polling System** | `scripts/execute_g2_continuous_polling_system.py` | ✅ Implemented | EventBridge-based hourly trigger |
| **Metadata Enrichment** | `metadata_enricher.py`, `scripts/execute_g3_...py` | ✅ Implemented | Tags and enriches resource records |
| **Prediction source label** | Frontend `Dashboard.js`, `Sessions.js` | ✅ Rendered | Displays `AI_PREDICTION_ENGINE` badge on dashboard |

> [!NOTE]
> There is **no scikit-learn, TensorFlow, PyTorch, or any external ML library** used. All "AI prediction" is rule-based heuristic logic (CloudWatch CPU thresholds + temporal pattern matching). The labeling as "AI" is marketing language for deterministic rule engines.

### 6.2 LLM / Agentic Integrations

| Integration | Status | Notes |
|---|---|---|
| OpenAI / Anthropic / Bedrock | ❌ **Not implemented** | No imports or API calls found |
| LangChain / LlamaIndex | ❌ **Not implemented** | No references found |
| AWS SageMaker | ❌ **Not implemented** | No `boto3.client('sagemaker')` calls |
| Agentic workflows (`.agents/`) | ✅ Present | Antigravity agent skill definitions (backend/cloud/security/devops/ML engineering skills) — **these are AI-coding-assistant skills, not application runtime agents** |

### 6.3 `.agents/` Directory

Contains **Antigravity coding-assistant skill files** for the development team:
- `backend-engineer/SKILL.md`
- `cloud-architect/SKILL.md`
- `devops-engineer/SKILL.md`
- `security-engineer/SKILL.md`
- `machine-learning/SKILL.md`
- `senior-fullstack/SKILL.md` (with `code_quality_analyzer.py`, `project_scaffolder.py`)
- `gtm-technical-product-pricing/SKILL.md`
- `web-search/SKILL.md`

These are **developer tooling** (Antigravity agent skills), not application runtime components.

---

## 7. Missing Pieces & Local-Run Blockers

### 7.1 Frontend — Can It Run Locally?

**Yes, `npm start` will launch the UI**, but every backend-dependent feature will fail silently or show errors.

| Blocker | Severity | Detail |
|---|---|---|
| Dead API Gateway | 🔴 **CRITICAL** | `zbh7jvxzl8.execute-api.us-east-1.amazonaws.com` no longer exists. All auth (login, signup, MFA, forgot-password) fails with network error. |
| No `.env` configuration | 🔴 **CRITICAL** | No environment variable system. API URL is hardcoded in every page. Fixing requires editing 10+ files or refactoring to use `REACT_APP_API_BASE`. |
| No local backend / mock server | 🔴 **CRITICAL** | No `json-server`, `msw` (Mock Service Worker), or local Express mock API exists. |
| `token.txt` at root | 🟡 **Warning** | May contain a real expired JWT. Should be deleted. |
| `dashboard-service/` is empty | 🟡 **Warning** | The folder exists with a last-modified date but contains zero files. Any route that calls dashboard-service directly will 500. |
| Hardcoded account IDs in JS | 🟡 **Warning** | `"093796421952"` as fallback account ID in `App.js` could cause confusion. |

### 7.2 Backend Lambdas — Can They Run Locally?

**No.** None are set up for local invocation (no SAM, no Serverless Framework, no Docker).

| Blocker | Severity | Detail |
|---|---|---|
| All boto3 calls require live AWS creds | 🔴 **CRITICAL** | Every Lambda opens `boto3.resource('dynamodb')`, `boto3.client('cloudwatch')` etc. Without credentials or LocalStack, they crash at startup. |
| Hardcoded dead SNS ARN | 🔴 **CRITICAL** | `arn:aws:sns:us-east-1:442255790179:cloud-alerts` — old account gone. Any alert publish fails. |
| `deploy_lambdas.py` references wrong folders | 🔴 **CRITICAL** | References `admin_service_lambda` (dead) instead of `admin_service_code` (canonical). |
| DynamoDB tables not in Terraform | 🟠 **High** | `cg_encryption_metadata`, `cg_advisor_findings`, `cg_security_timeline`, `cg_resource_metadata` referenced in code but absent from `main.tf`. |
| Terraform has only 2 Lambda functions | 🟠 **High** | Only `cg-security-service` and `rbac-service` defined. 12+ other Lambdas have zero Terraform representation. |
| No local equivalent for EventBridge | 🟡 **Medium** | Polling scheduler won't fire without EventBridge. Manual invocation required. |
| `lambda_deps/` only ships jwt + pyotp | 🟡 **Medium** | Lambdas using `boto3`, `decimal`, `datetime` rely on the Lambda runtime having them. Locally they need a full Python venv. |

### 7.3 Scripts (`scripts/`) — Can They Run Locally?

**No.** All 28 scripts in `scripts/` call live AWS APIs (`boto3`). Without valid AWS credentials pointing to a rebuilt account, every script will fail with `NoCredentialsError` or `EndpointResolutionError`.

### 7.4 Summary of What Must Be Rebuilt to Run the Full Stack

1. **Re-provision AWS account** (or set up LocalStack):
   - Run `terraform apply` to create DynamoDB tables, SNS topic, EventBridge rule, IAM role, API Gateway
   - Add missing tables: `cg_encryption_metadata`, `cg_advisor_findings`, `cg_security_timeline`, `cg_resource_metadata`
2. **Fix `deploy_lambdas.py`**: Point `admin-service` to `admin_service_code`, `audit-service` to `audit_service_code`, add all missing Lambdas.
3. **Fix Lambda Terraform**: Add all 14 Lambda function resources and their API Gateway routes.
4. **Replace all hardcoded API URLs** in frontend with `process.env.REACT_APP_API_BASE` and create a `.env` file.
5. **Replace hardcoded account IDs** (`442255790179`, `093796421952`) with environment variables.
6. **Update dead SNS ARN** in `alert_service_lambda/lambda_function.py`.
7. **Create `dashboard-service/lambda_function.py`** — folder exists but is empty.
8. **Delete** `token.txt`, `*.zip`, `response*.json`, `out.json` from repo root.
9. **(Optional) Add a local mock layer**: Use MSW or `json-server` so frontend can run without live AWS.

---

## Appendix: File Counts

| Category | Count |
|---|---|
| Lambda/service folders | 27 |
| Lambda functions (`lambda_function.py`) | 25 |
| Root-level `.zip` artefacts | ~20 |
| Python utility/test scripts | ~40+ (root + scripts/) |
| React pages | 11 |
| React components | 6+ |
| Terraform files | 1 |
| GitHub workflow files | 1 |
| DynamoDB tables in Terraform | 15 |
| DynamoDB tables referenced in code (total) | 23 |

---

*Report generated: 2026-11-27 · Read-only audit · No AWS calls made · No files modified*
