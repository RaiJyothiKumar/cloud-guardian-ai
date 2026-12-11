# Cloud Guardian AI v2 — Master Implementation Plan & Antigravity Governance

> **Status:** Active Execution Plan (Supersedes legacy single-account ClickOps plans)  
> **Target Stack:** React 19 (Vercel) | Python 3.12 Microservices | Docker + Floci (Local AWS) | OpenTofu / Terraform (100% IaC) | GitHub Actions OIDC | Google Gemini API (Agentic AI) | Jira REST API  
> **Core Mandate:** **Never-Breaking, Zero-Expiry Architecture.** An expired AWS account must NEVER break the live portfolio demo, local development, or 5-minute cloud redeployment.

---

## 1. Verified Current Baseline (Phase 1 Complete)

- **Workspace:** `cloud-guardian-ui` cleaned (43 junk artifacts/zips and 5 dead duplicate folders removed; `token.txt` deleted).
- **Structure:**
  - `src/` — React 19 frontend (11 pages, dark navy theme, Framer Motion, Recharts).
  - `services/` — 18 canonical Python 3.12 Lambda folders + 7 shared utilities (`rbac_utils.py`, `encryption_utils.py`, `verification_envelope.py`, etc.).
  - `infra/` — `main.tf` (currently incomplete: 15/23 DynamoDB tables, 2/18 Lambdas, 1 API route).
  - `agent-worker/` — Empty placeholder ready for Phase 5.
  - `archive/` — Non-core Career/Skill/Course Lambdas parked safely out of scope.
- **Build Status:** `npm run build` passes cleanly (exit code 0).

---

## 2. Strict Non-Negotiable Rules for Antigravity

Antigravity MUST obey these 8 rules on every single task without exception:

1. **ZERO Manual AWS / MCP Resource Creation:** Never create DynamoDB tables, Lambdas, API Gateway routes, SQS queues, or IAM roles directly via AWS CLI or MCP. **100% of cloud resources must be defined in `infra/` (Terraform/OpenTofu).**
2. **ZERO Hardcoded Cloud Identifiers:** Never hardcode API Gateway URLs (`zbh7jvxzl8`), AWS Account IDs (`442255790179`, `093796421952`), SNS ARNs, or regions in frontend or backend code. Everything must read from environment variables (`REACT_APP_*` in React, `os.environ` in Python).
3. **ZERO Secrets or Build Artifacts in Git:** Never commit `.env`, `token.txt`, `*.zip`, `*.tfstate`, or API keys. Always verify `.gitignore` before committing.
4. **Side-by-Side DevOps Rule:** Every new backend service or feature MUST ship with:
   - Its code in `services/` or `agent-worker/`
   - Its IaC definition in `infra/`
   - Its local Docker/Floci compatibility
   - A passing CI check (`npm run build` / `pytest` / `terraform validate`).
5. **ZERO UI Regression:** Preserve the existing dark navy theme, sidebar layout, `ProtectedRoute` pattern, Framer Motion transitions, and toast system. Extend cleanly; never break existing routes.
6. **Honest AI Only:** Never label deterministic `if/else` rules as "AI/ML". Real anomaly detection (`scikit-learn`) and real LLM reasoning (Google Gemini API) live in `agent-worker/`.
7. **One Phase at a Time + Mandatory Stop:** Complete only the active phase, run all verification commands, output the **Phase Completion Report**, and **STOP** until the user approves moving to the next phase.
8. **No Silent Assumptions:** If a file, schema, or dependency is missing, read the repo first and report it—never invent fake AWS outputs.

---

## 3. The "Zero-Expiry" 3-Mode Target Architecture

The exact same GitHub repository must run seamlessly in all 3 modes:

| Mode | Purpose | Tech Stack | Cost |
| :--- | :--- | :--- | :--- |
| **Mode 1: Always-Live Portfolio UI** | 24/7 interactive demo for recruiters even when AWS is off. | React 19 on **Vercel** + automatic **Demo/Sandbox Mode** (`src/mocks/demoInterceptor.js`) + One-Click Demo Login. | **$0 Forever** |
| **Mode 2: Local-First Full Stack** | Full offline development, testing, and screen-share demos with zero AWS account. | `docker-compose.yml`: React UI + **FastAPI Local Lambda Router** + **Floci** (MIT local AWS emulator on port `4566`) + DynamoDB seed script + `agent-worker`. | **$0 Forever** |
| **Mode 3: 5-Minute Ephemeral Live AWS** | Real production AWS deployment on demand for live interviews. | Modular **Terraform/OpenTofu** (`infra/`) + **GitHub Actions OIDC** (`id-token: write`, zero static AWS keys) with manual `Deploy` and `Destroy` workflows. | **$0 (Ephemeral)** |

