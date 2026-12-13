# Cloud Guardian AI — Master Self-Driving Execution Playbook

> **Playbook Purpose:** Atomic, dependency-ordered task-by-task execution manual implementing 100% of [FINAL_MASTER_BLUEPRINT.md](FINAL_MASTER_BLUEPRINT.md) (Cloud Guardian Scale-Up V3 **Modules A–Q** + Agentic AI Worker + Modular Terraform & OIDC CI/CD + Vercel/AWS Launch).

---

## SECTION 0 — AUTONOMOUS EXECUTION & PING PROTOCOL (BINDING RULES)

Whenever the user instructs **"Execute next task"** or **"PASS, proceed"**, Antigravity MUST obey every rule below without exception:

1. **One Mini-Task Only:**
   - Locate the **first** unchecked `[ ]` Task ID in **Section 3 (Master Progress Tracker Table)** and execute **ONLY that single Mini-Task**.
   - **NEVER** jump ahead, batch multiple Mini-Tasks, or pre-implement future tasks.
2. **Strict Golden Rules (Zero Compromise):**
   - **Zero Hardcoded Cloud Identities or Local URLs:** Zero hardcoded AWS Account IDs, EC2 Instance IDs, IAM/SNS/KMS ARNs, personal emails, JWT/encryption secrets, or `http://localhost:3000` strings anywhere in `src/`, `services/`, `agent-worker/`, or `infra/`.
   - **Single AWS SDK Factory:** Every AWS SDK call (`boto3.client` / `boto3.resource`) and DynamoDB `Decimal` JSON serialization MUST go strictly through `services/shared/aws_clients.py` (`get_client`, `get_resource`, `json_default`).
   - **Single Canonical RBAC Module:** Never duplicate `rbac_utils.py` inside service folders; import strictly from the single canonical `services/rbac_utils.py`.
   - **1:1 Schema Lock:** Keep `services/seed_local_db.py`, Python Lambda handlers, and `infra/dynamodb.tf` Partition Keys (`PK`), Sort Keys (`SK`), and GSIs 100% locked 1:1.
   - **UI & Always-Live Demo Mode Integrity:** Preserve the dark navy Tailwind UI and `src/layouts/MainLayout.js` sidebar layout. Update `src/mocks/demoInterceptor.js` on every new/changed route or page so Vercel Demo Mode (`Mode A`) never breaks.
   - **Truthfulness & Cost Safety:** Only mark checks passing if executed and observed after the final edit; never create or leave billable AWS resources outside explicit OIDC Deploy/Destroy test windows.
3. **Mandatory End-of-Task Ping Protocol:**
   - Rebuild/restart impacted Docker containers (`docker compose up -d --build backend` / `frontend` / `agent-worker`) and run the task's **Automated Check** (`smoke_test.py` / `pytest` / `npm run build` / `terraform validate`).
   - Mark the task `[x]` in **Section 2** and **Section 3** of `docs/MASTER_EXECUTION_PLAYBOOK.md` **ONLY AFTER** all automated checks pass.
   - **STOP IMMEDIATELY** and output this exact response format:

```text
✅ TASK <ID> COMPLETE — <Task Name>
📋 What was built: <exact files created/modified, DynamoDB tables, and routes>
🤖 Automated Check: <exact smoke_test.py / pytest / npm run build command & observed result>
🧪 Manual Verification Steps (For You):
   1. <Exact browser URL / button / form check in http://localhost:3000 or PowerShell command>
   2. <Expected UI output or Floci DynamoDB persistence verification>
   3. <Demo Mode / Edge case quick check>
⏭️ Next Task: <Next Task ID> — <Next Task Name>
⏸️ Waiting for your "PASS, proceed" (or report any issue) before starting the next task.
```

---

## SECTION 1 — COMPLETED BASELINE (LOCKED — DO NOT REDO)

- `[x] DONE` **Step 1 Retrofit:** Cleaned 80+ legacy files, completed `docs/PIN_TO_PIN_AUDIT.md`, centralized `services/shared/aws_clients.py` + `json_default` + `services/requirements.txt`, consolidated canonical `services/rbac_utils.py`, eliminated hardcoded AWS Account/EC2/ARN/secret/localhost strings, standardized 29 DynamoDB tables in `services/seed_local_db.py`, configured dynamic `isDemoModeActive()` + `src/mocks/demoInterceptor.js`, and stood up Node 20 Nginx (`:3000`) + FastAPI (`:8000`) + Floci (`:4566`) in `docker-compose.yml`.
- `[x] DONE` **Stage 1 Automated Local Smoke Test:** Built `services/tests/smoke_test.py`, fixed `SUPEROWNER`/`OWNER` role hierarchy in `services/rbac_utils.py`, fixed `GET /sessions` token-email fallback, eliminated DynamoDB `Decimal` JSON serialization 500s across 5 services, achieved **27/27 PASS** against `http://localhost:8000`, and verified `npm run build` exits with code `0`.

---

## SECTION 2 — COMPLETE TASK-BY-TASK EXECUTION ROADMAP

---

### Phase 2A — Missing Handlers + Scale-Up Modules M & N

#### Task 2A.1 — Approvals Service (`Module M.8`)
| Field | Specification |
|---|---|
| **Task ID** | `2A.1` |
| **Task Name** | Approvals Service (`Module M.8` — Universal Change Approval Workflow Engine) |
| **Status** | `[x]` |
| **Exact Source / Reference** | `docs/scale up implementation_plan` §`M.8` (L982–L1019); `docs/FINAL_MASTER_BLUEPRINT.md` §`Stage 2`; `src/pages/Approvals.js`; `src/mocks/demoInterceptor.js` |
| **Exact Target Files & DynamoDB Tables** | **Create:** `services/approvals_service_lambda/lambda_function.py`<br>**Modify:** `services/local_gateway.py`, `services/seed_local_db.py`, `src/mocks/demoInterceptor.js`, `services/tests/smoke_test.py`<br>**Table:** `cg_approvals` (`PK=tenantId`, `SK=approvalId`) |
| **Exact Implementation Spec** | 1. Add `cg_approvals` (`PK=tenantId`, `SK=approvalId`) to `services/seed_local_db.py` (with 2 seeded sample `PENDING`/`APPROVED` items for `demo-org-001`).<br>2. Implement `services/approvals_service_lambda/lambda_function.py` using `@require_role("VIEWER")` for `GET /approvals?status=PENDING\|ALL`, `@require_role("ENGINEER")` for `POST /approvals`, and `@require_role("ADMIN")` for `POST /approvals/{id}/approve` and `POST /approvals/{id}/reject`.<br>3. Enforce status state machine (`PENDING -> APPROVED / REJECTED / EXECUTED`), 48h `expiresAt`, prevent self-approval if `requestedBy == approver` unless `SUPEROWNER`, and write immutable audit entries to `cg_audit_trail` on create/approve/reject.<br>4. Register `/approvals` prefix in `services/local_gateway.py` and keep `src/mocks/demoInterceptor.js` aligned with live response fields. |
| **Automated Check** | Rebuild `backend` container (`docker compose up -d --build backend`), add `/approvals` create -> list -> approve CRUD checks to `services/tests/smoke_test.py`, confirm `smoke_test.py` passes 100%, and `npm run build` exits `0`. |
| **Manual Verification Steps (For You)** | 1. Open `http://localhost:3000` and log in as `admin@cloudguardian.local` / `Admin@12345`.<br>2. Navigate to **Approvals** (`/approvals`) and confirm seeded pending approval requests render from Floci (not static error).<br>3. Click **Approve** or **Reject** on a pending request, refresh the page, and confirm the updated status persists in **Approvals** and an entry appears in **Audit Trail** (`/audit`).<br>4. Test **One-Click Demo Login** on `/` and open `/approvals` to verify Demo Mode still renders cleanly. |

---

