# Cloud Guardian AI

<div align="center">

**AI-Powered AWS Security, FinOps Governance, Autonomous Remediation & Career Intelligence Platform**

[![Vercel Live Demo](https://img.shields.io/badge/Live%20Demo-Vercel%20Mode%20A-000000?style=for-the-badge&logo=vercel&logoColor=white)](https://cloud-guardian-ai-ten.vercel.app)
[![AWS Serverless](https://img.shields.io/badge/AWS%20Serverless-ap--southeast--2-FF9900?style=for-the-badge&logo=amazonaws&logoColor=white)](https://e33wbskol4.execute-api.ap-southeast-2.amazonaws.com)
[![GitHub Actions CI](https://img.shields.io/badge/DevSecOps%20CI-Passing-2ea44f?style=for-the-badge&logo=githubactions&logoColor=white)](https://github.com/RaiJyothiKumar/cloud-guardian-ai/actions)
[![Terraform IaC](https://img.shields.io/badge/Terraform-Modular%20IaC-7B42BC?style=for-the-badge&logo=terraform&logoColor=white)](./infra)
[![OIDC Zero Keys](https://img.shields.io/badge/AWS%20OIDC-Zero%20Static%20Keys-0A66C2?style=for-the-badge&logo=shield&logoColor=white)](./.github/workflows/aws-deploy.yml)
[![React 19](https://img.shields.io/badge/React-19-61DAFB?style=for-the-badge&logo=react&logoColor=black)](./src)
[![Python 3.12](https://img.shields.io/badge/Python-3.12-3776AB?style=for-the-badge&logo=python&logoColor=white)](./services)

</div>

---

## Live Deployments

- **Frontend Portfolio Demo (`Mode A` / Vercel):** https://cloud-guardian-ai-ten.vercel.app  
  Click **One-Click Demo Login** on the login screen to explore all dashboards, governance rollback, SUPEROWNER admin command center, AI/Jira approval cards, and the 10-tab Career Command Center without credentials.
- **Live AWS Serverless API (`Mode C` / `ap-southeast-2`):** `https://e33wbskol4.execute-api.ap-southeast-2.amazonaws.com`  
  Provisioned 100% from code via GitHub Actions OIDC (`aws-deploy.yml`, zero static IAM access keys): `28` Python 3.12 AWS Lambda functions, `2` Lambda layers (`shared_utils` + `python_deps`), HTTP API Gateway v2, `35` on-demand DynamoDB tables with PITR, SQS/DLQ, EventBridge schedules, SNS, and SES.

> **Dual-Mode Vercel + Live AWS Integration:** Set `REACT_APP_API_BASE=https://e33wbskol4.execute-api.ap-southeast-2.amazonaws.com` in Vercel Environment Variables to connect **Sign In / Signup** to live AWS while keeping **One-Click Demo Login** active via dynamic `isDemoModeActive()` (`src/config/api.js`).

---

## 3-Mode Architecture

```mermaid
flowchart LR
    User["Browser (React 19 SPA)"]

    subgraph ModeA["Mode A: Always-Live Portfolio Demo (Vercel)"]
        Vercel["Vercel CDN + SPA Rewrites (vercel.json)"]
        DemoMock["src/mocks/demoInterceptor.js (One-Click Demo Login)"]
        Vercel --> DemoMock
    end

    subgraph ModeB["Mode B: Local-First Docker + Floci"]
        Nginx["Nginx Frontend (:3000)"]
        FastAPI["FastAPI Lambda Gateway (:8000)"]
        Floci["Floci AWS Emulator (:4566, 35 Tables)"]
        WorkerLocal["Non-Root Agent Worker (IsolationForest + Gemini + Jira)"]
        Nginx --> FastAPI --> Floci
        WorkerLocal --> Floci
    end

    subgraph ModeC["Mode C: Live AWS Production (ap-southeast-2 via OIDC)"]
        APIGW["HTTP API Gateway v2"]
        Lambdas["28 Python 3.12 Lambdas + 2 Layers"]
        DDB["35 DynamoDB Tables (SSE + PITR)"]
        Async["EventBridge + SQS/DLQ + SNS + SES"]
        APIGW --> Lambdas --> DDB
        Lambdas --> Async
    end

    User -->|"Blank REACT_APP_API_BASE or Demo Login"| ModeA
    User -->|"Docker Compose"| ModeB
    User -->|"REACT_APP_API_BASE = Live APIGW"| ModeC
```

---

## Core Platform Capabilities

1. **Multi-Tenant Auth, RBAC & Session Security (`Module A & B`):**
   - `PyJWT` HS256 auth + `bcrypt` password hashing, `pyotp` MFA, AWS SES OTP verification/recovery, tenant-scoped API keys, device trust scoring, active session revocation, and `D.2` strict cross-tenant isolation.
2. **Cloud Security Command Center & Emergency Actions (`Modules C–E, M.7, M.9`):**
   - Cross-account AWS STS `AssumeRole` posture scanning (IAM, EC2 Security Groups, S3 Public Access), compliance controls, attack-path visualization, security timeline, 1-hour scan cooldown (`429`), and CSV/JSON audit trail export (`A.10`).
3. **Enterprise Governance, Policy Rollback & Approval Queue (`Modules M.1–M.8`):**
   - Per-category risk thresholds (Security, Cost, Performance, Availability), multi-condition `ALL` rules, working-hours windows, point-in-time policy history (`cg_policy_history`) with 1-click rollback, and universal approval workflow (`cg_approvals`).
4. **Production Safety Floor & Autonomous FinOps (`Module N.1–N.4`):**
   - Hardcoded `safety_floor.py` guardrails block destructive automation against `env=prod`/`production`, RDS, DynamoDB, S3, and protected tags across EC2, RDS, EBS, Elastic IP, and Lambda concurrency targets.
5. **SUPEROWNER SaaS Control Plane (`Module B.8 & O.1–O.14`):**
   - Hierarchical tenant tree, live quota bars & overrides, 1-click plan switching, instant Tenant Kill Switch (`403` enforcement), SRE reliability/AI health metrics, masked cross-tenant SOC views, global broadcast banner, and 24-hour consent-based impersonation audit.
6. **Agentic AI Worker (`scikit-learn` + Gemini Pro + Jira Cloud):**
   - Non-root Python 3.12 worker (`agent-worker/`) runs `IsolationForest` anomaly detection, synthesizes root-cause analysis and Terraform/AWS CLI fixes via Google AI Studio Gemini Pro, opens Jira Cloud REST v3 tickets, and submits safety-floor-validated proposals to `/approvals`.
7. **10-Tab Career & Skills Intelligence Command Center (`Module P.1–P.13`):**
   - Merges CloudTrail telemetry, Resume parsing, GitHub repo analysis, LinkedIn NLP, and certifications into a unified Skill Knowledge Graph (tagging unverified claims as `CLAIMED_UNVERIFIED`), backed by `cg_market_data`, AI mentor personas, interview prep, Growth Loop verification, and 3-cadence rolling roadmaps.

---

## Quickstart (`Mode B` — Local Full-Stack Docker + Floci)

Run the entire frontend, FastAPI Lambda gateway, 35-table Floci DynamoDB emulator, and autonomous AI agent worker offline with zero AWS cost:

```bash
docker compose up -d --build
```

- **Frontend UI:** http://localhost:3000
- **FastAPI Local Gateway:** http://localhost:8000 (`/health`)
- **Floci AWS Emulator:** http://localhost:4566
- **Seeded Local Admin Credentials (auto-created by `services/seed_local_db.py`):**
  - **Email:** `admin@cloudguardian.local`
  - **Password:** `Admin@12345`

---

## AWS Provisioning & Teardown (`Mode C` — Terraform + OIDC)

All AWS infrastructure lives cleanly in [`infra/`](./infra) (`providers.tf`, `variables.tf`, `dynamodb.tf`, `iam.tf`, `lambdas.tf`, `apigw.tf`, `sqs_eventbridge.tf`, `sns_ses.tf`, `outputs.tf`):

1. Configure GitHub Repository Secrets:
   - `AWS_ROLE_TO_ASSUME` (IAM role trusting GitHub OIDC for this repository)
   - `TF_VAR_SES_SENDER_EMAIL` (SES-verified sender email)
   - `TF_VAR_JWT_SECRET` (32+ character HS256 signing secret)
2. Run **Actions -> AWS Deploy (OIDC)** (`aws-deploy.yml`) to provision the serverless stack (`ap-southeast-2` or chosen region) with state persisted to an encrypted S3 bucket.
3. Run **Actions -> AWS Destroy (OIDC)** (`aws-destroy.yml`, typing `DESTROY`) anytime you want to tear down every provisioned AWS resource back to zero idle spend.

---

## Quality, Security & Compliance Verification Summary

| Gate / Suite | Scope | Verified Result |
|---|---|---|
| **DevSecOps CI Pipeline** ([`deploy.yml`](./.github/workflows/deploy.yml)) | Node 20 build + ESLint, Python 3.12 + Floci, Terraform validate, Trivy scan | Passing (`run #11`) |
| **Blueprint Compliance Audit (`Q.10`)** | [`scripts/compliance_audit_report.py`](./scripts/compliance_audit_report.py) (`Modules A–Q`, Agent, Demo) | `11/11` scopes (`100.0%`) PASS |
| **Schema Parity Gate (`Q.3, Q.8`)** | [`scripts/check_schema_parity.py`](./scripts/check_schema_parity.py) (`seed_local_db.py` vs `infra/dynamodb.tf`) | `35/35` tables, `0` mismatches, PITR `YES` |
| **Multi-Tenant Isolation (`D.2`)** | [`scripts/test_d2_isolation_suite.py`](./scripts/test_d2_isolation_suite.py) across 9 tables + P.1–P.13 | `29/29` assertions PASS (`0` leakage) |
| **API End-to-End Smoke Suite** | [`services/tests/smoke_test.py`](./services/tests/smoke_test.py) against local FastAPI + Floci | `80/80` checks PASS |
| **Unit Test Suites (`Pytest`)** | `services/tests` (`15`) + `agent-worker/tests` (`7`) | `22/22` tests PASS offline |
| **Performance & Bundle Gate (`Q.4`)** | [`scripts/perf_check.py`](./scripts/perf_check.py) (`main` gzip `< 500 KB`, `p95 < 500ms`) | `318.49 KB` gzip, `p95 < 180ms` PASS |

---

## Repository Structure

```text
cloud-guardian-ui/
├── src/                      # React 19 UI (11 pages, MainLayout, dynamic demoInterceptor)
├── services/                 # 28 canonical Python 3.12 Lambdas, shared aws_clients, local_gateway, seeder
├── agent-worker/             # Non-root container: IsolationForest + Gemini Pro triage + Jira REST v3
├── infra/                    # Modular Terraform IaC (35 PITR DynamoDB tables, 28 Lambdas, APIGW v2, OIDC)
├── scripts/                  # D.2 tenant isolation suite, schema parity, Q.4 perf gate, Q.10 compliance report
├── .github/workflows/        # deploy.yml (CI + Trivy), aws-deploy.yml (OIDC), aws-destroy.yml (OIDC)
├── docs/                     # Architecture blueprints, execution playbook, pin-to-pin audit
├── Dockerfile                # Multi-stage Node 20 + Nginx SPA frontend container
├── docker-compose.yml        # Full Mode B local stack (floci, backend, frontend, agent-worker)
└── vercel.json               # Mode A SPA rewrites & no-store index caching
```