---

## 4. Phase-by-Phase Execution Roadmap

### Phase 1 — Repo Hygiene & GitHub Base *(COMPLETED)*
- [x] Delete `token.txt`, 29 `.zip` files, test JSONs, and 5 dead/empty folders.
- [x] Archive Module P (Career/Skill/Course) into `archive/`.
- [x] Move canonical services into `services/` and Terraform into `infra/`.
- [x] Update `.gitignore` and `project strict rules.txt`.
- [ ] **User Action (Git Bash):** `git init` and push to GitHub repo `cloud-guardian-ai`.

---

### Phase 2 — Environment Decoupling, Always-Live Demo Mode & Vercel + CI
**Goal:** Eliminate all dead AWS URLs, make the UI 100% functional on Vercel without AWS, and turn on GitHub Actions CI.

1. **Central API Config (`src/config/api.js`):**
   - Export `API_BASE = process.env.REACT_APP_API_BASE || ""` and `IS_DEMO_MODE`.
   - Replace every hardcoded `https://zbh7jvxzl8.execute-api.us-east-1.amazonaws.com/prod` across `src/` with `API_BASE`.
   - Replace hardcoded fallback account ID `"093796421952"` in `src/App.js` with `process.env.REACT_APP_DEFAULT_ACCOUNT_ID || "demo-account-001"`.
   - Add `.env.example`.
2. **Always-Live Demo Interceptor (`src/mocks/demoInterceptor.js`):**
   - Provide realistic mock responses matching exact schemas for Auth, Dashboard, Security, Compliance, Attack Paths, Alerts, Audit, Approvals, Settings, Connections, and Admin.
   - Wire into `src/App.js` when `IS_DEMO_MODE` is true.
   - Add a subtle **"Demo Mode"** indicator in the navbar/sidebar and a **"One-Click Demo Login"** button on `Login.js`.
3. **Vercel & GitHub CI:**
   - Add `vercel.json` with SPA catch-all rewrite (`/(.*) -> /index.html`).
   - Update `.github/workflows/ci.yml` to run frontend `npm ci && npm run build` + `grep` check ensuring zero hardcoded `zbh7jvxzl8` URLs.
4. **Verification Gate:**
   - `npm run build` exits 0.
   - `grep -rn "zbh7jvxzl8" src/` returns 0 results.
   - Push to GitHub -> GitHub Actions green -> Deploy to Vercel -> Live URL works end-to-end.

---

### Phase 3 — Local-First Full-Stack Engine (`docker-compose` + Floci)
**Goal:** Run the entire Python backend + DynamoDB + EventBridge/SQS locally on Docker Desktop with zero AWS credentials.

1. **Shared AWS Client Wrapper (`services/shared/aws_clients.py`):**
   - Centralize `boto3.client()` and `boto3.resource()` creation reading `AWS_ENDPOINT_URL`, `AWS_REGION`, `SNS_TOPIC_ARN`, and `AWS_ACCOUNT_ID` from `os.environ`.
   - Refactor all canonical services in `services/` to use `aws_clients.py` and remove hardcoded account IDs (`442255790179`, `093796421952`) and the dead SNS ARN.
2. **Local FastAPI Lambda Router (`local-gateway/main.py`):**
   - Lightweight FastAPI server (`port 8000`) that maps REST routes (`/login`, `/dashboard-summary`, `/alerts`, `/security`, `/approvals`, `/audit`, etc.) directly to each service's `lambda_handler(event, context)`.
3. **Docker Compose + Floci (`docker-compose.yml`):**
   - Services: `frontend` (React, port 3000), `gateway` (FastAPI, port 8000), `floci` (local AWS emulator, port 4566), and `seed` (one-shot Python script creating all 23 DynamoDB tables + sample tenant/CVE/playbook data).
4. **Verification Gate:**
   - `docker compose up --build` boots cleanly.
   - Login, Dashboard, Alerts, Security, and Approvals work against `http://localhost:8000` backed by Floci DynamoDB.

---

### Phase 4 — Merge NexusOps X Gems + 100% Modular Terraform + OIDC CI/CD
**Goal:** Absorb the 3 highest-value features from NexusOps X and make AWS deployment 100% reproducible in 5 minutes.

1. **Merge Reusable NexusOps X Assets:**
   - **D3.js Interactive VPC Topology Map:** Port `TopologyGraph.tsx` (converted to clean React JS/TS) into a new `/topology` route + backend `services/topology_service/` (AWS EC2/VPC/Subnet/SG discovery, with Demo Mode & Floci fallback).
   - **Service Health & Latency Matrix:** Port the 15s polling health/latency dashboard into `/monitoring` (or as a tab in `Admin.js`).
   - **CVE Registry & Remediation Playbooks:** Add `cg_cve_registry` and `cg_remediation_playbooks` tables + seeders to support security enrichment and Phase 5's Agentic AI.