#### Task 2A.2 — Governance & Policy Rollback (`Module M.1–M.6`)
| Field | Specification |
|---|---|
| **Task ID** | `2A.2` |
| **Task Name** | Governance Service & Policy Rollback (`Module M.1–M.6`) |
| **Status** | `[x]` |
| **Exact Source / Reference** | `docs/scale up implementation_plan` §`M.1–M.6` (L911–L962); `src/components/GovernanceSettings.js`; `src/components/NotificationChannels.js`; `src/pages/Settings.js`; `services/settings-service/lambda_function.py` |
| **Exact Target Files & DynamoDB Tables** | **Create:** `services/governance_service_lambda/lambda_function.py`<br>**Modify:** `services/settings-service/lambda_function.py`, `src/pages/Settings.js`, `services/local_gateway.py`, `services/seed_local_db.py`, `src/mocks/demoInterceptor.js`, `services/tests/smoke_test.py`<br>**Tables:** `cg_governance_policies` (`PK=tenantId`, `SK=service`), `cg_policy_history` (`PK=tenantId`, `SK=timestamp`) |
| **Exact Implementation Spec** | 1. Add `cg_policy_history` (`PK=tenantId`, `SK=timestamp`) to `services/seed_local_db.py` (locking `cg_governance_policies` strictly to `PK=tenantId, SK=service`).<br>2. Build `services/governance_service_lambda/lambda_function.py` handling `GET /governance`, `POST /governance` (saves per-service thresholds `securityRiskThreshold`, `costRiskThreshold`, `performanceRiskThreshold`, `availabilityRiskThreshold`, `conditionLogic: ALL` compound rules, `workingHoursPolicy`, and `_notifications` prefs while recording history snapshot to `cg_policy_history`), `GET /governance/history`, and `POST /governance/rollback`.<br>3. Update `services/settings-service/lambda_function.py` to support `POST /settings/rollback?service=...&to=...` restoring exact prior snapshots from `cg_policy_history` and preserving `cg_settings` `update_item` safety.<br>4. Update `src/pages/Settings.js` with `M.2` (4 independent risk sliders), `M.3` (multi-condition `ALL` rule builder), `M.4` (rollback button & history selector), and `M.5` (working-hours policy window), matching the dark navy UI and updating `demoInterceptor.js`. |
| **Automated Check** | Rebuild `backend` & `frontend`, extend `smoke_test.py` to test `POST /governance` -> `GET /governance/history` -> `POST /settings/rollback`, run `py services/tests/smoke_test.py` (100% PASS) and `npm run build` (exit `0`). |
| **Manual Verification Steps (For You)** | 1. Open `http://localhost:3000/settings` after local login.<br>2. Adjust the 4 category threshold sliders (Security, Cost, Performance, Availability), add a multi-condition automation rule (`ALL` logic), set working hours (e.g., 09:00–18:00), and click **Save**.<br>3. Open Policy History and click **Rollback** to restore the previous snapshot; refresh and verify the previous slider/rule values are restored from Floci.<br>4. Switch to **One-Click Demo Login** and verify `Settings` / `GovernanceSettings` tabs work without console errors. |

---

#### Task 2A.3 — Discovery/Advisor Lambdas + Scan Cooldown (`M.7`) + Emergency Center (`M.9`) + Audit Export (`A.10`)
| Field | Specification |
|---|---|
| **Task ID** | `2A.3` |
| **Task Name** | Discovery/Advisor Lambda Entrypoints, Scan Cooldown (`M.7`), Emergency Center (`M.9`) & Audit Export (`A.10`) |
| **Status** | `[x]` |
| **Exact Source / Reference** | `docs/scale up implementation_plan` §`A.10` (L221–L225), §`M.7` (L963–L981), §`M.9` (L1020–L1046); `services/discovery_service.py`; `services/universal_advisor_service.py`; `services/security_service_lambda/lambda_function.py`; `services/audit_service_code/lambda_function.py`; `src/pages/Settings.js`; `src/pages/AuditTrail.js` |
| **Exact Target Files & DynamoDB Tables** | **Modify:** `services/discovery_service.py`, `services/universal_advisor_service.py`, `services/security_service_lambda/lambda_function.py`, `services/audit_service_code/lambda_function.py`, `services/local_gateway.py`, `services/seed_local_db.py`, `src/pages/Settings.js`, `src/mocks/demoInterceptor.js`, `services/tests/smoke_test.py`<br>**Table:** `cg_scan_jobs` (`PK=tenantId`, `SK=jobId`) |
| **Exact Implementation Spec** | 1. Add `cg_scan_jobs` (`PK=tenantId`, `SK=jobId`) to `services/seed_local_db.py`.<br>2. Add standalone `lambda_handler(event, context)` (with `@require_role("VIEWER")` + optional DB persistence to `cg_resource_metadata` / `cg_advisor_findings`) to both `services/discovery_service.py` and `services/universal_advisor_service.py`, so they are AWS Lambda deployable while keeping `local_gateway.py` working.<br>3. In `services/security_service_lambda/lambda_function.py`: handle `GET /security/posture`, `POST /security/scan` (enforce **1-hour per-tenant cooldown** returning HTTP `429` + `retryAfter` seconds and logging `DEEP_INTEGRITY_SCAN` to `cg_audit_trail`), `GET /security/scan/{jobId}` (returns progress/status from `cg_scan_jobs`), and `POST /emergency/action` (`M.9`: creates an `EMERGENCY_ACTION` request in `cg_approvals` via `approvals_service_lambda` / `cg_approvals` table).<br>4. In `services/audit_service_code/lambda_function.py`: support `GET /audit?export=true&format=csv\|json` and `GET /audit/export?format=csv\|json&from=&to=` returning properly formatted CSV (`text/csv`) or JSON downloads.<br>5. Wire cooldown timer display (`retryAfter`) in `src/pages/Settings.js` and update `demoInterceptor.js`. |
| **Automated Check** | Run `py services/tests/smoke_test.py` verifying `/discovery`, `/advise`, `/security/posture`, `/security/scan` (202/200 first call, 429 on immediate repeat), `/emergency/action`, and `/audit/export?format=csv`; confirm `npm run build` exits `0`. |
| **Manual Verification Steps (For You)** | 1. Open `http://localhost:3000/settings` -> Security sub-section and click **Run Full Scan Now**.<br>2. Verify progress completes and immediately click again to confirm the cooldown block (`429` / `"Next scan available in ... min"`).<br>3. Trigger an Emergency Action in Settings and confirm a new `EMERGENCY_ACTION` ticket appears in **Approvals** (`/approvals`).<br>4. Open **Audit Trail** (`/audit`) and click **Export CSV** -> verify a `.csv` file downloads cleanly. |

---

#### Task 2A.4 — Production Safety Floor & Autonomous Optimization Engine (`Module N.1–N.4`)
| Field | Specification |
|---|---|
| **Task ID** | `2A.4` |
| **Task Name** | Production Safety Floor (`N.2`) & Autonomous Optimization Engine (`N.1, N.3–N.4`) |
| **Status** | `[x]` |
| **Exact Source / Reference** | `docs/scale up implementation_plan` §`N.1–N.4` (L1049–L1091); `services/control-service/lambda_function.py`; `src/pages/Settings.js`; `src/mocks/demoInterceptor.js` |
| **Exact Target Files & DynamoDB Tables** | **Create:** `services/safety_floor.py`, `services/optimization_engine_lambda/lambda_function.py`, `services/tests/test_optimization_safety.py`<br>**Modify:** `services/control-service/lambda_function.py`, `services/local_gateway.py`, `src/mocks/demoInterceptor.js`, `services/tests/smoke_test.py`<br>**Tables:** Uses `cg_governance_policies`, `cg_approvals`, `cg_audit_trail`, `cg_alerts`, `cg_settings` |
| **Exact Implementation Spec** | 1. Create `services/safety_floor.py` implementing hard-coded non-overridable guardrails: `is_safe_for_level3(resource)` and `validate_action(resource, action)` returning `(allowed: bool, reason: str)`. Strictly block `tags.env` in `("prod", "production")`, `resourceType` in `("RDS_CLUSTER", "RDS_INSTANCE", "DYNAMODB_TABLE", "S3_BUCKET")`, `hasCustomerData == True`, or `tags.protected == "true"`.<br>2. Integrate `safety_floor.validate_action` into `services/control-service/lambda_function.py` (`POST /stop`).<br>3. Build `services/optimization_engine_lambda/lambda_function.py` handling `POST /optimize/evaluate` and `GET /optimize/recommendations`:<br>   - Evaluates compound `conditionLogic: "ALL"` rules (`M.3`/`N.3`) against resource metrics.<br>   - Checks `workingHoursPolicy` (`M.5`) — skips Level 2/3 execution during peak window.<br>   - Supports **Level 1** (`LEVEL_1_NOTIFY` -> log/alert), **Level 2** (`LEVEL_2_APPROVAL` -> create `AUTOMATION_EXECUTE` in `cg_approvals`), and **Level 3** (`LEVEL_3_AUTO` -> enforces `safety_floor.py` and logs to `cg_audit_trail`).<br>   - Supports **N.4 Extended Action Targets**: `EC2_STOP`, `RDS_STOP_START`, `EBS_SNAPSHOT_FLAG`, `UNUSED_EIP_FLAG`, and `LAMBDA_CONCURRENCY_REDUCE`.<br>4. Register `/optimize/*` in `services/local_gateway.py` and add unit tests in `services/tests/test_optimization_safety.py`. |
| **Automated Check** | Run `pytest services/tests/test_optimization_safety.py` (inside `backend` container or Python env) proving `env=prod`/`production`, RDS, and `protected=true` are blocked; run `py services/tests/smoke_test.py` (100% PASS); `npm run build` exits `0`. |
| **Manual Verification Steps (For You)** | 1. Run `docker compose exec backend python -m pytest tests/test_optimization_safety.py -v` and confirm all Safety Floor & Level 1/2/3 tests pass.<br>2. Send an optimization evaluation request (`POST /optimize/evaluate`) with a `LEVEL_2_APPROVAL` EBS/Lambda candidate via curl/Swagger (`http://localhost:8000/docs`) and confirm a pending item appears in **Approvals** (`/approvals`).<br>3. Send an optimization evaluation targeting an `env=production` or `RDS_INSTANCE` resource at Level 3 and confirm the API blocks auto-execution with explicit Safety Floor reason. |

