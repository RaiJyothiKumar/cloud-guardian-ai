# Cloud Guardian AI × NexusOps X — Final Master Architecture & Execution Blueprint

> **Document Status:** Authoritative Single Source of Truth (Zero-Expiry Unified Architecture)  
> **Scope:** Unifies **Cloud Guardian AI** (React 19 JS + Python 3.12 Serverless + Scale-Up Modules A–Q) and the highest-value real modules from **NexusOps X** (`MS-01` through `MS-05`), engineered to run seamlessly across **Vercel Portfolio Demo Mode**, **Local Docker + Floci Mode**, and **Live Ephemeral AWS Production Mode**.

---

## Table of Contents
1. [Section 1 — Core Architecture & Vision](#section-1--core-architecture--vision)
2. [Section 2 — Current Baseline & Feature Verification Truth Table](#section-2--current-baseline--feature-verification-truth-table)
3. [Section 3 — Strict Non-Negotiable Rules](#section-3--strict-non-negotiable-rules)
4. [Section 4 — Exact 7-Stage Implementation Roadmap (Stages 1–3, 3.5, 4–6)](#section-4--exact-7-stage-implementation-roadmap)
5. [Section 5 — Complete `.env.example` Reference Table](#section-5--complete-envexample-reference-table)
6. [Section 6 — Final Acceptance Checklist (Definition of Done)](#section-6--final-acceptance-checklist-definition-of-done)

---

## Section 1 — Core Architecture & Vision

### 1.1 Unified Zero-Expiry Monorepo
This repository merges **Cloud Guardian AI** (multi-tenant AWS FinOps, IAM/Security Posture, Compliance, Attack Paths, Session/RBAC Governance, Autonomous Optimization, SaaS Admin Control Plane) with the **best working capabilities of NexusOps X** (VPC/Subnet/EC2/SG Topology Map, CI/CD DORA Intelligence, Infra Healer + CVE Sentinel, Real-Time Service Health Matrix & Event Stream) into **one unified codebase**:
- **Frontend:** React 19 (JavaScript, dark navy Tailwind CSS UI, single sidebar layout in `src/layouts/MainLayout.js`, Recharts + D3).
- **Backend API & Microservices:** Python 3.12 serverless handlers under `services/`, sharing one centralized AWS SDK/config factory (`services/shared/aws_clients.py`) and one canonical RBAC/JWT enforcer (`services/rbac_utils.py`).
- **Agentic AI Worker:** Isolated containerized Python service (`agent-worker/`) combining `scikit-learn` (`IsolationForest`) anomaly detection, **Google AI Studio Pro (`GEMINI_API_KEY`)** root-cause triage & Terraform/CLI fix synthesis, and **Jira Cloud REST API** ticketing feeding the human-in-the-loop `/approvals` queue.
- **Database & Messaging:** Standardized DynamoDB tables (`cg_*`, 29 baseline tables + Stage 2/3 tables), SQS, EventBridge, SNS, and SES — emulated offline by **Floci** (`:4566`) and provisioned on demand in AWS by **modular Terraform + GitHub Actions OIDC**.
- **Zero Dead-Account Coupling:** Zero hardcoded expired AWS Account IDs, EC2 IDs, API Gateway URLs, emails, or static secrets anywhere in code.

### 1.2 Three Seamless Runtime Modes (Same Codebase)

```mermaid
flowchart LR
    UI["React 19 Frontend (src/)"] --> Check{"isDemoModeActive()?"}
    Check -- "Yes (Mode A: Vercel)" --> Demo["src/mocks/demoInterceptor.js (24/7 Static Sandbox)"]
    Check -- "No & Local (Mode B: Docker)" --> GW["FastAPI Local Gateway (:8000, services/local_gateway.py)"]
    GW --> Floci["Floci AWS Emulator (:4566, 29+ DynamoDB Tables)"]
    Agent["Agentic Worker (agent-worker/)"] --> Floci
    Check -- "No & Prod (Mode C: AWS)" --> APIGW["AWS HTTP API Gateway v2 (Terraform infra/apigw.tf)"]
    APIGW --> Lambdas["Python 3.12 AWS Lambdas (infra/lambdas.tf)"]
    Lambdas --> LiveAWS["Live AWS (DynamoDB PITR, SES, STS, EC2, CE, SQS, EventBridge)"]
    Agent --> LiveAWS
```

| Runtime Mode | Entry / Hosting | AWS Cost | Target Audience & Purpose |
|---|---|---|---|
| **Mode A — Always-Live Portfolio Demo Mode** | **Vercel** (`vercel.json` SPA rewrites, blank `REACT_APP_API_BASE`) | **₹0 forever** | 24/7 live URL for recruiters & demos. Uses `isDemoModeActive()` in `src/config/api.js`, `src/mocks/demoInterceptor.js`, and One-Click Demo Login on `src/pages/Login.js`. Never breaks even when AWS is completely off. |
| **Mode B — Local-First Docker + Floci Mode** | **Docker Compose** (`frontend` Node 20 + Nginx `:3000`, `backend` FastAPI `:8000`, `floci` `:4566`, `agent-worker`) | **₹0 forever** | Full-stack offline development & CI verification. `services/seed_local_db.py` creates all standardized DynamoDB tables & seeds `demo-org-001` + `admin@cloudguardian.local` / `Admin@12345`. `auth_service_code` logs OTPs to backend stdout when `AWS_ENDPOINT_URL` is set. ~90% of Auth/RBAC/CRUD/Advisor/Analytics flows execute against real DynamoDB tables locally. |
| **Mode C — Live AWS Production Mode** | **Modular Terraform (`infra/*.tf`) + GitHub Actions OIDC** (`Deploy` / `Destroy` workflows) | **~₹0 idle** (ephemeral deploy -> test -> destroy) | Provisions the full stack on any fresh AWS account in ~5 minutes with zero static AWS keys (`id-token: write`). Verifies real SES email OTP, cross-account STS AssumeRole, EC2/IAM/S3 posture, Cost Explorer, VPC Topology, SQS/EventBridge, and tears down cleanly via `Destroy`. |

---

## Section 2 — Current Baseline & Feature Verification Truth Table

### 2.1 Completed Baseline (Step 1 — Locked in Repository)
- **Repository Cleanup & Pin-to-Pin Audit:** Removed 80+ dead/duplicate files, archived non-core career/skill Lambdas (`archive/`), consolidated canonical Lambdas into `services/`, and documented every endpoint and schema gap in `docs/PIN_TO_PIN_AUDIT.md`.
- **Centralized AWS Factory & Dependency Consolidation:** Created `services/shared/aws_clients.py` (`get_client`, `get_resource` honoring `AWS_ENDPOINT_URL` and `AWS_REGION`) and `services/requirements.txt`; deleted 7 duplicate `rbac_utils.py` copies so all services resolve one canonical `services/rbac_utils.py`.
- **Dead-Account & Hardcoded Value Removal:** Eliminated all occurrences of hardcoded AWS Account ID (`442255790179`), EC2 Instance ID (`i-0663beb3fea2f8cd5`), dead SNS ARN, hardcoded personal emails, hardcoded JWT secrets, dead API Gateway URL (`zbh7jvxzl8`), and `http://localhost:3000` links from `src/` and `services/`. Fixed `src/pages/Security.js` redirect (`/` instead of `/login`) and removed unused `src/layouts/MainLayout_backup.js`.
- **Standardized DynamoDB Schemas in Code & `services/seed_local_db.py` (29 Tables):**
  - `cg_alerts`: `email` (PK) + `timestamp` (SK) + `tenantId-index` (GSI)
  - `cg_predictions` & `cg_billing_history`: unified on `recordId` (PK)
  - `cg_sessions`: unified session/device source (replacing empty `cg_device_sessions` reads in `device_trust_service_lambda`)
  - `cg_audit_trail`: unified audit table (`tenantId` PK + `timestamp` SK); `audit_service_code` handles both API Gateway proxy events and direct async `auth_service_code` dict payloads
  - `settings-service`: switched from `put_item` to `update_item` so `role_arn` and `instance_id` are preserved
- **Local Docker Compose Stack Operational:** `docker-compose.yml` orchestrates `floci:4566`, `backend:8000` (`services/Dockerfile.backend` running `seed_local_db.py` + Uvicorn `local_gateway:app`), and `frontend:3000` (Node 20 builder -> Nginx with `nginx.conf` SPA `try_files` + `REACT_APP_API_BASE` arg). Dynamic `isDemoModeActive()` and local seeded admin credentials (`admin@cloudguardian.local` / `Admin@12345`) are active.

### 2.2 Feature Verification Truth Table

> Status legend:
> - **Working in Floci:** Full request -> gateway/handler -> Floci DynamoDB/logic works offline (`demoInterceptor.js` also covers Vercel Demo Mode).
> - **Needs Real AWS:** Persistence/fallback works in Floci, but live cloud telemetry (`EC2`, `IAM`, `S3`, `STS`, `Cost Explorer`, `SES`) requires real AWS credentials in Mode C.
> - **Missing Backend Handler:** Frontend UI & `demoInterceptor.js` exist, but live FastAPI/Lambda backend handler is not yet implemented (scheduled in Stage 2).

| Feature | Frontend File(s) | Backend Handler / Module | Current Real Status | Exact Proof / Test Method |
|---|---|---|---|---|
| **Auth / MFA / OTP** | `src/pages/Login.js`, `Signup.js`, `ForgotPassword.js`, `AcceptInvite.js`, `Recover.js` | `services/auth_service_code/lambda_function.py` | **Working in Floci** (SES email sending uses stdout OTP log locally; real SES tested in Mode C) | `POST /login` with seeded `admin@cloudguardian.local` / `Admin@12345` returns JWT + refresh token; `POST /send-otp` logs OTP to `backend` container stdout; `POST /mfa-setup` + `/mfa-verify` validates `pyotp`. |
| **Dashboard** | `src/pages/Dashboard.js` | `services/usage_service_lambda/lambda_function.py`, `billing_service_lambda/lambda_function.py`, `prediction_engine_code/lambda_function.py` | **Needs Real AWS** (`/dashboard-summary` reads Floci `cg_resource_metadata` + `cg_predictions`; `/status`, `/billing`, `/free-tier` call EC2/CloudWatch/CE) | `GET /dashboard-summary?email=...` returns HTTP 200 JSON from Floci; `/status` and `/billing` return structured error/fallback locally and live metrics in Mode C. |
| **Discovery** | `src/components/AssetInventoryStrip.js` | `services/discovery_service.py` (routed directly in `services/local_gateway.py` `/discovery`) | **Working in Floci** locally via gateway; **Missing standalone `lambda_handler`** for AWS Lambda | `GET /discovery` with valid JWT returns standardized resource envelope (local fallback inventory when AWS creds absent; live AWS Resource Groups/EC2 in Mode C). |
| **5-Pillar Advisor** | `src/components/AdvisorPillarDashboard.js` | `services/universal_advisor_service.py` (gateway `/advise`) & `services/advisor_engine_lambda/lambda_function.py` (`/advisor`) | **Working in Floci** via gateway `/advise`; **Missing standalone `lambda_handler`** for AWS Lambda (`advisor_engine_lambda` only reads `cg_predictions`) | `GET /advise?pillar=all` returns 5-pillar Well-Architected findings envelope via `local_gateway.py`; Stage 2 wires Lambda entrypoint & `cg_advisor_findings` persistence. |
| **Security** | `src/pages/Security.js`, `Settings.js` | `services/security_service_lambda/lambda_function.py`, `control-service/lambda_function.py` | **Needs Real AWS** (base `/security` posture exists; `/security/posture` alias, `POST /security/scan`, `GET /security/scan/{jobId}`, and `POST /emergency/action` are **Missing Backend Handler**) | `GET /security` invokes `security_service_lambda` cleanly; `/security/scan*` and `/emergency/action` currently return fallback/404 locally until Stage 2. |
| **Compliance** | `src/pages/Security.js` | `services/compliance_service_code/lambda_function.py` | **Working in Floci** (persists & serves `cg_compliance_controls`; falls back to seeded framework controls) | `GET /compliance` returns CIS/SOC2/NIST control evaluation from Floci `cg_compliance_controls`. |
| **Attack Paths** | `src/pages/Security.js` | `services/attack_path_service_code/lambda_function.py` (+ `security_timeline_service_code/lambda_function.py`) | **Working in Floci** (reads/persists `cg_attack_paths` & `cg_security_timeline` with structured graph fallback) | `GET /security/attack-paths` and `GET /security/timeline` return HTTP 200 graph/timeline JSON from Floci. |
| **Alerts** | `src/pages/Alerts.js` | `services/alert_service_lambda/lambda_function.py` | **Working in Floci** | `POST /alerts` -> `GET /alerts?email=...` -> `PUT /alerts` (acknowledge) -> `DELETE /alerts?email=...&timestamp=...` against `cg_alerts` (`PK=email, SK=timestamp`). |
| **Sessions** | `src/pages/Sessions.js` | `services/auth_service_code/lambda_function.py`, `services/device_trust_service_lambda/lambda_function.py` | **Working in Floci** (`device_trust_service_lambda` unified onto `cg_sessions`) | `GET /sessions`, `GET /device-trust`, `POST /revoke-session`, `POST /revoke-all-sessions` execute against `cg_sessions`. |
| **Audit Trail** | `src/pages/AuditTrail.js` | `services/audit_service_code/lambda_function.py` | **Working in Floci** (Note: `?export=true&format=csv` blob export needs Stage 2 handler enhancement) | Login/settings mutations write to `cg_audit_trail`; `GET /audit` returns tenant-scoped immutable trail sorted descending. |
| **Approvals** | `src/pages/Approvals.js` | *None (`approvals_service_lambda` planned Stage 2)* | **Missing Backend Handler** (works in Demo Mode only right now) | Currently hits 404 in `local_gateway.py`; Stage 2 implements `cg_approvals` + `GET/POST /approvals` + `POST /approvals/{id}/{action}`. |
| **Governance** | `src/components/GovernanceSettings.js`, `NotificationChannels.js` | *None (`governance_service_lambda` planned Stage 2)*; `notification-service` covers `/notifications` | **Missing Backend Handler** for `/governance*` (`notification-service` is **Working in Floci**) | `/notifications` CRUD works in `cg_notification_channels`; `/governance`, `/governance/history`, `/governance/rollback` require Stage 2 handler. |
| **API Keys** | `src/pages/ApiKeys.js` | `services/auth_service_code/lambda_function.py` | **Working in Floci** | `POST /api-keys` (create scoped key), `GET /api-keys` (list masked), `DELETE /api-keys?keyId=...` (revoke) against `cg_api_keys`. |
| **Settings** | `src/pages/Settings.js` | `services/settings-service/lambda_function.py`, `auth_service_code` (`/team`, `/invite`, `/mfa-*`) | **Working in Floci** (`update_item` preserves `role_arn` & `instance_id`; scan/emergency routes missing until Stage 2) | `GET /settings` & `POST /settings` preserve existing connection attributes in `cg_settings`; `/team` & `/invite` mutate `cg_invites` / `cg_tenant_members`. |
| **Admin** | `src/pages/Admin.js` | `services/admin_service_code/lambda_function.py`, `auth_service_code` (`/admin/sessions`) | **Working in Floci** (partial mismatch: `Admin.js` reads `recent_alerts` vs backend `latest_alert`; Stage 2 adds `B.8` + `O.3–O.14` routes) | `GET /admin`, `GET /admin/sessions`, `POST /recover-account` return HTTP 200 with seeded `demo-org-001` data. |
| **Connections** | `src/pages/Settings.js`, `OnboardingWizard.js` | `services/aws_connection_service_lambda/lambda_function.py` | **Needs Real AWS** (`GET`/`DELETE` work in Floci `cg_aws_connections`; `POST /connections` validates real STS `AssumeRole`) | `GET /connections` lists `cg_aws_connections`; `POST /connections` requires real AWS STS ExternalId verification in Mode C. |
| **Profile & Career Command Center** | `src/pages/Profile.js` | *Archived in `archive/`* -> **Restored & expanded as Module `P.1–P.13` in Stage 3.5** (`skill_analysis_lambda`, `career_intelligence_lambda`, `course_recommendation_lambda` + new Module P engines) | **Missing Backend Handler** in active `services/` right now (Demo Mode active; full 10-tab engine built in Stage 3.5) | Stage 3.5 restores & upgrades handlers into `services/`, seeds `cg_market_data`, and verifies all 10 tabs in Floci + Demo Mode. |

---

## Section 3 — Strict Non-Negotiable Rules

1. **Zero Hardcoded Cloud Identities, Secrets, or Local URLs:** Never commit hardcoded AWS Account IDs, EC2 Instance IDs, IAM/SNS/KMS ARNs, personal emails, JWT/encryption secrets, API keys, or `http://localhost` origins anywhere in `src/`, `services/`, or `infra/`. All configuration MUST be read from environment variables or Terraform variables.
2. **Single AWS SDK Factory Mandate:** Every AWS SDK call across every service, script, and worker MUST instantiate clients/resources via `services/shared/aws_clients.py` (`get_client(...)`, `get_resource(...)`) so `AWS_ENDPOINT_URL` (Floci) and `AWS_REGION` are universally respected. Direct `boto3.client(...)` / `boto3.resource(...)` calls inside service handlers are forbidden.
3. **Single Canonical DynamoDB Schema Lock:** Every table's Partition Key (`PK`), Sort Key (`SK`), and Global Secondary Index (`GSI`) MUST match 1:1 across:
   - Lambda handler queries (`services/*`)
   - Local Floci seeder (`services/seed_local_db.py`)
   - Production Terraform (`infra/dynamodb.tf`)
   Any schema change must update all three atomically.
4. **UI Theme & Always-Live Demo Mode Preservation:** Preserve the existing dark navy UI theme, Tailwind CSS styling tokens, and `src/layouts/MainLayout.js` sidebar structure. Every new frontend page, widget, or API route MUST have matching realistic mock handlers in `src/mocks/demoInterceptor.js` so Vercel Portfolio Demo Mode (`Mode A`) remains 100% functional without a backend.
5. **NexusOps X Clean Porting Rule:** NEVER copy raw Next.js, TypeScript, or Node.js code permanently into the repository. Stage only the 8 selected reference files inside a temporary, gitignored `nexus_import/` folder, port the UI cleanly into React 19 JavaScript (matching dark navy Tailwind theme) and backend collectors into Python 3.12 Lambdas (`services/`), and **delete `nexus_import/` immediately after verification**.
6. **Mandatory Stage Verification Gate Rule:** Do NOT begin Stage `N+1` until Stage `N` passes 100% of its defined Pass/Fail Verification Gate (`npm run build` exit 0, Python `pytest` / smoke tests passing, and clean `git push`). Never mark unverified code or AWS state as passing.
7. **AWS Cost Safety Rule:** All AWS provisioning happens exclusively via Terraform + OIDC CI/CD with `PAY_PER_REQUEST` DynamoDB, serverless Lambdas, no idle NAT Gateways/RDS/EC2 fleets, and verified `Destroy` teardown capability to keep idle AWS spend at **₹0**.

---

## Section 4 — Exact 7-Stage Implementation Roadmap

> **Total Stages:** **7 Stages** (`Stage 1`, `Stage 2`, `Stage 3`, `Stage 3.5`, `Stage 4`, `Stage 5`, `Stage 6`) covering 100% of Cloud Guardian Scale-Up V3 (**Modules A–Q**) and **NexusOps X (`MS-01`–`MS-05`)**.

### Stage 1 — Automated Local Smoke Test & Existing Feature Verification
- **Exact Objective:** Build a repeatable automated verification suite proving every already-implemented Cloud Guardian endpoint works end-to-end against Docker Compose (`frontend:3000` + `backend:8000` + `floci:4566`) with seeded DynamoDB data, and resolve any runtime bugs exposed before adding new features.
- **Blueprint / Scale-Up Task IDs:** Baseline Integrity Gate (Prerequisites for Modules M–Q & NexusOps X integration).
- **Exact Files to Create / Modify:**
  - **Create:** `services/tests/smoke_test.py`
  - **Create:** `services/tests/__init__.py`
  - **Modify (as needed if failures found):** `services/local_gateway.py`, affected `services/*/lambda_function.py`, `services/seed_local_db.py`
- **DynamoDB Tables / API Routes Tested:**
  - Auth & Sessions: `POST /login`, `GET /sessions`, `POST /api-keys`, `GET /api-keys`, `DELETE /api-keys` (`cg_users`, `cg_sessions`, `cg_refresh_tokens`, `cg_api_keys`)
  - Dashboard & Discovery: `GET /health`, `GET /status`, `GET /billing`, `GET /dashboard-summary`, `GET /discovery`, `GET /advise` (`cg_resource_metadata`, `cg_predictions`, `cg_billing_history`, `cg_advisor_findings`)
  - Alerts & Security: `POST /alerts`, `GET /alerts`, `PUT /alerts`, `DELETE /alerts`, `GET /security`, `GET /compliance`, `GET /security/attack-paths`, `GET /security/timeline`, `GET /device-trust` (`cg_alerts`, `cg_compliance_controls`, `cg_attack_paths`, `cg_security_timeline`)
  - Governance & Admin: `GET /audit`, `GET /settings`, `POST /settings`, `GET /admin`, `GET /admin/sessions`, `GET /connections`, `GET /notifications` (`cg_audit_trail`, `cg_settings`, `cg_tenants`, `cg_aws_connections`, `cg_notification_channels`)
- **Mandatory Pass/Fail Verification Gate:**
  - `docker compose up -d --build` succeeds cleanly with healthy `floci`, `backend`, and `frontend`.
  - `python services/tests/smoke_test.py` executes against `http://localhost:8000` and outputs an explicit **PASS/FAIL Matrix** where **100% of Floci-supported CRUD/Auth/RBAC routes return PASS** and AWS-dependent endpoints return expected graceful responses (zero unhandled 500 tracebacks).
  - `npm run build` exits with code `0`; changes committed and pushed to GitHub.

---

### Stage 2 — Missing Backend Handlers + Cloud Guardian Scale-Up B.8, Modules M, N & O
- **Exact Objective:** Eliminate all "Missing Backend Handler" rows for core Governance/Approvals/Scan/Discovery/Advisor routes so every core page runs live in Docker/Floci, and implement Scale-Up **B.8 (SUPEROWNER Command Center V1)**, **Module M (`M.2–M.9`)**, **Module N (`N.1–N.4`)**, and **Module O (`O.1–O.14`)**.
- **Blueprint / Scale-Up Task IDs:**
  - Scale-Up **B.8 (SUPEROWNER Command Center V1):** Hierarchical Tenant List (teams + nested users), live quota progress bars, manual quota override controls, and 1-click plan upgrade/downgrade (`Free` / `Pro` / `Enterprise`).
  - Scale-Up **Module M (`M.2–M.9`):**
    - `M.2`: 4 independent per-category risk threshold sliders (`Security`, `Cost`, `Performance`, `Availability`) in `src/pages/Settings.js`.
    - `M.3`: Multi-condition automation rule builder (`ALL` logic) in `src/pages/Settings.js`.
    - `M.4`: Policy versioning & rollback backed by `cg_policy_history` (`PK=tenantId, SK=timestamp`) and `POST /settings/rollback?service=...&to=...`.
    - `M.5`: Working-hours policy (`workingHoursPolicy`) blocking Level 2/3 automation during peak hours.
    - `M.7`: Enforce 1-hour per-tenant Deep Integrity Scan cooldown returning HTTP `429` with `retryAfter`.
    - `M.8`: Human-in-the-Loop Approval Queue (`GET/POST /approvals`, `POST /approvals/{id}/{action}`).
    - `M.9`: Emergency Response Center (`POST /emergency/action`).
  - Scale-Up **Module N (`N.1–N.4` — Autonomous Optimization Engine + Safety Floor):**
    - `N.1`: `services/safety_floor.py` blocking destructive actions on `env=prod`/`production`, databases/RDS, and protected tags.
    - `N.2–N.3`: 3 automation levels (`LEVEL_1_NOTIFY`, `LEVEL_2_APPROVAL` -> `cg_approvals`, `LEVEL_3_AUTO` -> `safety_floor.py` + `cg_audit_trail`) and compound rules.
    - `N.4`: **Extended Action Targets:** RDS stop/start, EBS snapshot + delete-flag, Unused Elastic IP flag, and Lambda reserved concurrency reduction (all strictly guarded by `services/safety_floor.py`).
  - Scale-Up **Module O (`O.1–O.14` — SaaS Admin Control Plane):**
    - `O.1–O.2`: Platform Health telemetry (`GET /admin/platform-health`) & Tenant Kill Switch (`POST /admin/tenant-status` `suspend`/`activate` enforced in `rbac_utils.py`).
    - `O.3`: `GET /admin/ai-health` (per-model confidence, false positive rate, 7-day trend).
    - `O.4`: `GET /admin/incidents` (cross-tenant CRITICAL alert summary with `SUPPORT` role masking).
    - `O.5`: `GET /admin/alert-trends` (top 5 alert types, avg resolution time, regional distribution).
    - `O.6`: `GET /admin/deployments` (current git SHA, status, rollback availability, Lambda versions).
    - `O.7`: `GET /admin/reliability` (30d uptime %, MTTR, error budget, SLA status, p50/p95/p99 latency).
    - `O.8`: `POST /admin/reports/generate` (Daily Health, Weekly Security, Monthly Cost PDF/HTML report).
    - `O.9`: `GET /admin/user-analytics` (DAU/MAU, signups, high-risk users, feature adoption).
    - `O.10`: `GET /admin/admin-audit` (90-day TTL on `cg_saas_admin_logs`, `OWNER` only).
    - `O.11`: `GET /admin/security-overview` (cross-tenant masked SOC view).
    - `O.12–O.14`: Global Broadcast Banner (`GET/POST /admin/broadcast` rendered in `src/layouts/MainLayout.js`), Consent-Based Impersonation Audit (`POST /admin/impersonate` -> `cg_saas_admin_logs`), and `Admin.js` alert field alignment (`recent_alerts` / `latest_alert`).
- **Exact Files to Create / Modify:**
  - **Create:** `services/approvals_service_lambda/lambda_function.py` (`M.8`)
  - **Create:** `services/governance_service_lambda/lambda_function.py` (`GovernanceSettings.js` / `NotificationChannels.js`)
  - **Create:** `services/safety_floor.py` (`N.1`, `N.4` guardrails blocking `env=prod`/`production`, RDS/DBs, and protected tags)
  - **Create:** `services/optimization_engine_lambda/lambda_function.py` (`N.2–N.4`: EC2, RDS stop/start, EBS snapshot + delete-flag, Unused Elastic IP flag, Lambda reserved concurrency reduction)
  - **Modify:** `services/discovery_service.py` (add `lambda_handler` + optional `cg_resource_metadata` write)
  - **Modify:** `services/universal_advisor_service.py` (add `lambda_handler` + `cg_advisor_findings` write)
  - **Modify:** `services/settings-service/lambda_function.py` (add `M.2–M.5` threshold categories, compound rules, `workingHoursPolicy`, `cg_policy_history` snapshot writes, and `POST /settings/rollback`)
  - **Modify:** `services/security_service_lambda/lambda_function.py` (add `/security/posture` alias, `POST /security/scan` with `M.7` 1-hour per-tenant `429 retryAfter` cooldown, `GET /security/scan/{jobId}`, and `POST /emergency/action` for `M.9`)
  - **Modify:** `services/audit_service_code/lambda_function.py` (add `?export=true&format=csv|json` export response expected by `AuditTrail.js`)
  - **Modify:** `services/admin_service_code/lambda_function.py` (add `B.8` hierarchical tenant/quota/plan endpoints + all `O.1–O.14` routes `/admin/platform-health`, `/admin/tenant-status`, `/admin/ai-health`, `/admin/incidents`, `/admin/alert-trends`, `/admin/deployments`, `/admin/reliability`, `/admin/reports/generate`, `/admin/user-analytics`, `/admin/admin-audit`, `/admin/security-overview`, `/admin/broadcast`, `/admin/impersonate`, `cg_saas_admin_logs` 90-day TTL, plus `recent_alerts` key parity)
  - **Modify:** `services/rbac_utils.py` (enforce `SUSPENDED` tenant status check returning HTTP 403 when tenant is suspended via Kill Switch, plus O-level role masking)
  - **Modify:** `src/layouts/MainLayout.js` (render dismissible global broadcast banner from `GET /admin/broadcast`)
  - **Modify:** `src/pages/Settings.js` (wire `M.2` 4-category sliders, `M.3` multi-condition `ALL` rule builder, `M.4` rollback trigger, `M.5` working-hours window, and `M.7` cooldown feedback)
  - **Modify:** `src/pages/Admin.js` (wire `B.8` hierarchical tenants/quotas/plan controls, `O.1–O.14` panels, Broadcast composer, and align `recent_alerts` / `latest_alert` mapping)
  - **Modify:** `services/local_gateway.py`, `services/seed_local_db.py`, `src/mocks/demoInterceptor.js`, `services/tests/smoke_test.py`
- **DynamoDB Tables / API Routes:**
  - **New Tables:**
    - `cg_approvals` (`PK=tenantId`, `SK=approvalId`) — stores pending remediation/optimization actions, diff/Terraform preview, status (`PENDING`/`APPROVED`/`REJECTED`/`EXECUTED`), Jira link
    - `cg_governance_policies` (`PK=tenantId`, `SK=version`) — automation rules, thresholds, rollback history
    - `cg_policy_history` (`PK=tenantId`, `SK=timestamp`) — `M.4` immutable settings/policy snapshot versions for instant rollback
    - `cg_saas_admin_logs` (`PK=actorEmail`, `SK=timestamp`, `TTL=90 days`) — `O.10` immutable audit for tenant suspension, quota overrides, broadcast, and consent impersonation
    - `cg_scan_jobs` (`PK=tenantId`, `SK=jobId`) — async security scan job status (`QUEUED`/`RUNNING`/`COMPLETED`) & `M.7` cooldown tracking
  - **New Routes:**
    - `GET /approvals`, `POST /approvals`, `POST /approvals/{id}/{action}` (`approve`/`reject`)
    - `GET/POST /governance`, `GET /governance/history`, `POST /governance/rollback`, `POST /settings/rollback?service=...&to=...`
    - `POST /security/scan`, `GET /security/scan/{jobId}`, `GET /security/posture`, `POST /emergency/action`
    - `POST /optimize/evaluate`, `GET /optimize/recommendations` (EC2, RDS, EBS, Elastic IP, Lambda targets)
    - `GET /admin/platform-health`, `POST /admin/tenant-status`, `POST /admin/tenant-quota`, `POST /admin/tenant-plan`, `GET /admin/ai-health`, `GET /admin/incidents`, `GET /admin/alert-trends`, `GET /admin/deployments`, `GET /admin/reliability`, `POST /admin/reports/generate`, `GET /admin/user-analytics`, `GET /admin/admin-audit`, `GET /admin/security-overview`, `GET/POST /admin/broadcast`, `POST /admin/impersonate`
- **Mandatory Pass/Fail Verification Gate:**
  - `pytest` unit tests prove `safety_floor.py` strictly blocks `env=prod`, `production`, RDS, and `protected=true` resources across `/stop` and all `N.4` optimization targets (RDS, EBS, EIP, Lambda).
  - `M.4` rollback restores prior setting snapshot from `cg_policy_history`; `M.5` blocks Level 2/3 execution during peak working hours; `M.7` returns HTTP `429` + `retryAfter` on repeat scan within 1 hour.
  - Suspended tenant receives `403 Forbidden` across protected APIs; `O.4`/`O.11` mask tenant IDs for `SUPPORT`; `O.10` enforces `OWNER`-only access on `cg_saas_admin_logs`.
  - Approval flow works end-to-end in Floci (`LEVEL_2_APPROVAL` creates item in `cg_approvals` -> `POST /approvals/{id}/approve` updates state & writes `cg_audit_trail`).
  - `python services/tests/smoke_test.py` passes 100%, `npm run build` exits `0`, Demo Mode verified intact, pushed to GitHub.

---

### Stage 3 — NexusOps X Best Parts Extraction & Clean Porting
- **Exact Objective:** Selectively extract the 8 highest-value NexusOps X modules (`MS-01` through `MS-05` capabilities), port their UI cleanly to React 19 JavaScript (dark navy Cloud Guardian theme) and backend to Python 3.12 (`services/`), then remove temporary staging files.
- **Blueprint / Scale-Up Task IDs:** NexusOps X `MS-04` (Topology Intelligence), `MS-05` (CI/CD Intelligence & DORA), `MS-02` + `MS-03` (Threat Sentinel CVE Registry + Infra Healer Playbooks & Incident Kanban), `MS-01` (Event Intelligence, Service Health Matrix & Live Stream).
- **Exact Staging Workflow (`nexus_import/`):**
  1. Add `nexus_import/` to `.gitignore`.
  2. Copy ONLY the 8 selected working reference files from the local NexusOps X folder into `nexus_import/`:
     - `TopologyGraph.tsx`
     - `topology/page.tsx`
     - `monitoring/page.tsx`
     - `cicd/page.tsx`
     - `topology-intelligence/src/handler.js`
     - `seed-cve.js`
     - `seed-playbooks.js`
     - `ws.broadcaster.ts`
  3. Port logic cleanly into React 19 JS + Python 3.12 (`services/`).
  4. **Delete `nexus_import/` completely** before concluding Stage 3.
- **Exact Files to Create / Modify:**
  - **Frontend Dependencies (`package.json`):** install `d3`
  - **Frontend Pages (React 19 JS):**
    - `src/pages/Topology.js` (D3 interactive VPC/Subnet/EC2/Security-Group force/hierarchy graph + topology diff view)
    - `src/pages/CicdDora.js` (4 DORA KPI cards: Lead Time, Deploy Frequency, MTTR, Change Failure Rate + Deployment Risk Gauge + pipeline history)
    - `src/pages/InfraHealer.js` (Incident Kanban board, MTTR gauge, CVE Registry table, Remediation Playbooks viewer/trigger)
    - `src/pages/ServiceHealth.js` (Multi-endpoint health/latency matrix + EventBridge/SQS SSE live event stream console & toast notifications)
  - **Frontend Navigation & Demo Support:**
    - Modify `src/App.js` (add protected routes `/topology`, `/cicd`, `/healer`, `/service-health`)
    - Modify `src/layouts/MainLayout.js` (add sidebar links under Operations/Intelligence sections)
    - Modify `src/mocks/demoInterceptor.js` (add realistic fixtures for `/topology*`, `/cicd*`, `/healer*`, `/cves*`, `/events*`)
  - **Backend Python 3.12 Lambdas (`services/`):**
    - `services/topology_service_lambda/lambda_function.py` (`GET /topology`, `POST /topology/collect`, `GET /topology/diff`)
    - `services/cicd_dora_lambda/lambda_function.py` (`GET /cicd/dora`, `GET /cicd/pipelines`, `POST /cicd/webhook`, `GET /cicd/risk`)
    - `services/healer_cve_lambda/lambda_function.py` (`GET/POST /healer/incidents`, `PATCH /healer/incidents/{id}`, `GET /healer/playbooks`, `POST /healer/trigger`, `GET /cves`)
    - `services/event_stream_lambda/lambda_function.py` (`GET /events/health-matrix`, `GET /events/stream` SSE + EventBridge/SQS poller adapter, `POST /events/ingest`)
  - **Modify Gateway & Seeder:** `services/local_gateway.py` (register new routes + `StreamingResponse` SSE endpoint for `/events/stream`), `services/seed_local_db.py` (create new tables & seed ported CVE + Playbook datasets), `services/tests/smoke_test.py`.
- **DynamoDB Tables / API Routes (Canonical Naming):**
  - `cg_topology_graphs` (`PK=tenantId`, `SK=snapshotId`)
  - `cg_cicd_pipelines` (`PK=tenantId`, `SK=runId`)
  - `cg_deployment_risk` (`PK=tenantId`, `SK=deployId`)
  - `cg_incidents` (`PK=tenantId`, `SK=incidentId`)
  - `cg_remediation_playbooks` (`PK=playbookId`)
  - `cg_cve_registry` (`PK=cveId`)
  - `cg_realtime_events` (`PK=tenantId`, `SK=timestamp`)
- **Mandatory Pass/Fail Verification Gate:**
  - `nexus_import/` does NOT exist in the repository (`git status` shows zero TS/Next.js files).
  - `npm run build` exits `0` with D3 Topology, DORA Risk Gauge, Incident Kanban + CVE Sentinel, and Service Health/SSE pages compiling cleanly.
  - Demo Mode renders all 4 new pages cleanly with zero console/runtime errors; Floci mode persists & serves seeded CVEs, Playbooks, Incidents, Topology snapshots, and DORA metrics via `smoke_test.py`.
  - Committed and pushed to GitHub.

---

### Stage 3.5 — Module P: Full Skills & Career Intelligence Engine (`P.1–P.13`)
- **Exact Objective:** Restore the archived skill/career/roadmap Lambdas into active `services/`, expand them with the full Multi-Source Knowledge Graph, Market Intelligence, Mentor Personas, Interview Prep, Growth Verification Loop, and Upgrade `src/pages/Profile.js` into the complete **10-Tab Career Command Center** with full Vercel Demo Mode and Local Floci support.
- **Blueprint / Scale-Up Task IDs:** Scale-Up **Module P (`P.1–P.13`)**:
  - `P.1`: `POST/GET /profile/resume` (PDF/DOCX ingestion + AWS Textract in Mode C / local PyPDF/text parser fallback in Floci).
  - `P.2`: `POST /profile/github` (GitHub REST API repo, language, commit consistency, IaC/CI/CD DevOps maturity analyzer).
  - `P.3`: `POST /profile/linkedin` (manual paste NLP skill/role extractor).
  - `P.4`: `GET /profile/knowledge-graph` (unified multi-source skill graph merging AWS usage, resume, GitHub, LinkedIn & certs; flags unverified resume-only skills as `CLAIMED_UNVERIFIED`).
  - `P.5`: `GET /career` (extended Career Matching Engine V2 backed by knowledge graph with salary ranges, prep time, apply links).
  - `P.6`: `GET /market/intelligence` backed by new table `cg_market_data` (`PK=roleId, SK=location`).
  - `P.7`: `POST /profile/mentor-session` (4 personas: `Cloud Architect`, `Security Engineer`, `DevOps Engineer`, `Recruiter`).
  - `P.8`: `POST /profile/interview-prep` & `GET /profile/interview-sessions`.
  - `P.9`: `POST /profile/verify-growth` (Growth Verification Loop re-scoring verified skills, unlocking achievements, and updating career match).
  - `P.10`: `GET /profile/roadmap` (3-cadence daily/weekly/monthly rolling roadmap).
  - `P.11` & `P.12`: `GET /profile/learning-progress` (goals, velocity, streak) & verified Achievement Engine (`COMMON` / `RARE` / `EPIC`).
  - `P.13`: `POST /profile/certifications` (certification tracking & graph merge).
- **Exact Files to Create / Modify:**
  - **Restore & Refactor into `services/`:** Move/port `archive/skill_analysis_lambda`, `archive/career_intelligence_lambda`, and `archive/course_recommendation_lambda` to `services/` using `services/shared/aws_clients.py` & `services/rbac_utils.py`.
  - **Create:** `services/profile_intelligence_lambda/lambda_function.py` (implements `P.1–P.4`, `P.7–P.9`, `P.11–P.13`: resume/GitHub/LinkedIn ingestion, knowledge graph builder, mentor sessions, interview prep, growth verification, achievements, certifications).
  - **Create:** `services/market_intelligence_lambda/lambda_function.py` (`P.6` reading/seeding `cg_market_data`).
  - **Modify:** Restored `services/career_intelligence_lambda/lambda_function.py` (`P.5` V2 fields) & `services/course_recommendation_lambda/lambda_function.py` (`P.10` 3-cadence rolling roadmap).
  - **Modify:** `src/pages/Profile.js` (upgrade to full **10-Tab Career Command Center**: `Overview`, `Resume`, `GitHub`, `Knowledge Graph`, `Career Match`, `Mentor`, `Market`, `Interview Prep`, `Growth Loop`, `Roadmap`, preserving dark navy Tailwind UI).
  - **Modify:** `services/local_gateway.py`, `services/seed_local_db.py` (seed `cg_market_data` & demo profile fixtures), `src/mocks/demoInterceptor.js` (all `P.1–P.13` mock responses), `services/tests/smoke_test.py`, `scripts/test_d2_isolation_suite.py`.
- **DynamoDB Tables / API Routes:**
  - **Existing & New Tables:**
    - `cg_skill_profiles` (`PK=userId`) — unified skill graph & evidence cache
    - `cg_career_profiles` (`PK=userId`) — resume data, GitHub profile, LinkedIn text, mentor sessions, interview sessions, certifications, achievements
    - `cg_market_data` (`PK=roleId`, `SK=location`) — salary benchmarks, YoY demand trends, cert ROI
  - **API Routes:** `POST/GET /profile/resume`, `POST /profile/github`, `POST /profile/linkedin`, `GET /profile/knowledge-graph`, `GET /skills`, `GET /career`, `GET /market/intelligence`, `POST /profile/mentor-session`, `POST /profile/interview-prep`, `GET /profile/interview-sessions`, `POST /profile/verify-growth`, `GET /profile/roadmap`, `GET /roadmap`, `GET /profile/learning-progress`, `POST /profile/certifications`.
- **Mandatory Pass/Fail Verification Gate:**
  - Resume upload/local parse + GitHub analyzer + LinkedIn NLP merge cleanly into one unified Knowledge Graph (`P.4`), accurately tagging resume-only skills as `CLAIMED_UNVERIFIED`.
  - Career Match V2 (`P.5`) recalculates dynamically when GitHub/growth verification evidence is added; Market Intelligence (`P.6`) serves seeded rows from `cg_market_data`.
  - Two-tenant isolation (`D.2`) confirms Tenant A cannot read/overwrite Tenant B's `cg_career_profiles` or `cg_skill_profiles`.
  - All 10 tabs in `src/pages/Profile.js` work cleanly in both **Local Floci Mode** and **Vercel Demo Mode**; `npm run build` exits `0`, `smoke_test.py` passes, pushed to GitHub.

---

### Stage 4 — Real Agentic AI Worker (`Gemini Pro` + `scikit-learn`) + Jira Cloud Integration
- **Exact Objective:** Build a real, containerized autonomous triage and remediation agent (`agent-worker/`) that detects metric anomalies using `scikit-learn`, diagnoses root cause and generates exact Terraform/AWS CLI fixes via **Google AI Studio Pro (`GEMINI_API_KEY`)**, creates linked **Jira Cloud** tickets, and submits safe, human-approved remediation proposals into the Module `M.8` `/approvals` queue.
- **Blueprint / Scale-Up Task IDs:** Autonomous Agentic Remediation Loop, Integration with `M.8` (`/approvals`), `N.1` (`safety_floor.py`), and `cg_audit_trail`.
- **Exact Files to Create / Modify:**
  - **Create:** `agent-worker/Dockerfile` (non-root Linux user `cgworker`, Python 3.12 slim, `scikit-learn`, `google-genai`/`google-generativeai`, `requests`, `boto3`)
  - **Create:** `agent-worker/requirements.txt`
  - **Create:** `agent-worker/anomaly_detector.py` (`scikit-learn` `IsolationForest` trained on CloudWatch/telemetry time-series windows)
  - **Create:** `agent-worker/gemini_triage.py` (calls Gemini Pro via `GEMINI_API_KEY`; outputs structured JSON: `{root_cause, severity, impact, terraform_patch, aws_cli_fix, recommended_action}`; safe mock fallback when `GEMINI_API_KEY` is blank in offline CI)
  - **Create:** `agent-worker/jira_client.py` (Jira Cloud REST v3 `/rest/api/3/issue` ticket creation using `JIRA_BASE_URL`, `JIRA_EMAIL`, `JIRA_API_TOKEN`, `JIRA_PROJECT_KEY`; attaches root cause & remediation snippet; safe dry-run mode when unconfigured)
  - **Create:** `agent-worker/worker.py` (orchestration loop: polls metrics/SQS/incidents -> runs `IsolationForest` -> triggers `gemini_triage` -> creates Jira ticket -> runs `safety_floor.validate_action(...)` -> writes pending item to `cg_approvals` via `/approvals` or DynamoDB -> updates `cg_incidents` & `cg_audit_trail`)
  - **Create:** `agent-worker/tests/test_worker.py`
  - **Modify:** `docker-compose.yml` (add `agent-worker` service sharing `PYTHONPATH=/app` / Floci env vars)
  - **Modify:** `src/pages/Approvals.js` (display Jira Issue link, Gemini Root Cause summary, and copyable Terraform/AWS CLI snippet inside the approval card before Approve/Reject)
  - **Modify:** `src/mocks/demoInterceptor.js` (enrich demo `/approvals` items with realistic Gemini triage & Jira ticket links)
- **DynamoDB Tables / API Routes:**
  - Uses existing `cg_approvals`, `cg_incidents`, `cg_audit_trail`, `cg_predictions`, and `POST /approvals` / `POST /approvals/{id}/approve`.
  - Approved actions invoke `safety_floor.py` validation before calling target control/remediation executor (`EC2`/`control-service`/playbook).
- **Mandatory Pass/Fail Verification Gate:**
  - `agent-worker` Docker container builds & runs cleanly as non-root user (`whoami` != `root`).
  - `pytest agent-worker/tests/test_worker.py` proves:
    1. `IsolationForest` flags injected spike anomaly deterministically.
    2. Triage pipeline builds valid structured fix + Jira payload (live Jira test optional with real token; contract-mocked in offline CI).
    3. Safety Floor blocks destructive actions targeting `env=prod`/RDS even if recommended by AI.
    4. Approving the queued item in `/approvals` executes cleanly and writes an immutable entry to `cg_audit_trail`.
  - `npm run build` exits `0`; pushed to GitHub.

---

### Stage 5 — 100% Modular Terraform IaC + DevSecOps CI/CD (Scale-Up Module Q)
- **Exact Objective:** Replace the incomplete single-file `infra/main.tf` with complete, zero-ClickOps modular Terraform covering every DynamoDB table, Lambda, API Gateway v2 route, SQS/EventBridge pipeline, SNS/SES alert topic, and least-privilege IAM policy, backed by automated CI/CD + OIDC `Deploy`/`Destroy` GitHub Actions workflows.
- **Blueprint / Scale-Up Task IDs:** Scale-Up **Module Q (`Q.1–Q.11`)** — Complete IaC Parity (`cg_policy_history`, `cg_market_data`, etc.), Performance & Bundle Gate (`Q.4`), DynamoDB PITR (`Q.5`–`Q.8`), Auto-Generated Blueprint Compliance Audit Report (`Q.10`), Multi-Tenant CI Isolation Gate (`D.2` / `Q.11`), Trivy Security Scanning, and OIDC Zero-Key AWS Deploy/Destroy.
- **Exact Files to Create / Modify:**
  - **Remove / Replace:** Refactor `infra/main.tf` into clean modular files:
    - `infra/providers.tf` (AWS provider, configurable region/backend)
    - `infra/variables.tf` (environment, region, alert email, SES sender, allowed CORS origins, container/zip toggles)
    - `infra/dynamodb.tf` (**all 29 baseline tables + Stage 2/3/3.5 tables**, explicitly including `cg_policy_history` (`PK=tenantId, SK=timestamp`), `cg_market_data` (`PK=roleId, SK=location`), `cg_approvals`, `cg_governance_policies`, `cg_saas_admin_logs` with 90-day TTL, `cg_scan_jobs`, and Stage 3 `cg_topology_graphs`/`cg_cicd_pipelines`/`cg_deployment_risk`/`cg_incidents`/`cg_remediation_playbooks`/`cg_cve_registry`/`cg_realtime_events`, with exact `seed_local_db.py` PK/SK/GSIs + Point-in-Time Recovery `point_in_time_recovery { enabled = true }` + Server-Side Encryption)
    - `infra/iam.tf` (least-privilege Lambda execution role, scoped DynamoDB/SQS/SNS/SES/STS/EC2/CE/Textract policies + GitHub OIDC trust role definition)
    - `infra/lambdas.tf` (packaging & deployment of all canonical `services/*` Lambdas including Module P & Optimization services, sharing `services/shared` & `rbac_utils.py` bundle + env vars)
    - `infra/apigw.tf` (HTTP API Gateway v2 with CORS & 100% route parity matching `services/local_gateway.py`)
    - `infra/sqs_eventbridge.tf` (hourly/5m optimization, daily roadmap P.10, monthly market refresh EventBridge rules + SQS real-time queues + DLQs)
    - `infra/sns_ses.tf` (SNS security alerts topic + SES domain/email identity resource)
    - `infra/outputs.tf` (outputs `api_gateway_url`, `dynamodb_table_names`, `sqs_queue_url`)
  - **Performance & Compliance Automation Scripts:**
    - `Q.4`: Create/run performance & bundle verification script checking Lambda cold starts (`p50`/`p95` < 2s), right-sized Lambda memory in `infra/lambdas.tf`, API latency `p95 < 500ms`, and frontend main bundle `< 500KB`.
    - `Q.10`: Create/run `scripts/compliance_audit_report.py` to auto-generate the **Blueprint Compliance Audit Report** summarizing Modules `A–Q` & `MS-01–MS-05` task completion, security gates, and performance metrics.
  - **Upgrade / Create GitHub Workflows:**
    - Modify `.github/workflows/deploy.yml` (or split into `ci.yml`): Node 20 `npm ci` + ESLint + `npm run build` (`< 500KB` bundle check), Python `pytest` (running `scripts/test_d2_isolation_suite.py` + `services/tests/smoke_test.py` + `agent-worker` tests), `terraform fmt -check` + `terraform validate`, `Q.10` Blueprint Audit generation, and Trivy filesystem/IaC/container vulnerability scan.
    - Create `.github/workflows/aws-deploy.yml`: manual `workflow_dispatch` using AWS OIDC (`permissions: id-token: write`, zero long-lived AWS keys) running `terraform apply -auto-approve` and outputting live `API_BASE` URL.
    - Create `.github/workflows/aws-destroy.yml`: manual `workflow_dispatch` (with safety confirmation input `"DESTROY"`) using AWS OIDC running `terraform destroy -auto-approve` to guarantee ₹0 idle AWS cost.
- **DynamoDB Tables / API Routes:** 100% parity lock between `infra/dynamodb.tf` and `services/seed_local_db.py` (explicitly verifying `cg_policy_history`, `cg_market_data`, `cg_approvals`, `cg_saas_admin_logs`, and all Stage 3 tables), and 100% route parity between `infra/apigw.tf` and `services/local_gateway.py`.
- **Mandatory Pass/Fail Verification Gate:**
  - `terraform init -backend=false` + `terraform validate` + `terraform fmt -check` all exit `0`.
  - Schema parity check script confirms **0 mismatches** between `infra/dynamodb.tf` and `services/seed_local_db.py` (including `cg_policy_history` and `cg_market_data`).
  - `Q.4` performance & bundle size check passes (`main` bundle `< 500KB`, Lambda memory right-sized, API `p95 < 500ms` under local load test).
  - `Q.10` auto-generated **Blueprint Compliance Audit Report** outputs `100%` completion across Modules `A–Q` and NexusOps `MS-01–MS-05`.
  - GitHub Actions **CI Workflow** passes green on push (Frontend build, D.2 Multi-Tenant Isolation test, Python tests, Terraform validate, Trivy scan).

---

### Stage 6 — Live AWS End-to-End Verification, Vercel Launch & Portfolio Polish
- **Exact Objective:** Validate the complete platform on a live fresh AWS account using the Stage 5 OIDC `Deploy` workflow, verify every real AWS cloud integration, deploy the Always-Live Demo frontend on Vercel, tear down live AWS cleanly for ₹0 idle spend, and polish repository documentation for portfolio presentation.
- **Blueprint / Scale-Up Task IDs:** Production Live AWS Acceptance & Portfolio Release Gate.
- **Exact Files to Create / Modify:**
  - **Modify:** `README.md` (architecture diagram, 3 runtime modes guide, Docker quickstart, Vercel live demo URL, Terraform OIDC deploy/destroy instructions)
  - **Modify (if needed after live AWS checks):** minor env/CORS fixes uncovered during live smoke check
- **6-Point Live AWS End-to-End Verification Checklist (After `aws-deploy.yml`):**
  1. **Live SES Email Delivery:** Sign up / trigger Forgot Password -> verify real 6-digit OTP email arrives in Gmail via AWS SES.
  2. **Live Cross-Account STS + Security Posture:** Configure target AWS IAM Role ARN + ExternalId in `Connections` -> run `GET /security` & `POST /security/scan` -> confirm real IAM/EC2/S3 findings populate without mock fallback.
  3. **Live Cost Explorer & Free-Tier Tracking:** Call `/billing` and `/free-tier` -> verify real Cost Explorer MTD spend & free-tier quota telemetry render on `Dashboard.js`.
  4. **Live VPC/Subnet/SG Topology Graph:** Trigger `POST /topology/collect` + open `src/pages/Topology.js` -> verify real AWS VPC, Subnets, EC2 instances, and Security Groups render in the D3 interactive graph.
  5. **Live Agentic AI -> Gemini Pro -> Jira -> Approval -> Execution:** Inject metric anomaly -> verify `agent-worker` runs `IsolationForest` -> Gemini Pro generates Terraform fix -> real Jira Cloud ticket created -> appears in `/approvals` -> Admin clicks Approve -> safe execution runs & logs immutably in `cg_audit_trail`.
  6. **Zero-Cost Teardown (`aws-destroy.yml`):** Trigger `Destroy` GitHub Actions workflow (`DESTROY`) and verify `terraform destroy` completes with zero lingering DynamoDB/Lambda/APIGW/SQS resources (₹0 idle AWS cost).
- **Vercel Launch:**
  - Connect GitHub repo to Vercel with `REACT_APP_API_BASE` left blank (activating Mode A Always-Live Portfolio Demo Mode by default) and `vercel.json` handling SPA client routes (`/dashboard`, `/security`, `/topology`, `/cicd`, `/healer`, `/approvals`, `/admin`, etc.).
- **Mandatory Pass/Fail Verification Gate:**
  - All 6 Live AWS checklist items pass and are captured in verification evidence before running `Destroy`.
  - `aws-destroy.yml` finishes cleanly with zero remaining billable resources.
  - Public Vercel deployment loads `/` and deep routes directly, One-Click Demo Login works on every route including all 4 Stage 3/4 modules, and `README.md` links cleanly.

---

## Section 5 — Complete `.env.example` Reference Table

| Mode Group | Environment Variable | Example / Default Value | Required Where | Purpose |
|---|---|---|---|---|
| **Vercel Demo Mode (Mode A)** | `REACT_APP_API_BASE` | *(blank)* | Vercel / Frontend build | When empty (or `cg_demo_mode=true` in `localStorage`), `isDemoModeActive()` enables `demoInterceptor.js` for 24/7 zero-backend demo mode. |
| **Vercel / Frontend Shared** | `REACT_APP_DEFAULT_ACCOUNT_ID` | `demo-account-001` | Frontend build (`src/config/api.js`) | Fallback display/ARN parse account ID when no live AWS connection is selected. |
| **Vercel / SPA Routing** | *(File: `vercel.json`)* | `/(.*) -> /index.html` | Vercel deployment | Ensures direct deep-link routes never 404 on static hosting. |
| **Local Docker + Floci (Mode B)** | `REACT_APP_API_BASE` | `http://localhost:8000` | `docker-compose.yml` (`frontend` build arg) | Routes React `fetch` calls to local FastAPI gateway when Demo Mode toggle is off. |
| **Local Docker + Floci (Mode B)** | `AWS_ENDPOINT_URL` | `http://floci:4566` | `docker-compose.yml` (`backend`, `agent-worker`) | Directs `services/shared/aws_clients.py` to local Floci emulator; enables stdout OTP logging in `auth_service_code`. |
| **Local Docker + Floci (Mode B)** | `AWS_REGION` | `us-east-1` | `backend`, `agent-worker` | Default AWS region passed to `boto3`. |
| **Local Docker + Floci (Mode B)** | `AWS_ACCESS_KEY_ID` / `AWS_SECRET_ACCESS_KEY` | `test` / `test` | `backend`, `agent-worker` | Dummy credentials required by `boto3` when targeting Floci (`:4566`). |
| **Local Docker + Floci (Mode B)** | `PYTHONPATH` | `/app/services` | `backend` container | Allows all service Lambdas to resolve `shared/aws_clients.py`, `rbac_utils.py`, and shared helpers cleanly. |
| **Backend App Config (Modes B & C)** | `JWT_SECRET` | `<32+ char secret>` | `backend` / AWS Lambdas | Signs and verifies HS256 JWT access tokens & session tokens in `auth_service_code` & `rbac_utils.py`. |
| **Backend App Config (Modes B & C)** | `DEFAULT_ENVELOPE_KEY` | `<32-byte key>` | `backend` / AWS Lambdas | Symmetric fallback envelope key in `encryption_utils.py` / `aws_clients.py` when KMS is emulated. |
| **Backend App Config (Modes B & C)** | `APP_BASE_URL` | `http://localhost:3000` *(or Vercel/prod URL)* | `backend` / AWS Lambdas | Base URL used when generating invite and recovery links. |
| **Backend App Config (Modes B & C)** | `SES_SENDER_EMAIL` | `noreply@cloudguardian.local` *(verified email in Mode C)* | `backend` / AWS Lambdas | Verified sender address for SES OTP, invite, and alert emails. |
| **Backend App Config (Modes B & C)** | `DEFAULT_ADMIN_EMAIL` | `admin@cloudguardian.local` | `seed_local_db.py` | Default seeded `SUPEROWNER` email in Floci local mode. |
| **Backend App Config (Modes B & C)** | `DEFAULT_TENANT_ID` | `demo-org-001` | `aws_clients.py`, `seed_local_db.py` | Default local seeded tenant identifier. |
| **Backend App Config (Modes B & C)** | `DEFAULT_ACCOUNT_ID` | `demo-account-001` | `aws_clients.py`, `local_gateway.py` | Default sandbox AWS account ID fallback. |
| **Backend App Config (Modes B & C)** | `DEFAULT_INSTANCE_ID` | `i-localdemo00000001` | `aws_clients.py`, `seed_local_db.py` | Default sandbox EC2 instance ID seeded in `cg_settings`. |
| **Backend App Config (Modes B & C)** | `SNS_TOPIC_ARN` | *(empty locally; TF output in Mode C)* | `backend` / AWS Lambdas | Target SNS topic ARN for security & control alerts. |
| **Agent Worker & Jira (Stage 4)** | `GEMINI_API_KEY` | `<Google AI Studio key>` | `agent-worker` | Authorizes Google AI Studio Gemini Pro root-cause triage & Terraform/CLI fix synthesis. |
| **Agent Worker & Jira (Stage 4)** | `JIRA_BASE_URL` | `https://your-org.atlassian.net` | `agent-worker` | Jira Cloud tenant base URL for REST v3 issue creation. |
| **Agent Worker & Jira (Stage 4)** | `JIRA_EMAIL` | `<jira-bot-email>` | `agent-worker` | Atlassian account email paired with Jira API token. |
| **Agent Worker & Jira (Stage 4)** | `JIRA_API_TOKEN` | `<Atlassian API token>` | `agent-worker` | Jira Cloud REST API authentication token. |
| **Agent Worker & Jira (Stage 4)** | `JIRA_PROJECT_KEY` | `CGOPS` | `agent-worker` | Target Jira project key for AI-triaged incident tickets. |
| **AWS Production & OIDC (Mode C)** | `TF_VAR_aws_region` | `us-east-1` | GitHub Actions / Terraform | Target AWS region for modular `infra/*.tf` provisioning. |
| **AWS Production & OIDC (Mode C)** | `TF_VAR_ses_sender_email` | `<verified-email@domain>` | GitHub Actions / Terraform | Verified SES email provisioned by `infra/sns_ses.tf`. |
| **AWS Production & OIDC (Mode C)** | `TF_VAR_jwt_secret` | `<GitHub Secret>` | GitHub Actions / Terraform | Passed securely into Lambda environment variables (never committed). |
| **AWS Production & OIDC (Mode C)** | `AWS_ROLE_TO_ASSUME` *(OIDC)* | `arn:aws:iam::<acct>:role/GitHubActionsOIDC` | GitHub Actions Secrets | Short-lived OIDC role assumed via `id-token: write` for `aws-deploy.yml` & `aws-destroy.yml` (zero static IAM keys). |
| **AWS Production & OIDC (Mode C)** | `GITHUB_WEBHOOK_SECRET` | `<webhook-secret>` | `cicd_dora_lambda` | Validates HMAC signature on incoming GitHub Actions webhook payloads (`MS-05`). |

---

## Section 6 — Final Acceptance Checklist (Definition of Done)

### 6.1 Mode A — Always-Live Vercel Portfolio Demo Mode
- [ ] `REACT_APP_API_BASE` blank activates Demo Mode automatically; One-Click Demo Login works on `/` (`Login.js`).
- [ ] All direct routes (`/dashboard`, `/security`, `/alerts`, `/sessions`, `/audit`, `/approvals`, `/api-keys`, `/settings`, `/admin`, `/profile`, `/topology`, `/cicd`, `/healer`, `/service-health`) load directly on Vercel without 404s (`vercel.json`).
- [ ] Every interactive workflow (including Approvals with Gemini/Jira previews, Governance rollback, B.8/O Admin Command Center, all 10 Profile Career Command Center tabs, Topology D3 zoom/diff, DORA Risk Gauge, Incident Kanban, and live event toast stream) functions cleanly with realistic fixtures and zero network/console errors.

### 6.2 Mode B — Local-First Docker + Floci Mode
- [ ] Single command `docker compose up -d --build` starts `floci` (`:4566`), `backend` (`:8000`), `frontend` (`:3000`), and `agent-worker` with zero manual setup steps.
- [ ] `services/seed_local_db.py` creates all standardized DynamoDB tables cleanly and prints local admin login credentials (`admin@cloudguardian.local` / `Admin@12345`).
- [ ] `python services/tests/smoke_test.py` and `pytest` (`scripts/test_d2_isolation_suite.py`, `safety_floor.py`, `agent-worker` tests) pass 100%.
- [ ] Non-root `agent-worker` detects synthetic anomaly via `IsolationForest`, generates root-cause + Terraform patch via Gemini, creates Jira/dry-run ticket, queues action in `cg_approvals`, respects `safety_floor.py` on `env=prod`/RDS, executes approved non-prod action, and records immutable audit entry in `cg_audit_trail`.
- [ ] Clicking **"One-Click Demo Login"** from `http://localhost:3000` switches cleanly into Demo Mode via dynamic `isDemoModeActive()`.

### 6.3 Mode C — Live AWS Modular Terraform + OIDC Production Mode
- [ ] Zero occurrences of hardcoded AWS Account IDs, EC2 IDs, ARNs, secrets, or `localhost` URLs in `src/`, `services/`, `agent-worker/`, and `infra/`.
- [ ] Schema parity verified 1:1 between `infra/dynamodb.tf` (all tables including `cg_policy_history` and `cg_market_data` + PITR enabled) and `services/seed_local_db.py`.
- [ ] `Q.4` performance/bundle checks and `Q.10` Blueprint Compliance Audit Report pass (`100%`), and GitHub Actions CI passes ESLint, Node 20 build, Python `pytest` + `D.2` tenant isolation gate, `terraform validate`, and Trivy scan.
- [ ] Manual OIDC `Deploy` provisions complete AWS environment cleanly; all 6 Live AWS verification items (SES OTP, STS AssumeRole + Security Scan, Cost Explorer, Live VPC Topology, Live Anomaly -> Gemini -> Jira -> Approval -> Audit, and Teardown) pass.
- [ ] Manual OIDC `Destroy` removes all provisioned resources cleanly, confirming **₹0 lingering/idle AWS spend**.