2. **100% Modular Terraform / OpenTofu (`infra/`):**
   - Split `infra/main.tf` into clean modules:
     - `infra/dynamodb.tf` — All 23+ DynamoDB tables (`PAY_PER_REQUEST`, GSIs, TTLs).
     - `infra/lambdas.tf` — All canonical Python Lambdas + shared layer/packaging.
     - `infra/api_gateway.tf` — Complete REST API Gateway routes + CORS.
     - `infra/events_sqs.tf` — EventBridge rules + SQS queues + DLQ + SNS topic.
     - `infra/iam.tf` — Least-privilege IAM roles (zero wildcards).
     - `infra/variables.tf` & `infra/outputs.tf` — Output `api_gateway_url` for frontend `.env`.
3. **DevSecOps CI/CD (`.github/workflows/`):**
   - `ci.yml`: ESLint/React build + `pytest` (including **D.2 Multi-Tenant Isolation Suite**) + `terraform validate` + **Trivy** IaC/container scan.
   - `aws-deploy.yml`: Manual `workflow_dispatch` with **GitHub Actions OIDC** (`id-token: write`, zero static AWS keys) supporting `action: apply` (5-min spin-up) and `action: destroy` (instant $0 teardown).
4. **Verification Gate:**
   - `terraform init -backend=false && terraform validate` passes with 0 errors.
   - Topology Map and Health Matrix render cleanly in Demo Mode and Local Docker Mode.

---

### Phase 5 — Real Agentic AI (Google Gemini Pro) + Jira + Linux/SSM Worker
**Goal:** Replace rule-based "AI" claims with a genuine, containerized, bounded-autonomy Agentic AI remediation engine.

1. **Containerized Agentic Worker (`agent-worker/`):**
   - Hardened, non-root Linux `Dockerfile` (Python 3.12) added to `docker-compose.yml`.
   - **Real ML Anomaly Detection:** `scikit-learn` (`IsolationForest`) scoring time-series CPU/network/error metrics.
   - **Multi-Agent Workflow (Google Gemini API via `google-genai` SDK):**
     - **Triage Agent:** Consumes `HIGH`/`CRITICAL` alerts (from SQS or webhook), inspects CloudWatch/audit logs + CVE/Playbook tables, and diagnoses root cause.
     - **Remediation Agent:** Produces an exact Terraform/OpenTofu patch snippet, AWS CLI command, or Linux/SSM diagnostic script.
2. **Jira REST API Integration (`agent-worker/jira_client.py`):**
   - Automatically creates a structured **Jira Incident Ticket** (Summary, Severity, Root Cause, Evidence, Terraform Fix) using `JIRA_BASE_URL`, `JIRA_EMAIL`, `JIRA_API_TOKEN`, `JIRA_PROJECT_KEY` from `.env`.
3. **Bounded Autonomy Gate (Module M.8 Approvals):**
   - The agent NEVER auto-executes destructive production changes. It posts a pending action into Cloud Guardian AI's existing **Approvals** queue (`Approvals.js`).
   - When an `ADMIN`/`TEAMOWNER` clicks **Approve**, the worker executes the safe fix (or dry-run in local mode), logs to the immutable HMAC Audit Trail, and transitions the Jira ticket to **Done**.
4. **Verification Gate:**
   - Trigger a test `CRITICAL` alert locally -> Agent diagnoses via Gemini -> Jira ticket created -> Approval request appears in `Approvals.js` -> Approving executes and updates Jira.

---

### Phase 6 — Portfolio Polish & Interview Readiness
1. Update root `README.md` with:
   - Live Vercel Demo URL (with One-Click Demo Login note)
   - High-level Architecture Diagram (Mermaid)
   - `docker compose up` local setup instructions
   - `terraform apply` / OIDC CI/CD documentation
   - Screenshots of Dashboard, VPC Topology Map, Security Posture, and Agentic Approvals + Jira ticket.
2. Final end-to-end check: Vercel live link + GitHub Actions green badge + `docker compose up` clean boot.

---

## 5. Mandatory Phase Completion Protocol (For Antigravity)

At the end of every phase, Antigravity must output:

```text
PHASE [N] COMPLETE
- Files Created/Modified: [...]
- Verification Commands Run & Results: [...]
- Security/Hygiene Check (No secrets, no hardcoded URLs): PASS/FAIL
- Next Phase: Phase [N+1]
- Waiting for user approval to proceed.
```