---

### Phase 2B — SUPEROWNER Command Center (`B.8`) + Full SaaS Admin Control Plane (`Module O.1–O.14`)

#### Task 2B.1 — SUPEROWNER Command Center (`B.8`) & Tenant Kill Switch (`O.1–O.2, O.14`)
| Field | Specification |
|---|---|
| **Task ID** | `2B.1` |
| **Task Name** | SUPEROWNER Command Center (`B.8`), Platform Health (`O.1–O.2`) & Tenant Kill Switch (`O.14`) |
| **Status** | `[x]` |
| **Exact Source / Reference** | `docs/scale up implementation_plan` §`B.8` (L271–L276), §`O.1–O.2` (L1098–L1107), §`O.14` (L1198–L1200); `services/admin_service_code/lambda_function.py`; `services/rbac_utils.py` |
| **Exact Target Files & DynamoDB Tables** | **Modify:** `services/admin_service_code/lambda_function.py`, `services/rbac_utils.py`, `services/seed_local_db.py`, `services/tests/smoke_test.py`<br>**Tables:** `cg_tenants`, `cg_tenant_members`, `cg_users`, `cg_sessions`, `cg_saas_admin_logs` (`PK=actorEmail`, `SK=timestamp`) |
| **Exact Implementation Spec** | 1. Add `cg_saas_admin_logs` (`PK=actorEmail`, `SK=timestamp`) to `services/seed_local_db.py` (with `status: "ACTIVE"` on `cg_tenants` demo record and optional TTL attribute `expiresAt`).<br>2. Update `services/rbac_utils.py` inside `require_role` / `require_min_role`: query `cg_tenants.status`; if `status == "SUSPENDED"`, immediately return **HTTP `403 Account Suspended`** across all protected routes (exempting `SUPEROWNER` recovery/admin control routes so the admin can re-activate).<br>3. Add `B.8` + `O.1–O.2` + `O.14` endpoints in `services/admin_service_code/lambda_function.py` (all wrapped with `log_admin_action()` writing to `cg_saas_admin_logs`):<br>   - `GET /admin/platform-health`: tenant isolation check status, API latency/error summary, active tenant counts.<br>   - `GET /admin/tenants`: hierarchical Tenant -> Teams -> Nested Users tree with live quota/usage metrics (`accounts`, `resources`, `alerts`, `sessions`) and zero decrypted customer AWS credentials.<br>   - `POST /admin/tenant-quota`: manual quota limit override (`maxAccounts`, `maxResources`, `maxAlerts`, `maxSessions`).<br>   - `POST /admin/tenant-plan`: 1-click plan switch (`Free` / `Pro` / `Enterprise`, updating quotas).<br>   - `POST /admin/tenant-status`: Kill Switch (`suspend` / `activate`); suspending sets `status=SUSPENDED` and revokes active `cg_sessions` for that tenant. |
| **Automated Check** | Rebuild `backend`, run `smoke_test.py` testing `/admin/platform-health`, `/admin/tenants`, `/admin/tenant-quota`, `/admin/tenant-plan`, and suspend -> `403` verification -> reactivate flow on a disposable test tenant; confirm 100% PASS. |
| **Manual Verification Steps (For You)** | 1. Call `GET http://localhost:8000/docs` -> test `GET /admin/tenants` and `GET /admin/platform-health` with your JWT token.<br>2. Verify `cg_saas_admin_logs` captures every admin API action in Floci.<br>3. Verify upgrading/downgrading plan and quota override reflect immediately on `GET /admin/tenants`. |

---

#### Task 2B.2 — Admin Intelligence & SRE APIs (`O.3–O.11`)
| Field | Specification |
|---|---|
| **Task ID** | `2B.2` |
| **Task Name** | SaaS Admin Intelligence, SRE Reliability, Reporting & SOC APIs (`O.3–O.11`) |
| **Status** | `[x]` |
| **Exact Source / Reference** | `docs/scale up implementation_plan` §`O.3–O.11` (L1108–L1188, L1205–L1220); `services/admin_service_code/lambda_function.py`; `services/rbac_utils.py` |
| **Exact Target Files & DynamoDB Tables** | **Modify:** `services/admin_service_code/lambda_function.py`, `services/rbac_utils.py`, `services/local_gateway.py`, `services/tests/smoke_test.py`<br>**Tables:** Reads `cg_predictions`, `cg_alerts`, `cg_audit_trail`, `cg_sessions`, `cg_tenants`, `cg_aws_connections`, `cg_saas_admin_logs` |
| **Exact Implementation Spec** | Add SaaS Admin endpoints inside `services/admin_service_code/lambda_function.py` enforcing O-level RBAC (`OWNER`, `ADMIN`, `SECURITY_ANALYST`, `SUPPORT`, `VIEW_ONLY`) + `log_admin_action()` (`90-day TTL`):<br>1. `GET /admin/ai-health` (`O.3`): per-model prediction count, avg confidence, false positive rate, 7-day trend, alert flags.<br>2. `GET /admin/incidents` (`O.4`): cross-tenant CRITICAL/HIGH alert aggregation; masks tenant IDs/names as `tenant_***` for `SUPPORT` / `VIEW_ONLY` roles.<br>3. `GET /admin/alert-trends` (`O.5`): top 5 alert types, avg resolution time, false positive rate, regional distribution.<br>4. `GET /admin/deployments` (`O.6`): active version metadata (env-driven SHA/tag), status, rollback availability, Lambda versions.<br>5. `GET /admin/reliability` (`O.7`): 30d uptime %, MTTR, error budget, SLA status (`ON_TARGET\|AT_RISK\|BREACHED`), p50/p95/p99 latency.<br>6. `POST /admin/reports/generate` (`O.8`): generates Daily Health / Weekly Security / Monthly Cost HTML/downloadable report payload (S3 presigned URL in AWS Mode C; inline HTML/data URL locally).<br>7. `GET /admin/user-analytics` (`O.9`): DAU/MAU, 7d/30d signups, high-risk session counts, MFA/connection adoption %.<br>8. `GET /admin/admin-audit` (`O.10`): **OWNER/SUPEROWNER only** (403 for others), returns `cg_saas_admin_logs` with 90-day TTL.<br>9. `GET /admin/security-overview` (`O.11`): cross-tenant masked SOC view + align `recent_alerts` key alongside `latest_alert` on `GET /admin`. |
| **Automated Check** | Rebuild `backend`, extend `smoke_test.py` covering `O.3` through `O.11` (including `SUPPORT` masking assertion and `OWNER`-only `/admin/admin-audit`), run `py services/tests/smoke_test.py` (100% PASS). |
| **Manual Verification Steps (For You)** | 1. Inspect responses for `GET /admin/ai-health`, `/admin/reliability`, `/admin/user-analytics`, and `/admin/security-overview` via Swagger UI (`http://localhost:8000/docs`).<br>2. Trigger `POST /admin/reports/generate` (`{"reportType": "DAILY_HEALTH"}`) and confirm structured HTML/report output returns HTTP 200.<br>3. Check `GET /admin/admin-audit` and confirm all previous admin calls are logged with `ttl` / expiry timestamp. |

---

#### Task 2B.3 — Broadcast (`O.13`), Impersonation (`O.12`), `Admin.js` + `MainLayout.js` UI Wiring & Phase 2 Gate
| Field | Specification |
|---|---|
| **Task ID** | `2B.3` |
| **Task Name** | Global Broadcast (`O.13`), Consent Impersonation (`O.12`), Admin/Layout UI Wiring & Phase 2 Gate |
| **Status** | `[x]` |
| **Exact Source / Reference** | `docs/scale up implementation_plan` §`O.12–O.13` (L1189–L1197, L1202–L1204); `src/pages/Admin.js`; `src/layouts/MainLayout.js`; `src/mocks/demoInterceptor.js` |
| **Exact Target Files & DynamoDB Tables** | **Modify:** `services/admin_service_code/lambda_function.py`, `src/pages/Admin.js`, `src/pages/Settings.js`, `src/layouts/MainLayout.js`, `src/mocks/demoInterceptor.js`, `services/local_gateway.py`, `services/tests/smoke_test.py` |
| **Exact Implementation Spec** | 1. Add `GET/POST /admin/broadcast` (`cg_settings` key `_platform_broadcast` with active flag, message, severity, author, timestamp) and `POST /admin/impersonate` (verifies `supportAccessGranted` consent flag in `cg_tenants`, issues masked read-only/debug impersonation JWT with `impersonatedBy` claim, logs to `cg_saas_admin_logs`). Add 24h **"Grant Support Access"** consent toggle in `src/pages/Settings.js`.<br>2. Update `src/layouts/MainLayout.js` to poll/read `GET /admin/broadcast` and render a dismissible global announcement banner above the workspace when active.<br>3. Upgrade `src/pages/Admin.js` (preserving existing dark navy KPI cards & chart layout) with additive tabs/panels for: **Hierarchical Tenants & Quotas (`B.8`)**, **Platform Health & SRE (`O.1, O.7`)**, **AI Health (`O.3`)**, **Incidents & SOC (`O.4, O.11`)**, **Alert Trends & Analytics (`O.5, O.9`)**, **Deployments & Reports (`O.6, O.8`)**, **Admin Audit (`O.10`)**, **Impersonation (`O.12`)**, and **Broadcast Composer (`O.13`)**, while fixing `recent_alerts` mapping.<br>4. Add full mock handlers for all `B.8` & `O.1–O.14` routes in `src/mocks/demoInterceptor.js`. |
| **Automated Check** | Rebuild `backend` and `frontend`, run `py services/tests/smoke_test.py` (100% PASS), run `npm run build` (exit `0`), verify zero hardcoded secrets/localhost URLs, commit and push Phase 2 (`git commit` + `git push`). |
| **Manual Verification Steps (For You)** | 1. Log in on `http://localhost:3000` and open **Admin** (`/admin`).<br>2. Explore the hierarchical Tenant tree, upgrade/downgrade plan, override a quota, and inspect SRE / AI Health / SOC / Reports tabs.<br>3. Type a test announcement in the **Global Broadcast** box and click **Send** -> verify the dismissible banner immediately appears at the top of the dashboard.<br>4. Test **Suspend / Activate** on a dummy tenant and test **One-Click Demo Login** on `/admin` to verify Vercel Demo Mode parity. |

---

### Phase 3.5 — Full Skills & Career Intelligence Engine (`Module P.1–P.13`)

#### Task 3.5.1 — Restore Archived Lambdas & Build Ingestion + Knowledge Graph (`P.1–P.4`)
| Field | Specification |
|---|---|
| **Task ID** | `3.5.1` |
| **Task Name** | Restore Archived Skill/Career/Roadmap Lambdas & Build Ingestion + Knowledge Graph (`P.1–P.4`) |
| **Status** | `[x]` |
| **Exact Source / Reference** | `docs/scale up implementation_plan` §`P.1–P.4` (L1223–L1261); `archive/skill_analysis_lambda/`, `archive/career_intelligence_lambda/`, `archive/course_recommendation_lambda/` |
| **Exact Target Files & DynamoDB Tables** | **Restore/Refactor into `services/`:** `services/skill_analysis_lambda/lambda_function.py`, `services/career_intelligence_lambda/lambda_function.py`, `services/course_recommendation_lambda/lambda_function.py`<br>**Create:** `services/profile_intelligence_lambda/lambda_function.py`<br>**Modify:** `services/local_gateway.py`, `services/seed_local_db.py`, `services/tests/smoke_test.py`<br>**Tables:** `cg_skill_profiles` (`PK=userId`), `cg_career_profiles` (`PK=userId`) |
| **Exact Implementation Spec** | 1. Move/refactor the 3 archived Lambdas (`skill_analysis_lambda`, `career_intelligence_lambda`, `course_recommendation_lambda`) from `archive/` into `services/`, rewriting all boto3 calls to use `services/shared/aws_clients.py` + `json_default` and `services/rbac_utils.py` (preserving tenant isolation via `tenantId`).<br>2. Build `services/profile_intelligence_lambda/lambda_function.py` covering `P.1–P.4`:<br>   - `POST/GET /profile/resume` (`P.1`): extracts text/skills/certifications/experience from uploaded PDF/DOCX or base64/text payload (uses AWS Textract in Mode C, deterministic local parser fallback offline) and stores `resumeData` in `cg_career_profiles`.<br>   - `POST /profile/github` (`P.2`): fetches public GitHub REST API user/repo data (languages, commit consistency, Terraform/CDK IaC, `.github/workflows`, Dockerfile maturity) with offline/rate-limit-safe fallback.<br>   - `POST /profile/linkedin` (`P.3`): manual paste NLP skill/role extractor.<br>   - `GET /profile/knowledge-graph` (`P.4`): merges AWS audit usage + Resume + GitHub + LinkedIn + Certifications into unified skill nodes `{skill, level, sources, verified, confidence, evidence}`; tags resume-only skills absent from GitHub/AWS as `CLAIMED_UNVERIFIED`.<br>3. Register `/skills`, `/career`, `/roadmap`, `/profile/resume`, `/profile/github`, `/profile/linkedin`, and `/profile/knowledge-graph` in `services/local_gateway.py`. |
| **Automated Check** | Rebuild `backend`, run `py services/tests/smoke_test.py` testing `/skills`, `/profile/resume`, `/profile/github`, `/profile/linkedin`, and `/profile/knowledge-graph` (`CLAIMED_UNVERIFIED` tagging verified), 100% PASS. |
| **Manual Verification Steps (For You)** | 1. In Swagger UI (`http://localhost:8000/docs`), call `POST /profile/resume` with sample skills (including one unverified skill like `Kubernetes` not on GitHub) and `POST /profile/linkedin`.<br>2. Call `GET /profile/knowledge-graph` and confirm skills merge across sources and `Kubernetes` is tagged `CLAIMED_UNVERIFIED`.<br>3. Call `GET /skills` and confirm backward-compatible response with `tenantId` isolation. |

---

#### Task 3.5.2 — Career V2 (`P.5`), Market (`P.6`), Mentor (`P.7`), Interview (`P.8`), Growth (`P.9`), Roadmap (`P.10`) & Progress/Certs (`P.11–P.13`)
| Field | Specification |
|---|---|
| **Task ID** | `3.5.2` |
| **Task Name** | Build Career Match V2, Market Intelligence (`cg_market_data`), Mentor, Interview Prep, Growth Loop, Roadmap & Achievements (`P.5–P.13`) |
| **Status** | `[x]` |
| **Exact Source / Reference** | `docs/scale up implementation_plan` §`P.5–P.13` (L1262–L1385); `services/profile_intelligence_lambda/`, `services/career_intelligence_lambda/`, `services/course_recommendation_lambda/` |
| **Exact Target Files & DynamoDB Tables** | **Create:** `services/market_intelligence_lambda/lambda_function.py`<br>**Modify:** `services/profile_intelligence_lambda/lambda_function.py`, `services/career_intelligence_lambda/lambda_function.py`, `services/course_recommendation_lambda/lambda_function.py`, `services/local_gateway.py`, `services/seed_local_db.py`, `services/tests/smoke_test.py`<br>**Table:** `cg_market_data` (`PK=roleId`, `SK=location`) |
| **Exact Implementation Spec** | 1. Add `cg_market_data` (`PK=roleId`, `SK=location`) to `services/seed_local_db.py` and seed realistic roles (`senior-devops`, `cloud-security-architect`, `platform-engineer`, `sre-lead`) across regions (`US`, `IN`, `EU`).<br>2. Implement `services/market_intelligence_lambda/lambda_function.py` (`GET /market/intelligence?targetRole=...&location=...`) (`P.6`).<br>3. Extend `services/career_intelligence_lambda/lambda_function.py` (`GET /career`, `P.5`) to read `cg_career_profiles` Knowledge Graph and return `matchPercent`, `strongSkills`, `weakSkills`, `missingSkills`, `salaryRange`, `prepTimeEstimate`, `applyLinks`, `knowledgeGraphBacked: true`, and `evidence`.<br>4. Extend `services/course_recommendation_lambda/lambda_function.py` (`GET /profile/roadmap` + `/roadmap`, `P.10`) for 3-cadence (`daily`, `weekly`, `monthly`, `basedOnVelocity`) rolling roadmaps.<br>5. Add `P.7` (`POST /profile/mentor-session` supporting 4 personas: `Cloud Architect`, `Security Engineer`, `DevOps Engineer`, `Recruiter`), `P.8` (`POST /profile/interview-prep`, `GET /profile/interview-sessions`), `P.9` (`POST /profile/verify-growth` updating verified skill confidence + career score + unlocking achievements), `P.11–P.12` (`GET /profile/learning-progress` with verified `COMMON`/`RARE`/`EPIC` achievements), and `P.13` (`POST /profile/certifications`) in `profile_intelligence_lambda`. |
| **Automated Check** | Rebuild `backend`, run `py services/tests/smoke_test.py` testing `P.5–P.13` (verify `matchPercent` changes after `POST /profile/verify-growth`, `cg_market_data` query succeeds, mentor & interview sessions persist), 100% PASS. |
| **Manual Verification Steps (For You)** | 1. Query `GET http://localhost:8000/market/intelligence?targetRole=senior-devops&location=US` in Swagger UI and verify seeded benchmark data.<br>2. Post to `/profile/mentor-session` (`persona: "Security Engineer"`) and `/profile/interview-prep` and inspect personalized responses.<br>3. Call `POST /profile/verify-growth?skill=Terraform` and confirm `GET /career` reflects updated `matchPercent` and unlocked achievement in `/profile/learning-progress`. |

---

#### Task 3.5.3 — Upgrade `Profile.js` into 10-Tab Career Command Center + Demo Mode + `D.2` Isolation Check
| Field | Specification |
|---|---|
| **Task ID** | `3.5.3` |
| **Task Name** | Upgrade `src/pages/Profile.js` (10-Tab Career Command Center), `demoInterceptor.js` & `D.2` Isolation Verification |
| **Status** | `[x]` |
| **Exact Source / Reference** | `docs/scale up implementation_plan` §`Frontend — Career Command Center` (L1359–L1385); `src/pages/Profile.js`; `src/mocks/demoInterceptor.js`; `scripts/test_d2_isolation_suite.py` |
| **Exact Target Files & DynamoDB Tables** | **Modify:** `src/pages/Profile.js`, `src/mocks/demoInterceptor.js`, `scripts/test_d2_isolation_suite.py` |
| **Exact Implementation Spec** | 1. Upgrade `src/pages/Profile.js` (preserving dark navy Tailwind UI & sidebar link) into the **10-Tab Career Command Center**:<br>   - **Overview:** Knowledge graph radar/summary + career score + growth streak + achievements.<br>   - **Resume:** Upload / paste resume text + parsed fields + `VERIFIED` / `CLAIMED_UNVERIFIED` badges.<br>   - **GitHub:** Username analyzer + language breakdown + DevOps maturity score.<br>   - **Knowledge Graph:** Multi-source unified skill graph with confidence levels & evidence.<br>   - **Career Match:** Role match %, salary range, prep time, apply links.<br>   - **Mentor:** 4-persona selector + session chat/output + saved history.<br>   - **Market:** Salary ranges + YoY demand trends + certification ROI from `cg_market_data`.<br>   - **Interview Prep:** Target role selector -> STAR behavioral + technical + system design Q&A + session history.<br>   - **Growth Loop:** Weaknesses/`CLAIMED_UNVERIFIED` list -> recommended labs -> **Verify Growth** trigger button.<br>   - **Roadmap:** Daily task + weekly focus + monthly theme + active learning goals & certifications form.<br>2. Add complete realistic mock handlers for every `P.1–P.13` endpoint inside `src/mocks/demoInterceptor.js`.<br>3. Update `scripts/test_d2_isolation_suite.py` (pointing `AWS_ENDPOINT_URL` locally when running against Floci) and assert Tenant A cannot read/overwrite Tenant B's `cg_career_profiles` or `cg_skill_profiles`. |
| **Automated Check** | Rebuild `frontend`, run `scripts/test_d2_isolation_suite.py` against Floci (100% isolation PASS), run `py services/tests/smoke_test.py` (100% PASS), run `npm run build` (exit `0`), commit & push Phase 3.5. |
| **Manual Verification Steps (For You)** | 1. Open `http://localhost:3000/profile` while logged into Docker local mode.<br>2. Click through all **10 tabs** (`Overview`, `Resume`, `GitHub`, `Knowledge Graph`, `Career Match`, `Mentor`, `Market`, `Interview Prep`, `Growth Loop`, `Roadmap`).<br>3. Add a certification or verify a growth skill in **Growth Loop** and verify **Career Match** updates immediately.<br>4. Switch to **One-Click Demo Login** and revisit all 10 tabs in `/profile` to confirm Demo Mode parity. |

---

### Phase 4 — Agentic AI Worker (`Gemini Pro` + `scikit-learn`) + Jira Cloud

#### Task 4.1 — Non-Root `agent-worker/` Container & `IsolationForest` Anomaly Detector
| Field | Specification |
|---|---|
| **Task ID** | `4.1` |
| **Task Name** | Non-Root `agent-worker/` Container & `scikit-learn` `IsolationForest` Anomaly Detector |
| **Status** | `[x]` |
| **Exact Source / Reference** | `docs/FINAL_MASTER_BLUEPRINT.md` §`Stage 4`; `agent-worker/README.md` |
| **Exact Target Files & DynamoDB Tables** | **Create:** `agent-worker/Dockerfile`, `agent-worker/requirements.txt`, `agent-worker/anomaly_detector.py`, `agent-worker/tests/__init__.py`, `agent-worker/tests/test_anomaly_detector.py` |
| **Exact Implementation Spec** | 1. Create `agent-worker/requirements.txt` (`scikit-learn`, `numpy`, `boto3`, `requests`, `google-genai`, `pytest`).<br>2. Create `agent-worker/Dockerfile` based on `python:3.12-slim` creating a non-root user (`cgworker`), switching via `USER cgworker`, copying `services/shared` & `services/safety_floor.py` (or mounting cleanly) + `agent-worker/` sources.<br>3. Implement `agent-worker/anomaly_detector.py` using `sklearn.ensemble.IsolationForest` trained on CloudWatch/telemetry time-series vectors `[cpu, network_in, error_rate, latency_ms]` to score windows and flag injected anomalies deterministically with confidence & feature attribution. |
| **Automated Check** | Build `agent-worker` image (`docker build -f agent-worker/Dockerfile -t cg-agent-worker .`), verify container runs as non-root (`docker run --rm cg-agent-worker id -u` != `0`), and run `pytest` on `test_anomaly_detector.py` proving spike detection passes. |
| **Manual Verification Steps (For You)** | 1. Run `docker run --rm cg-agent-worker whoami` and confirm output is `cgworker` (non-root).<br>2. Run `docker run --rm cg-agent-worker python -m pytest tests/test_anomaly_detector.py -v` and confirm deterministic spike detection passes. |

---

#### Task 4.2 — Gemini Pro Triage Engine & Jira Cloud REST Client
| Field | Specification |
|---|---|
| **Task ID** | `4.2` |
| **Task Name** | Google AI Studio Pro Triage (`gemini_triage.py`) & Jira Cloud Client (`jira_client.py`) |
| **Status** | `[x]` |
| **Exact Source / Reference** | `docs/FINAL_MASTER_BLUEPRINT.md` §`Stage 4` & §`Section 5 (.env.example)` |
| **Exact Target Files & DynamoDB Tables** | **Create:** `agent-worker/gemini_triage.py`, `agent-worker/jira_client.py`, `agent-worker/tests/test_triage_jira.py` |
| **Exact Implementation Spec** | 1. Implement `agent-worker/gemini_triage.py` reading `GEMINI_API_KEY` from env (default model `gemini-2.5-pro` / `gemini-1.5-pro`): analyzes anomaly telemetry + resource metadata and returns validated structured JSON `{root_cause, severity, impact, terraform_patch, aws_cli_fix, recommended_action, target_resource}`. When `GEMINI_API_KEY` is blank (offline CI / Floci demo), gracefully produces a structured deterministic fallback response tagged `source: "OFFLINE_FALLBACK"`.<br>2. Implement `agent-worker/jira_client.py` reading `JIRA_BASE_URL`, `JIRA_EMAIL`, `JIRA_API_TOKEN`, `JIRA_PROJECT_KEY`: calls Jira Cloud REST v3 (`POST /rest/api/3/issue`) with root cause, severity, and formatted Terraform/CLI remediation snippet, returning `{issueKey, issueUrl, mode}`. When Jira credentials are blank, returns a clean dry-run ticket payload (`mode: "DRY_RUN"`).<br>3. Add unit/contract tests in `agent-worker/tests/test_triage_jira.py` (testing both structured fallback and mocked live HTTP contracts). |
| **Automated Check** | Run `pytest agent-worker/tests/test_triage_jira.py` (100% PASS in offline CI and optional live verification if keys present). |
| **Manual Verification Steps (For You)** | 1. Inspect `agent-worker/tests/test_triage_jira.py` test output confirming valid Jira ADF/REST v3 JSON payload and Terraform patch generation.<br>2. *(Optional if keys added to `.env`)*: Run a single one-shot dry/live call with `GEMINI_API_KEY` / `JIRA_API_TOKEN` and inspect the created Jira ticket URL. |

---

#### Task 4.3 — Autonomous Worker Orchestration, Safety Floor Gate & `Approvals.js` Enrichment
| Field | Specification |
|---|---|
| **Task ID** | `4.3` |
| **Task Name** | Wire `worker.py` -> `safety_floor.py` -> `cg_approvals` + Enrich `Approvals.js` & `docker-compose.yml` |
| **Status** | `[x]` |
| **Exact Source / Reference** | `docs/FINAL_MASTER_BLUEPRINT.md` §`Stage 4`; `services/safety_floor.py`; `services/approvals_service_lambda/lambda_function.py`; `src/pages/Approvals.js`; `docker-compose.yml` |
| **Exact Target Files & DynamoDB Tables** | **Create:** `agent-worker/worker.py`, `agent-worker/tests/test_worker.py`<br>**Modify:** `docker-compose.yml` (add `agent-worker` service), `services/approvals_service_lambda/lambda_function.py` (execute safe approved action + store `jiraIssueUrl`, `rootCause`, `terraformPatch`), `src/pages/Approvals.js`, `src/mocks/demoInterceptor.js`, `services/tests/smoke_test.py` |
| **Exact Implementation Spec** | 1. Implement `agent-worker/worker.py` loop (supports `--once` for deterministic runs/tests and continuous daemon polling): reads metrics/SQS/alerts -> runs `anomaly_detector` -> calls `gemini_triage` -> calls `jira_client` -> validates proposed action against `safety_floor.validate_action(resource, action)` -> pushes approved-gated proposals into `cg_approvals` (`requestedBy: "agent-worker"`, `jiraIssueKey`, `jiraIssueUrl`, `rootCause`, `terraformPatch`, `awsCliFix`) and records alert/audit rows in `cg_alerts` & `cg_audit_trail`.<br>2. Ensure `safety_floor.py` blocks destructive Level-3 or automated proposals targeting `env=prod`/`production` or RDS even if AI suggests them.<br>3. Add `agent-worker` service to `docker-compose.yml` (non-root container targeting `AWS_ENDPOINT_URL: http://floci:4566`, passing `GEMINI_API_KEY` / `JIRA_*` from host env if set).<br>4. Enrich `src/pages/Approvals.js` & `src/mocks/demoInterceptor.js` to display clickable **Jira Ticket badge**, **Gemini Root Cause summary**, and **copyable Terraform / AWS CLI fix block** inside approval cards before Approve/Reject. |
| **Automated Check** | `docker compose up -d --build`, run `pytest agent-worker/tests/test_worker.py` (all 4 Stage 4 assertions PASS: spike detection, triage+Jira payload, Safety Floor prod block, approve -> audit log), `py services/tests/smoke_test.py` (100% PASS), `npm run build` (exit `0`), commit & push Phase 4. |
| **Manual Verification Steps (For You)** | 1. Run `docker compose exec agent-worker python worker.py --once --inject-demo-anomaly` to trigger a synthetic anomaly end-to-end.<br>2. Open `http://localhost:3000/approvals` and inspect the new AI-generated approval card showing the Gemini Root Cause, copyable Terraform/AWS CLI snippet, and Jira ticket badge/link.<br>3. Click **Approve ✓** -> verify status transitions cleanly and logs an immutable execution record in **Audit Trail** (`/audit`).<br>4. Verify **One-Click Demo Login** on `/approvals` displays the enriched Gemini/Jira cards cleanly. |

---

### Phase 5 — 100% Modular Terraform IaC & DevSecOps CI/CD (`Module Q.1–Q.11`)

#### Task 5.1 — 100% Modular Terraform IaC (`infra/*.tf`) & Schema Parity Check
| Field | Specification |
|---|---|
| **Task ID** | `5.1` |
| **Task Name** | Replace `infra/main.tf` with Modular Terraform (`infra/*.tf` + PITR) & Enforce Schema Parity (`Q.3, Q.5, Q.8`) |
| **Status** | `[x]` |
| **Exact Source / Reference** | `docs/FINAL_MASTER_BLUEPRINT.md` §`Stage 5`; `docs/scale up implementation_plan` §`Q.3, Q.5, Q.8`; `infra/main.tf`; `services/seed_local_db.py`; `services/local_gateway.py` |
| **Exact Target Files & DynamoDB Tables** | **Remove:** `infra/main.tf` (superseded by modular files)<br>**Create:** `infra/providers.tf`, `infra/variables.tf`, `infra/dynamodb.tf`, `infra/iam.tf`, `infra/lambdas.tf`, `infra/apigw.tf`, `infra/sqs_eventbridge.tf`, `infra/sns_ses.tf`, `infra/outputs.tf`, `scripts/check_schema_parity.py`<br>**Tables:** All 29 baseline + Stage 2/3.5 tables (including `cg_approvals`, `cg_governance_policies`, `cg_policy_history`, `cg_saas_admin_logs` 90d TTL, `cg_scan_jobs`, and `cg_market_data`) |
| **Exact Implementation Spec** | 1. Split `infra/` cleanly into 9 modular `.tf` files:<br>   - `providers.tf` & `variables.tf`: configurable AWS region, env prefix, CORS origins, `jwt_secret`, `ses_sender_email` (zero hardcoded account IDs/secrets).<br>   - `dynamodb.tf`: 100% of tables matching `services/seed_local_db.py` PK/SK/GSIs, `PAY_PER_REQUEST`, SSE encryption, TTL on `cg_saas_admin_logs` & `cg_rate_limits`, and `point_in_time_recovery { enabled = true }` (`Q.8`).<br>   - `iam.tf`: least-privilege Lambda execution policies + GitHub Actions OIDC Provider/Role trust definition.<br>   - `lambdas.tf`: packages every canonical `services/*` Lambda (including shared `services/shared` & `rbac_utils.py`) with right-sized memory/timeout & env vars (`Q.4`).<br>   - `apigw.tf`: HTTP API Gateway v2 with CORS & 100% route parity matching `services/local_gateway.py`.<br>   - `sqs_eventbridge.tf` & `sns_ses.tf`: EventBridge triggers (optimization hourly/5m, P.10 daily roadmap, P.6 monthly market), SQS + DLQs, SNS alerts topic, and SES identity.<br>   - `outputs.tf`: `api_gateway_url`, `dynamodb_table_names`, `sqs_queue_url`.<br>2. Create `scripts/check_schema_parity.py` verifying zero schema mismatches between `services/seed_local_db.py` and `infra/dynamodb.tf`. |
| **Automated Check** | Run `terraform fmt -check`, `terraform init -backend=false`, `terraform validate` (exit `0`), and `python scripts/check_schema_parity.py` (0 mismatches). |
| **Manual Verification Steps (For You)** | 1. Run `terraform -chdir=infra validate` and `terraform -chdir=infra fmt -check` locally and confirm clean pass.<br>2. Run `py scripts/check_schema_parity.py` and verify every table in `seed_local_db.py` matches `infra/dynamodb.tf` 1:1 (including `cg_policy_history` and `cg_market_data`). |

---

#### Task 5.2 — Performance/Bundle Gate (`Q.4`) & Auto-Generated Blueprint Compliance Audit (`Q.10`)
| Field | Specification |
|---|---|
| **Task ID** | `5.2` |
| **Task Name** | Implement `Q.4` Performance/Bundle Checks & `Q.10` Blueprint Compliance Audit Report Generator |
| **Status** | `[x]` |
| **Exact Source / Reference** | `docs/scale up implementation_plan` §`Q.4` (L1435–L1442), §`Q.10` (L1508–L1516); `docs/FINAL_MASTER_BLUEPRINT.md` §`Stage 5` |
| **Exact Target Files & DynamoDB Tables** | **Create:** `scripts/perf_check.py` (`Q.4`), `scripts/compliance_audit_report.py` (`Q.10`) |
| **Exact Implementation Spec** | 1. Build `scripts/perf_check.py` (`Q.4`):<br>   - Verifies built `build/static/js/main.*.js` gzipped size < `500 KB`.<br>   - Inspects `infra/lambdas.tf` to verify Lambda memory sizing (>= `256 MB` where ML/parsing/advisor runs, not all default 128MB) and timeouts.<br>   - Runs concurrency burst HTTP benchmark against local gateway (`http://localhost:8000`) measuring `p50`/`p95` latency and asserting `p95 < 500ms`.<br>2. Build `scripts/compliance_audit_report.py` (`Q.10`): reads `docs/MASTER_EXECUTION_PLAYBOOK.md`, `services/`, `infra/`, and test outputs to auto-generate a formatted **Blueprint Compliance Audit Report** (Modules `A–Q` summary table). |
| **Automated Check** | Run `npm run build`, `py scripts/perf_check.py` (`main` < 500KB & `p95 < 500ms` PASS), and `py scripts/compliance_audit_report.py` (clean output, exit `0`). |
| **Manual Verification Steps (For You)** | 1. Run `py scripts/perf_check.py` against running local Docker stack and inspect the printed bundle size + p50/p95 latency table.<br>2. Run `py scripts/compliance_audit_report.py` and review the generated module compliance scorecard. |

---

#### Task 5.3 — DevSecOps CI Workflow + AWS OIDC `Deploy` / `Destroy` Workflows (`Q.1, Q.11`)
| Field | Specification |
|---|---|
| **Task ID** | `5.3` |
| **Task Name** | Full DevSecOps CI Pipeline (`Q.1, Q.11`), Trivy Scans & OIDC `aws-deploy.yml` / `aws-destroy.yml` |
| **Status** | `[x]` |
| **Exact Source / Reference** | `docs/scale up implementation_plan` §`Q.1, Q.2, Q.11` (L1392–L1428, L1518–L1522); `docs/FINAL_MASTER_BLUEPRINT.md` §`Stage 5`; `.github/workflows/deploy.yml` |
| **Exact Target Files & DynamoDB Tables** | **Modify:** `.github/workflows/deploy.yml` (upgrade to full CI gate — or add `.github/workflows/ci.yml`)<br>**Create:** `.github/workflows/aws-deploy.yml`, `.github/workflows/aws-destroy.yml` |
| **Exact Implementation Spec** | 1. Upgrade CI workflow (`.github/workflows/deploy.yml`) running on `push`/`pull_request` to `main`:<br>   - Node 20 `npm ci` + ESLint + `npm run build` + `main` bundle `< 500KB` check.<br>   - Python 3.12 job: spins up Floci (`:4566`) + runs `seed_local_db.py` + `pytest` (`scripts/test_d2_isolation_suite.py` **Permanent D.2 Tenant Isolation Gate**, `test_optimization_safety.py`, `agent-worker/tests/`) + `services/tests/smoke_test.py` against `local_gateway.py` + `scripts/perf_check.py` + `scripts/compliance_audit_report.py`.<br>   - Infrastructure & Security job: `scripts/check_schema_parity.py`, `terraform fmt -check`, `terraform validate`, and Trivy filesystem/IaC/Dockerfile vulnerability scan.<br>2. Create `.github/workflows/aws-deploy.yml`: manual `workflow_dispatch`, uses AWS OIDC (`permissions: id-token: write`, `AWS_ROLE_TO_ASSUME` secret, zero static IAM keys), runs `terraform apply -auto-approve`, prints `api_gateway_url`.<br>3. Create `.github/workflows/aws-destroy.yml`: manual `workflow_dispatch` requiring confirmation input `confirm_destroy == "DESTROY"`, uses AWS OIDC to run `terraform destroy -auto-approve` confirming ₹0 idle AWS spend. |
| **Automated Check** | Validate YAML syntax of all workflow files, verify zero hardcoded secrets/keys, run local CI checks (`npm run build`, `terraform validate`, `check_schema_parity.py`, `smoke_test.py`, `pytest`), commit & push Phase 5 and confirm GitHub Actions CI passes green! |
| **Manual Verification Steps (For You)** | 1. Open your GitHub repository **Actions** tab and verify the upgraded CI workflow passes green across Frontend, Python/D.2 Isolation/Smoke, Terraform, and Trivy jobs.<br>2. Confirm manual workflows **AWS Deploy (OIDC)** and **AWS Destroy (OIDC)** appear cleanly under the GitHub Actions tab. |

---

### Phase 6 — Live AWS 5-Point Verification, ₹0 Teardown & Vercel Launch

#### Task 6.1 — Deploy Always-Live Demo Frontend to Vercel (`Mode A`)
| Field | Specification |
|---|---|
| **Task ID** | `6.1` |
| **Task Name** | Deploy Mode A Always-Live Portfolio Demo Frontend to Vercel |
| **Status** | `[x]` |
| **Exact Source / Reference** | `docs/FINAL_MASTER_BLUEPRINT.md` §`Stage 6` & §`Section 6.1`; `vercel.json`; `.env.example`; `src/mocks/demoInterceptor.js` |
| **Exact Target Files & DynamoDB Tables** | **Verify/Modify (if needed):** `vercel.json`, `src/mocks/demoInterceptor.js`, `src/config/api.js` |
| **Exact Implementation Spec** | 1. Verify `REACT_APP_API_BASE` is blank in Vercel project environment settings so `isDemoModeActive()` enables Mode A automatically 24/7.<br>2. Confirm `vercel.json` catch-all rewrite serves `/index.html` for every deep route (`/dashboard`, `/security`, `/alerts`, `/sessions`, `/audit`, `/approvals`, `/api-keys`, `/settings`, `/admin`, `/profile`).<br>3. Trigger Vercel production deploy and verify every page + One-Click Demo Login loads cleanly with zero network/console errors. |
| **Automated Check** | Confirm `npm run build` with blank `REACT_APP_API_BASE=` exits `0` locally and HTTP check of live Vercel deep URLs returns HTTP `200` (no 404). |
| **Manual Verification Steps (For You)** | 1. Open your live Vercel URL in an incognito browser tab and click **One-Click Demo Login**.<br>2. Directly reload deep URLs (`/dashboard`, `/security`, `/approvals`, `/profile`, `/admin`) in the browser address bar to confirm zero 404s.<br>3. Inspect all dashboards, 10 Profile tabs, and Approvals Gemini/Jira cards. |

---

#### Task 6.2 — Live AWS 5-Point Verification & ₹0 Teardown (`Mode C` Ephemeral Test)
| Field | Specification |
|---|---|
| **Task ID** | `6.2` |
| **Task Name** | Execute Live AWS 5-Point Verification via OIDC `Deploy` & Clean `Destroy` (₹0 Idle Spend) |
| **Status** | `[x]` |
| **Exact Source / Reference** | `docs/FINAL_MASTER_BLUEPRINT.md` §`Stage 6` (5-Point Live AWS Verification Checklist); `.github/workflows/aws-deploy.yml`; `.github/workflows/aws-destroy.yml` |
| **Exact Target Files & DynamoDB Tables** | **Operational Check:** No source code changes unless live AWS CORS/IAM edge cases need patching before teardown. |
| **Exact Implementation Spec** | 1. Trigger GitHub Actions **`aws-deploy.yml`** on a fresh AWS account (pre-configured with `AWS_ROLE_TO_ASSUME` OIDC secret, `TF_VAR_ses_sender_email`, `TF_VAR_jwt_secret`).<br>2. Execute the **5-Point Live AWS Verification Checklist**:<br>   - **(1) Live SES Email Delivery:** Trigger Signup/Forgot Password OTP -> confirm real 6-digit OTP arrives in inbox.<br>   - **(2) Live Cross-Account STS + Security Scan:** Connect target IAM Role ARN + ExternalId in `/settings` -> run `GET /security` & `POST /security/scan` -> confirm live IAM/EC2/S3 findings.<br>   - **(3) Live Cost Explorer & Free-Tier:** Open `/dashboard` -> verify real Cost Explorer MTD spend & free-tier usage from `/billing`.<br>   - **(4) Live Agentic AI -> Gemini Pro -> Jira -> Approval -> Audit:** Inject anomaly in `agent-worker` against live AWS/Gemini/Jira env -> verify real Jira ticket created -> approve in `/approvals` -> confirm safe execution & `cg_audit_trail` entry.<br>   - **(5) Clean ₹0 Teardown:** Trigger GitHub Actions **`aws-destroy.yml`** (`DESTROY`) and verify zero lingering DynamoDB/Lambda/APIGW/SQS resources remain. |
| **Automated Check** | Capture `aws-deploy.yml` exit `0`, live API health/smoke pass against deployed `API_BASE`, and `aws-destroy.yml` exit `0` confirming empty/destroyed Terraform state. |
| **Manual Verification Steps (For You)** | 1. Run `AWS Deploy (OIDC)` workflow in GitHub Actions and copy the output `api_gateway_url`.<br>2. Verify items (1)–(4) on the live AWS deployment (OTP email received, STS Role connected, real Cost Explorer metrics, Jira ticket created).<br>3. Immediately run `AWS Destroy (OIDC)` with `DESTROY` confirmation and verify AWS Console shows zero lingering provisioned tables/Lambdas/APIs. |

---

#### Task 6.3 — Final Portfolio `README.md` & Project Sign-Off
| Field | Specification |
|---|---|
| **Task ID** | `6.3` |
| **Task Name** | Portfolio `README.md` Polish & Final Definition-of-Done Sign-Off |
| **Status** | `[x]` |
| **Exact Source / Reference** | `docs/FINAL_MASTER_BLUEPRINT.md` §`Section 6`; `README.md` |
| **Exact Target Files & DynamoDB Tables** | **Modify:** `README.md`, `docs/FINAL_MASTER_BLUEPRINT.md` (check off Section 6 boxes), `docs/MASTER_EXECUTION_PLAYBOOK.md` (final `[x]`) |
| **Exact Implementation Spec** | 1. Update root `README.md` with clear project overview, Mermaid architecture diagram of the 3 runtime modes, Live Vercel Portfolio Demo link, 1-command local Docker + Floci quickstart (`docker compose up -d --build` + `admin@cloudguardian.local` / `Admin@12345`), Terraform + OIDC AWS provisioning/teardown guide, and verified `Q.10` compliance report summary.<br>2. Update all Section 6 checkboxes in `docs/FINAL_MASTER_BLUEPRINT.md` after verifying evidence. |
| **Automated Check** | Run `npm run build` (exit `0`), `py services/tests/smoke_test.py` (100% PASS), `py scripts/compliance_audit_report.py` (`100%`), final clean `git commit` + `git push`. |
| **Manual Verification Steps (For You)** | 1. View `README.md` on GitHub and confirm diagrams, live Vercel URL, Docker quickstart, and screenshots/badges render cleanly.<br>2. Verify Section 6 Definition-of-Done checklist in `docs/FINAL_MASTER_BLUEPRINT.md` is 100% checked off. |

---

## SECTION 3 — MASTER PROGRESS TRACKER TABLE

| # | Task ID | Phase | Mini-Task Name | Primary Targets / Scope | Status |
|---|---|---|---|---|---|
| 1 | `2A.1` | Phase 2A | Approvals Service (`Module M.8`) | `approvals_service_lambda`, `cg_approvals`, `/approvals` | `[x]` |
| 2 | `2A.2` | Phase 2A | Governance & Policy Rollback (`Module M.1–M.6`) | `governance_service_lambda`, `settings-service`, `cg_policy_history`, `Settings.js` | `[x]` |
| 3 | `2A.3` | Phase 2A | Discovery/Advisor Lambdas, Cooldown (`M.7`), Emergency (`M.9`), Audit Export (`A.10`) | `discovery_service.py`, `universal_advisor_service.py`, `security_service_lambda`, `audit_service_code`, `cg_scan_jobs` | `[x]` |
| 4 | `2A.4` | Phase 2A | Production Safety Floor & Optimization Engine (`Module N.1–N.4`) | `safety_floor.py`, `optimization_engine_lambda`, `control-service` | `[x]` |
| 5 | `2B.1` | Phase 2B | SUPEROWNER Command Center (`B.8`) & Tenant Kill Switch (`O.1–O.2, O.14`) | `admin_service_code`, `rbac_utils.py`, `cg_tenants`, `cg_saas_admin_logs` | `[x]` |
| 6 | `2B.2` | Phase 2B | Admin Intelligence & SRE APIs (`O.3–O.11`) | `admin_service_code` (`/admin/ai-health`, `/incidents`, `/reliability`, `/admin-audit`, SOC) | `[x]` |
| 7 | `2B.3` | Phase 2B | Broadcast (`O.13`), Impersonation (`O.12`), `Admin.js`/`MainLayout.js` UI & Phase 2 Gate | `Admin.js`, `MainLayout.js`, `Settings.js`, `demoInterceptor.js` | `[x]` |
| 8 | `3.5.1` | Phase 3.5 | Restore Archived Lambdas & Build Ingestion + Knowledge Graph (`P.1–P.4`) | `skill_analysis_lambda`, `career_intelligence_lambda`, `course_recommendation_lambda`, `profile_intelligence_lambda` | `[x]` |
| 9 | `3.5.2` | Phase 3.5 | Career V2, Market (`cg_market_data`), Mentor, Interview, Growth Loop & Roadmap (`P.5–P.13`) | `market_intelligence_lambda`, `cg_market_data`, `P.5–P.13` routes | `[x]` |
| 10 | `3.5.3` | Phase 3.5 | Upgrade `Profile.js` (10-Tab Career Command Center) + `demoInterceptor.js` + `D.2` Check | `src/pages/Profile.js`, `demoInterceptor.js`, `test_d2_isolation_suite.py` | `[x]` |
| 11 | `4.1` | Phase 4 | Non-Root `agent-worker/` Container & `IsolationForest` Anomaly Detector | `agent-worker/Dockerfile`, `anomaly_detector.py`, `test_anomaly_detector.py` | `[x]` |
| 12 | `4.2` | Phase 4 | Google AI Studio Pro Triage & Jira Cloud REST Client | `gemini_triage.py`, `jira_client.py`, `test_triage_jira.py` | `[x]` |
| 13 | `4.3` | Phase 4 | Wire `worker.py` -> `safety_floor.py` -> `cg_approvals` & Enrich `Approvals.js` | `worker.py`, `docker-compose.yml`, `Approvals.js`, `test_worker.py` | `[x]` |
| 14 | `5.1` | Phase 5 | Modular Terraform IaC (`infra/*.tf` + PITR) & Schema Parity Check (`Q.3, Q.5, Q.8`) | `infra/*.tf`, `scripts/check_schema_parity.py` | `[x]` |
| 15 | `5.2` | Phase 5 | Performance/Bundle Gate (`Q.4`) & Compliance Audit Generator (`Q.10`) | `scripts/perf_check.py`, `scripts/compliance_audit_report.py` | `[x]` |
| 16 | `5.3` | Phase 5 | Full CI Pipeline (`Q.1, Q.11`), Trivy & OIDC `aws-deploy.yml` / `aws-destroy.yml` | `.github/workflows/deploy.yml`, `aws-deploy.yml`, `aws-destroy.yml` | `[x]` |
| 17 | `6.1` | Phase 6 | Vercel Portfolio Demo Launch (`Mode A`) | `vercel.json`, live Vercel deep-route & Demo Login verification | `[x]` |
| 18 | `6.2` | Phase 6 | Live AWS Verification via OIDC Deploy (`ap-southeast-2` Kept Live per User) | `aws-deploy.yml`, live APIGW `e33wbskol4`, CORS & Lambda checks | `[x]` |
| 19 | `6.3` | Phase 6 | Final Portfolio `README.md` & Definition-of-Done Sign-Off | `README.md`, `docs/FINAL_MASTER_BLUEPRINT.md` | `[x]` |
