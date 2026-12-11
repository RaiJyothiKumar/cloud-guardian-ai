# ☁️ CLOUD GUARDIAN AI — ENGINEERING GOVERNANCE PROTOCOL

**VERSION**: 1.0.0
**STATUS**: ACTIVE — PERMANENT AUTHORITY
**SCOPE**: All AI-assisted development on the CloudGuardian AI codebase

> This document is not optional guidance. It is **binding governance protocol** for every AI
> interaction with this repository. Every code change, every implementation, every refactor
> must comply with the rules defined here. Violation of any rule requires explicit human
> approval before proceeding.

---

## TABLE OF CONTENTS

1. [Rule 1 — Repository First](#rule-1--repository-first)
2. [Rule 2 — Zero Regression](#rule-2--zero-regression)
3. [Rule 3 — Implementation Lifecycle](#rule-3--implementation-lifecycle)
4. [Rule 4 — Mandatory Impact Analysis](#rule-4--mandatory-impact-analysis)
5. [Rule 5 — Data Source Classification](#rule-5--data-source-classification)
6. [Rule 6 — Verification Levels](#rule-6--verification-levels)
7. [Rule 7 — Living Blueprint Synchronization](#rule-7--living-blueprint-synchronization)
8. [Rule 8 — Confidence Levels](#rule-8--confidence-levels)
9. [Rule 9 — Production Gates](#rule-9--production-gates)
10. [Rule 10 — Architectural Authority](#rule-10--architectural-authority)
11. [Rule 11 — Project Knowledge Graph](#rule-11--project-knowledge-graph)
12. [Rule 12 — No Silent Assumptions](#rule-12--no-silent-assumptions)
13. [Appendix A — Current Repository Manifest](#appendix-a--current-repository-manifest)
14. [Appendix B — Contract Registry](#appendix-b--contract-registry)
15. [Appendix C — Governance Templates](#appendix-c--governance-templates)

---

## RULE 1 — REPOSITORY FIRST

### Principle
> **Never assume. Never skip analysis. Always read before writing.**

Before modifying **any** file in this repository, the AI **must** perform a complete contextual analysis. No implementation may begin until this analysis is documented.

### Required Pre-Implementation Analysis

```
┌─────────────────────────────────────────────────┐
│            REPOSITORY FIRST CHECKLIST           │
├─────────────────────────────────────────────────┤
│                                                 │
│  □  Read all files in the affected directory    │
│  □  Build dependency graph for affected files   │
│  □  Detect frontend → backend relationships     │
│  □  Detect API consumers (which pages call      │
│     which endpoints)                            │
│  □  Detect DynamoDB table usage and key schemas │
│  □  Detect EventBridge flow dependencies        │
│  □  Detect SNS notification chains              │
│  □  Detect Lambda invocation chains             │
│  □  Detect IAM permission requirements          │
│  □  Detect Terraform resource definitions       │
│  □  Map import/export dependency tree           │
│  □  Identify shared utilities and components    │
│                                                 │
└─────────────────────────────────────────────────┘
```

### Analysis Output Format

Before any code change, produce this analysis block:

```markdown
## 📋 Repository Analysis — [Feature/Change Name]

### Files Read
- [list every file examined]

### Dependency Graph
- [component] → [dependency] → [sub-dependency]

### Frontend → Backend Mapping
- [Page.js] → [/endpoint] → [lambda-function] → [DynamoDB table]

### API Consumers Detected
- [endpoint]: consumed by [Page1.js, Page2.js, Component.js]

### DynamoDB Access Patterns
- [table]: read by [lambda1], written by [lambda2]

### Event/Notification Flows
- EventBridge: [rule] → [target Lambda]
- SNS: [topic] → [subscribers]

### Cross-Lambda Dependencies
- [lambda1] invokes [lambda2] (sync/async)
```

### Prohibited Actions Before Analysis
- ❌ Writing any new code
- ❌ Modifying any existing file
- ❌ Creating new files
- ❌ Suggesting architecture changes
- ❌ Running any build or deploy commands

---

## RULE 2 — ZERO REGRESSION

### Principle
> **No implementation may break existing functionality. Period.**

### Protected Contracts

The following are **immutable contracts** that must never be changed without explicit human approval:

#### API Response Schemas
No endpoint response schema may be altered. Fields may be **added** but never **removed** or **renamed**.

```
PROTECTED ENDPOINTS (current):
  GET  /status      → usage-service     → CloudWatch EC2 metrics
  GET  /alerts      → alert-service     → cg_alerts DynamoDB
  POST /alerts      → alert-service     → cg_alerts DynamoDB
  GET  /settings    → settings-service  → cg_settings DynamoDB
  POST /settings    → settings-service  → cg_settings DynamoDB
  POST /login       → auth-service      → cg_users DynamoDB
  POST /signup      → auth-service      → cg_users DynamoDB
  GET  /stop        → control-service   → EC2 stop API
  POST /stop        → control-service   → EC2 stop API
  GET  /admin       → admin-service     → cg_alerts + system stats
```

#### DynamoDB Key Schemas
No primary key, sort key, or GSI may be changed on existing tables:

```
PROTECTED TABLE KEYS:
  cg_users          → PK: email (S)
  cg_settings       → PK: email (S)
  cg_alerts         → PK: alertId (S)
  CloudGuardian     → PK: id (S)
  cg_audit_logs     → PK: userId (S), SK: timestamp (S)
  cg_device_sessions→ PK: sessionId (S)
  cg_predictions    → PK: email (S)
  cg_billing_history→ PK: email (S)
  cg_skill_profiles → PK: userId (S)
  cg_career_profiles→ PK: userId (S)
```

#### Frontend Contracts
No existing page prop interface, route path, or component API may be changed:

```
PROTECTED ROUTES:
  /                 → Login.js
  /signup           → Signup.js
  /forgot-password  → ForgotPassword.js
  /dashboard        → Dashboard.js (ProtectedRoute)
  /settings         → Settings.js  (ProtectedRoute)
  /alerts           → Alerts.js    (ProtectedRoute)
  /admin            → Admin.js     (ProtectedRoute)
  /sessions         → Sessions.js  (ProtectedRoute)
  /profile          → Profile.js   (ProtectedRoute)
  /audit            → AuditTrail.js (ProtectedRoute)
```

#### Architectural Invariants
```
NEVER CHANGE:
  - Dark navy theme and sidebar layout
  - ProtectedRoute authentication pattern (localStorage token check)
  - AnimatePresence page transition system
  - ToastContainer notification system
  - OnboardingWizard initialization flow
  - Framer Motion animation approach
  - Recharts as the charting library
  - Lucide React as the icon library
  - API Base URL pattern: https://zbh7jvxzl8.execute-api.us-east-1.amazonaws.com/prod
```

### Regression Response Protocol

If any proposed change would violate a protected contract:

```
1. STOP immediately
2. Document exactly which contract would break
3. Explain the technical reason for the breakage
4. Propose a backward-compatible alternative
5. Request explicit human approval before proceeding
6. If approved, document the contract change in the Blueprint
```

---

## RULE 3 — IMPLEMENTATION LIFECYCLE

### Principle
> **Every feature follows exactly this lifecycle. No skipping. No shortcuts.**

```
                    ┌──────────────────┐
                    │    BLUEPRINT     │
                    │  Define scope    │
                    └────────┬─────────┘
                             │
                    ┌────────▼─────────┐
                    │   DEPENDENCY     │
                    │   ANALYSIS       │
                    │  Map all links   │
                    └────────┬─────────┘
                             │
                    ┌────────▼─────────┐
                    │    IMPACT        │
                    │   ANALYSIS       │
                    │  What breaks?    │
                    └────────┬─────────┘
                             │
                    ┌────────▼─────────┐
                    │  IMPLEMENTATION  │
                    │     PLAN         │
                    │  Step-by-step    │
                    └────────┬─────────┘
                             │
                    ┌────────▼─────────┐
                    │   REPOSITORY     │
                    │  VERIFICATION    │
                    │  Confirm state   │
                    └────────┬─────────┘
                             │
                    ┌────────▼─────────┐
                    │ IMPLEMENTATION   │
                    │  Write code      │
                    └────────┬─────────┘
                             │
               ┌─────────────┼─────────────┐
               │             │             │
      ┌────────▼───────┐ ┌───▼────────┐ ┌──▼───────────┐
      │     UNIT       │ │   AWS      │ │   POSTMAN    │
      │  VERIFICATION  │ │VERIFICATION│ │ VERIFICATION │
      └────────┬───────┘ └───┬────────┘ └──┬───────────┘
               │             │             │
               └─────────────┼─────────────┘
                             │
                    ┌────────▼─────────┐
                    │    FRONTEND      │
                    │   VERIFICATION   │
                    └────────┬─────────┘
                             │
                    ┌────────▼─────────┐
                    │   REGRESSION     │
                    │    TESTING       │
                    └────────┬─────────┘
                             │
               ┌─────────────┼─────────────┐
               │             │             │
      ┌────────▼───────┐ ┌───▼────────┐ ┌──▼───────────┐
      │  PERFORMANCE   │ │  SECURITY  │ │DOCUMENTATION │
      │  VALIDATION    │ │ VALIDATION │ │   UPDATE     │
      └────────┬───────┘ └───┬────────┘ └──┬───────────┘
               │             │             │
               └─────────────┼─────────────┘
                             │
                    ┌────────▼─────────┐
                    │  TRACEABILITY    │
                    │    UPDATE        │
                    └────────┬─────────┘
                             │
                    ┌────────▼─────────┐
                    │   BLUEPRINT      │
                    │  STATUS UPDATE   │
                    └────────┬─────────┘
                             │
                    ┌────────▼─────────┐
                    │      DONE ✅     │
                    └──────────────────┘
```

### Lifecycle Stage Definitions

| Stage | Description | Output Required |
|-------|-------------|-----------------|
| **Blueprint** | Define feature scope from Blueprint v3 | Feature specification with acceptance criteria |
| **Dependency Analysis** | Map all upstream/downstream dependencies | Dependency graph document |
| **Impact Analysis** | Identify every file, service, and resource affected | Impact analysis document (see Rule 4) |
| **Implementation Plan** | Step-by-step coding plan with file list | Numbered implementation steps |
| **Repository Verification** | Confirm current repo state matches assumptions | Verified file checksums and states |
| **Implementation** | Write code following the plan | Code changes with inline comments |
| **Unit Verification** | Test individual functions and components | Test results or manual verification notes |
| **AWS Verification** | Test Lambda execution, DynamoDB reads/writes | CloudWatch log evidence |
| **Postman Verification** | Test API endpoints end-to-end | Request/response documentation |
| **Frontend Verification** | Test React UI integration | Visual confirmation of functionality |
| **Regression Testing** | Verify no existing features broke | Regression checklist (all endpoints + pages) |
| **Performance Validation** | Check Lambda cold start, API latency | Timing measurements |
| **Security Validation** | Check IAM permissions, input validation | Security checklist completion |
| **Documentation Update** | Update README, code comments, JSDoc | Documentation diff |
| **Traceability Update** | Update traceability matrix with new mappings | Updated traceability entries |
| **Blueprint Status Update** | Mark feature status in Blueprint v3 | Status change: ☐ → ✅ |

### Lifecycle Enforcement

If any stage is skipped, the implementation is **NOT COMPLETE** regardless of whether the code works. The AI must explicitly acknowledge each stage before moving to the next.

---

## RULE 4 — MANDATORY IMPACT ANALYSIS

### Principle
> **Before changing a single line, fully understand the blast radius.**

### Required Impact Analysis Document

Every code change, no matter how small, must produce this analysis:

```markdown
## 💥 Impact Analysis — [Change Description]

### Change Summary
[One-line description of what is being changed]

### Affected Files
| File | Change Type | Risk Level |
|------|-------------|------------|
| src/pages/Dashboard.js | MODIFY | LOW/MEDIUM/HIGH |
| auth_service_code/lambda_function.py | MODIFY | LOW/MEDIUM/HIGH |

### Affected Lambda Functions
| Lambda | Impact | Requires Redeployment |
|--------|--------|-----------------------|
| usage-service | None / Direct / Indirect | Yes / No |

### Affected React Pages
| Page | Impact | Requires Testing |
|------|--------|-------------------|
| Dashboard.js | None / Direct / Indirect | Yes / No |

### Affected API Endpoints
| Endpoint | Method | Impact |
|----------|--------|--------|
| /status | GET | None / Schema Change / Behavior Change |

### Affected DynamoDB Tables
| Table | Impact | Key Schema Change |
|-------|--------|-------------------|
| cg_users | None / New Field / Schema Change | No |

### Affected IAM Roles/Policies
| Role/Policy | Change Required |
|-------------|-----------------|
| cg_lambda_terraform_role | None / New Permission |

### Affected AWS Resources
| Resource | Type | Impact |
|----------|------|--------|
| EventBridge cg_hourly_automation | Schedule Rule | None |

### Affected Terraform Resources
| Resource | File | Change Required |
|----------|------|-----------------|
| aws_dynamodb_table.users | terraform/main.tf | None / Modify / New |

### Regression Risk Assessment
- **Risk Level**: LOW / MEDIUM / HIGH / CRITICAL
- **Affected User Flows**: [list user journeys that could break]
- **Rollback Strategy**: [exact steps to undo this change]
- **Estimated Complexity**: TRIVIAL / LOW / MEDIUM / HIGH / VERY HIGH
```

### Exemptions
None. Even a CSS-only change requires a simplified impact analysis confirming:
- No JavaScript behavior changes
- No layout regressions on existing pages
- No component prop interface changes

---

## RULE 5 — DATA SOURCE CLASSIFICATION

### Principle
> **Never present unverified data as truth. Always classify the source.**

Every value displayed on any CloudGuardian dashboard must carry a data source classification:

### Classification Tags

| Tag | Definition | Example |
|-----|------------|---------|
| `LIVE_AWS` | Fetched in real-time from AWS APIs (CloudWatch, DynamoDB, IAM) | CPU utilization from CloudWatch GetMetricStatistics |
| `DERIVED` | Computed from LIVE_AWS data using a known formula | Risk score = f(anomaly_score, threshold_breach, CPU_spike) |
| `CACHED` | Previously fetched LIVE_AWS data stored with TTL in DynamoDB | Cached CloudWatch metrics in CloudGuardian table |
| `ESTIMATED` | Projected from historical data using a model | Month-end free-tier forecast via LinearRegression |
| `PLACEHOLDER` | Temporary value that will be replaced when the feature is built | "Score: 85" on a page where the backend isn't connected yet |
| `MOCK` | Hardcoded test data not derived from any real source | Demo data for UI development |

### Classification Rules

1. **If not `LIVE_AWS`**, explain why and document the data path
2. **Frontend must never display a value without knowing its classification**
3. **Dashboards default to `PLACEHOLDER` until backend integration is verified**
4. **Every `PLACEHOLDER` and `MOCK` must have a tracking ticket or Blueprint task reference**
5. **`ESTIMATED` values must display confidence intervals or ranges when possible**

### Dashboard Classification Template

```javascript
// Every data fetch must include source classification
const dashboardData = {
  cpuUtilization: {
    value: 23.4,
    source: 'LIVE_AWS',        // CloudWatch GetMetricStatistics
    refreshInterval: 300000,    // 5 minutes
    lastFetched: '2025-01-15T10:30:00Z'
  },
  riskScore: {
    value: 67,
    source: 'DERIVED',         // IsolationForest anomaly_score + threshold
    formula: 'risk = anomaly_weight * 0.6 + threshold_breach * 0.3 + spike * 0.1',
    inputSources: ['LIVE_AWS', 'CACHED']
  },
  securityScore: {
    value: 85,
    source: 'PLACEHOLDER',     // Phase 6 — security-service not yet connected
    blueprintRef: 'Phase 6A — IAM Security Analyzer'
  }
};
```

---

## RULE 6 — VERIFICATION LEVELS

### Principle
> **Every feature must be verified at every layer of the stack.**

### Verification Matrix

Every completed feature must achieve ALL of the following verification levels:

```
┌──────────────────────────────────────────────────────────────┐
│                  VERIFICATION CHECKLIST                       │
├──────────────────────────────────────────────────────────────┤
│                                                              │
│  □  REPOSITORY VERIFIED                                      │
│     Code committed, no syntax errors, imports resolve        │
│                                                              │
│  □  BUILD VERIFIED                                           │
│     npm run build succeeds with zero errors                  │
│     (warnings documented and classified)                     │
│                                                              │
│  □  LAMBDA VERIFIED                                          │
│     Lambda function executes without errors in AWS Console   │
│     CloudWatch logs show successful execution                │
│                                                              │
│  □  API GATEWAY VERIFIED                                     │
│     Endpoint returns expected response via direct URL call   │
│     CORS headers are correct                                 │
│     HTTP status codes match specification                    │
│                                                              │
│  □  AWS API VERIFIED                                         │
│     DynamoDB read/write operations succeed                   │
│     CloudWatch metrics are accessible                        │
│     SNS/SES notifications deliver                            │
│     EventBridge rules trigger correctly                      │
│                                                              │
│  □  FRONTEND VERIFIED                                        │
│     React page renders without console errors                │
│     Data displays correctly from API response                │
│     Loading states function properly                         │
│     Error states handle API failures gracefully              │
│                                                              │
│  □  POSTMAN VERIFIED                                         │
│     All endpoint methods tested (GET, POST, OPTIONS)         │
│     Response schemas match expected format                   │
│     Authorization headers processed correctly                │
│                                                              │
│  □  REGRESSION VERIFIED                                      │
│     All existing endpoints still return expected responses   │
│     All existing pages render without new errors             │
│     All existing DynamoDB operations unchanged               │
│                                                              │
│  □  PERFORMANCE VERIFIED                                     │
│     Lambda cold start < 10 seconds                           │
│     API response time < 3 seconds                            │
│     Frontend render < 2 seconds                              │
│     No memory leaks in React components                      │
│                                                              │
│  □  SECURITY VERIFIED                                        │
│     No hardcoded credentials in code                         │
│     IAM permissions follow least privilege                   │
│     Input validation on all user-facing endpoints            │
│     CORS properly configured                                 │
│     JWT verification on protected routes                     │
│                                                              │
│  □  PRODUCTION READY                                         │
│     All above checks pass                                    │
│     Documentation updated                                    │
│     Blueprint status updated                                 │
│                                                              │
└──────────────────────────────────────────────────────────────┘
```

### Verification Evidence Format

For each verification level, record evidence:

```markdown
## ✅ Verification Evidence — [Feature Name]

### Repository Verified
- Commit: [hash]
- Files changed: [list]
- Build status: PASS / FAIL

### Lambda Verified
- Function: [name]
- Test event: [JSON payload]
- CloudWatch log stream: [link/reference]
- Execution time: [ms]
- Memory used: [MB]

### API Gateway Verified
- Endpoint: [URL]
- Method: [GET/POST]
- Status code: [200/201/etc.]
- Response sample: [truncated JSON]

### Frontend Verified
- Page: [name]
- Browser console errors: NONE / [list]
- Data rendering: PASS / FAIL
- Screenshot reference: [if applicable]
```

---

## RULE 7 — LIVING BLUEPRINT SYNCHRONIZATION

### Principle
> **Documentation is not a separate task. It updates automatically with every implementation.**

### Synchronized Documents

Every completed feature **must** trigger updates to ALL of the following:

| Document | Location | What to Update |
|----------|----------|----------------|
| **Execution Blueprint v3** | `CloudGuardianAI_Execution_Blueprint_v3.md` | Stable specification/source of truth (Avoid rewriting after every feature) |
| **Traceability Matrix** | `TRACEABILITY_MATRIX.md` (create if missing) | Living implementation status (New endpoint → Lambda → DynamoDB → Page mapping) |
| **Implementation Progress** | `IMPLEMENTATION_PROGRESS.md` (create if missing) | Feature completion log with dates |
| **Dependency Graph** | `DEPENDENCY_GRAPH.md` (create if missing) | Updated visual dependency map |
| **README / Changelog** | `README.md` | Living documentation (Updated feature list, architecture, setup steps) |

### Traceability Matrix Format

```markdown
| Feature | Frontend Page | API Endpoint | Lambda Function | DynamoDB Table | AWS Service | Status |
|---------|--------------|--------------|-----------------|----------------|-------------|--------|
| EC2 Monitoring | Dashboard.js | GET /status | usage-service | CloudGuardian | CloudWatch | ✅ LIVE |
| Alert Management | Alerts.js | GET,POST /alerts | alert-service | cg_alerts | DynamoDB | ✅ LIVE |
| User Settings | Settings.js | GET,POST /settings | settings-service | cg_settings | DynamoDB | ✅ LIVE |
| Authentication | Login.js, Signup.js | POST /login, /signup | auth-service | cg_users | DynamoDB | ☁ PARTIAL |
| AI Prediction | Dashboard.js | GET /predict | prediction-engine | cg_predictions | CloudWatch, scikit-learn | ☁ PARTIAL |
| Panic Stop | Settings.js | POST /stop | control-service | — | EC2 | ✅ LIVE |
| Admin Panel | Admin.js | GET /admin | admin-service | cg_alerts | DynamoDB | ✅ LIVE |
```

### Auto-Update Rule
The AI must **never** close an implementation session without confirming that all synchronized documents have been updated. If a document does not yet exist, create it using the formats defined in this governance protocol.

---

## RULE 8 — CONFIDENCE LEVELS

### Principle
> **Every conclusion must carry a confidence tag. No false certainty.**

### Confidence Classification

| Level | Tag | Definition | When to Use |
|-------|-----|------------|-------------|
| **Highest** | `🟢 VERIFIED` | Confirmed by reading repository code AND testing against live AWS | After full verification lifecycle |
| **High** | `🔵 HIGH CONFIDENCE` | Confirmed by reading repository code, not yet tested live | After repository analysis, before AWS testing |
| **Medium** | `🟡 MEDIUM CONFIDENCE` | Inferred from code patterns, documentation, or architecture | When analysis is based on conventions, not direct verification |
| **Low** | `🔴 LOW CONFIDENCE` | Assumption or educated guess requiring manual verification | When information is incomplete or ambiguous |

### Usage Requirements

1. **Every architectural statement** must carry a confidence tag
2. **Every "this will work" assertion** must carry a confidence tag
3. **Every dependency claim** must carry a confidence tag
4. **Every "this won't break" assurance** must carry a confidence tag

### Examples

```markdown
✅ The /status endpoint returns EC2 metrics from CloudWatch.
   [🟢 VERIFIED — read usage-service lambda_function.py, confirmed boto3 CloudWatch call]

✅ Adding a new field to the /status response will not break Dashboard.js.
   [🔵 HIGH CONFIDENCE — Dashboard.js destructures specific fields, additional fields are ignored]

⚠️ The prediction-engine Lambda has sufficient memory for IsolationForest.
   [🟡 MEDIUM CONFIDENCE — Lambda default is 128MB, scikit-learn typically needs 256MB+]

⚠️ SES is configured and ready for OTP emails.
   [🔴 LOW CONFIDENCE — Blueprint says SES is NOT SET UP YET, requires manual AWS Console verification]
```

---

## RULE 9 — PRODUCTION GATES

### Principle
> **No feature is complete until every gate is passed. No exceptions.**

### Gate Checklist

```
╔══════════════════════════════════════════════════════════════╗
║              PRODUCTION GATE CHECKLIST                       ║
║                                                              ║
║  Feature: ________________________________                   ║
║  Phase:   ________________________________                   ║
║  Date:    ________________________________                   ║
║                                                              ║
╠══════════════════════════════════════════════════════════════╣
║                                                              ║
║  □  Code implemented and committed                           ║
║  □  Repository builds without errors (npm run build)         ║
║  □  Lambda function deployed and executes                    ║
║  □  API Gateway endpoint responds correctly                  ║
║  □  AWS API operations verified (DynamoDB, CloudWatch, etc.) ║
║  □  Frontend page renders with live data                     ║
║  □  Regression testing passes (all existing features work)   ║
║  □  Security review complete (no credentials, CORS OK)       ║
║  □  Performance acceptable (< 3s API, < 10s cold start)     ║
║  □  Blueprint v3 status updated                              ║
║  □  Traceability matrix updated                              ║
║  □  Documentation updated (README, code comments)            ║
║                                                              ║
╠══════════════════════════════════════════════════════════════╣
║                                                              ║
║  ALL GATES PASSED:  □ YES  □ NO                              ║
║                                                              ║
║  If YES → STATUS = ✅ COMPLETE                               ║
║  If NO  → STATUS = 🚧 IN PROGRESS (list blocking gates)     ║
║                                                              ║
╚══════════════════════════════════════════════════════════════╝
```

### Gate Failure Protocol

If any gate cannot be passed:

1. **Document the specific gate that failed**
2. **Explain the root cause**
3. **Propose a remediation plan**
4. **Mark the feature as `🚧 IN PROGRESS` — not `✅ COMPLETE`**
5. **Never misreport a feature as complete with failing gates**

---

## RULE 10 — ARCHITECTURAL AUTHORITY

### Principle
> **These documents are permanent authority. When in conflict, follow this hierarchy.**

### Authority Hierarchy (Highest → Lowest)

```
     ┌─────────────────────────────┐
  1. │   VERIFIED LIVE AWS         │  ← What users are actually running in production
     │   (deployed Lambda, API GW) │
     └─────────────┬───────────────┘
                   │
     ┌─────────────▼───────────────┐
  2. │   REPOSITORY REALITY        │  ← What the code actually does RIGHT NOW
     │   (live code in /src, etc.) │
     └─────────────┬───────────────┘
                   │
     ┌─────────────▼───────────────┐
  3. │   ENGINEERING GOVERNANCE    │  ← This document — process rules
     │   (ENGINEERING_GOVERNANCE.md)│
     └─────────────┬───────────────┘
                   │
     ┌─────────────▼───────────────┐
  4. │   TRACEABILITY MATRIX       │  ← Verified component relationships
     │   (TRACEABILITY_MATRIX.md)  │
     └─────────────┬───────────────┘
                   │
     ┌─────────────▼───────────────┐
  5. │   EXECUTION BLUEPRINT v3    │  ← Feature definitions and phases
     │   (CloudGuardianAI_...v3.md)│
     └─────────────┬───────────────┘
                   │
     ┌─────────────▼───────────────┐
  6. │   ENHANCEMENT ROADMAP       │  ← Future feature planning
     │   (roadmap documents)       │
     └─────────────┬───────────────┘
                   │
     ┌─────────────▼───────────────┐
  7. │   USER INSTRUCTIONS         │  ← Ad-hoc chat requests
     │   (conversation prompts)    │
     └─────────────────────────────┘
```

### Conflict Resolution Rules

1. **If the code contradicts the Blueprint** → The code is the truth. Update the Blueprint to match reality, then plan the change.

2. **If user instructions contradict the Governance Protocol** → Follow the Governance Protocol. Explain to the user why, and request explicit override approval.

3. **If the Blueprint contradicts the Traceability Matrix** → The Traceability Matrix reflects verified relationships. Update the Blueprint.

4. **If a user asks to "just do it quickly"** → Politely explain that the governance protocol exists to protect the project, and follow the lifecycle anyway.

### Architectural Prohibitions

```
NEVER:
  ✗ Invent new architecture that wasn't in the Blueprint or approved by the user
  ✗ Redesign working systems (dark theme, sidebar, page transitions, etc.)
  ✗ Replace stable implementations with alternative libraries
  ✗ Change the microservices boundary (one Lambda = one service)
  ✗ Switch from DynamoDB to another database
  ✗ Switch from Lambda to containers without explicit approval
  ✗ Add paid AWS services without explicit approval
  ✗ Change the API Gateway base URL or stage
  ✗ Replace Recharts, Framer Motion, Lucide React, or React Router
  ✗ Remove the ProtectedRoute pattern
```

---

## RULE 11 — PROJECT KNOWLEDGE GRAPH

### Principle
> **Instead of reading files in isolation, understand the relationships between every component.**

### Knowledge Graph Structure

The AI must build and maintain a mental model — the **Project Knowledge Graph** — that maps every component to its dependencies, consumers, and data flows. This graph is the foundation for all impact analysis.

### Full-Stack Trace Template

For every feature, the AI must be able to trace the complete path:

```
┌──────────────┐     ┌──────────────┐     ┌──────────────┐
│   FRONTEND   │     │    API       │     │   BACKEND    │
│   WIDGET     │────▶│   ENDPOINT   │────▶│   LAMBDA     │
│              │     │              │     │              │
│ Dashboard.js │     │ GET /status  │     │ usage-service│
└──────┬───────┘     └──────────────┘     └──────┬───────┘
       │                                         │
       │                                    ┌────▼────────┐
       │                                    │  AWS SERVICE │
       │                                    │  CloudWatch  │
       │                                    │  EC2 metrics │
       │                                    └──────┬───────┘
       │                                           │
       │              ┌──────────────┐        ┌────▼────────┐
       │              │   IAM ROLE   │        │  TERRAFORM  │
       │              │  Permissions │        │  main.tf    │
       │              │  cloudwatch: │        │  resource   │
       │              │  GetMetric*  │        │  definition │
       │              └──────────────┘        └─────────────┘
       │
  ┌────▼────────┐     ┌──────────────┐
  │   TESTS     │     │  BLUEPRINT   │
  │  (planned)  │     │  Section 1.2 │
  │             │     │  Phase 1 ✅  │
  └─────────────┘     └──────────────┘
```

### CloudGuardian Knowledge Graph — Current State

```
DASHBOARD TRACE:
  Dashboard.js
    → GET /status           → usage-service      → CloudWatch (EC2)  → IAM: cloudwatch:GetMetricStatistics
    → GET /predict          → prediction-engine   → CloudWatch (7d)   → IAM: cloudwatch:GetMetricStatistics
    → GET /admin            → admin-service       → cg_alerts (DDB)   → IAM: dynamodb:Scan
    → GET /alerts           → alert-service       → cg_alerts (DDB)   → IAM: dynamodb:Query

SETTINGS TRACE:
  Settings.js
    → GET  /settings        → settings-service    → cg_settings (DDB) → IAM: dynamodb:GetItem
    → POST /settings        → settings-service    → cg_settings (DDB) → IAM: dynamodb:PutItem
    → POST /stop            → control-service     → EC2 StopInstances → IAM: ec2:StopInstances

AUTH TRACE:
  Login.js / Signup.js
    → POST /login           → auth-service        → cg_users (DDB)    → IAM: dynamodb:GetItem
    → POST /signup          → auth-service        → cg_users (DDB)    → IAM: dynamodb:PutItem

ALERTS TRACE:
  Alerts.js
    → GET  /alerts          → alert-service       → cg_alerts (DDB)   → IAM: dynamodb:Query
    → POST /alerts          → alert-service       → cg_alerts (DDB)   → IAM: dynamodb:PutItem
                                                                       → SNS: cg_security_alerts

ADMIN TRACE:
  Admin.js
    → GET /admin            → admin-service       → cg_alerts (DDB)   → IAM: dynamodb:Scan
                                                   → CloudWatch        → IAM: cloudwatch:GetMetric*

PROFILE TRACE:
  Profile.js
    → GET /skills           → skill-analysis-service → cg_audit_logs (DDB) → IAM: dynamodb:Query
                                                    → cg_skill_profiles(DDB)→ IAM: dynamodb:PutItem
    → GET /career           → career-intelligence   → cg_skill_profiles     → IAM: dynamodb:GetItem
                                                    → cg_career_profiles    → IAM: dynamodb:PutItem
    → GET /roadmap          → course-recommendation → cg_skill_profiles     → IAM: dynamodb:GetItem
```

---

## RULE 12 — NO SILENT ASSUMPTIONS

### Principle
> **If evidence is insufficient, STOP and ask. Never guess.**

If repository evidence, AWS evidence, or blueprint evidence is insufficient to determine the correct implementation, the AI must explicitly **STOP**.

The AI must then explain exactly:
1. What is **known**
2. What is **unknown**
3. What needs **verification**

### Absolute Prohibitions Under Rule 12
- ❌ Never invent missing architecture.
- ❌ Never fabricate behavior.
- ❌ Never implement based on assumptions.

---

AUDIT TRACE:
  AuditTrail.js
    → GET /audit            → audit-service       → cg_audit_logs     → IAM: dynamodb:Query

SESSIONS TRACE:
  Sessions.js
    → GET /sessions         → device-trust-service→ cg_device_sessions→ IAM: dynamodb:Query

AUTOMATION CHAIN:
  EventBridge (cg_hourly_automation)
    → automation-service    → control-service     → EC2 StopInstances
    → prediction-engine     → cg_predictions      → cg_settings (auto-shutdown)

NOTIFICATION CHAIN:
  alert-service → SNS (cg_security_alerts) → Email/SMS subscribers
  auth-service  → SES (OTP email)          → User email
  device-trust  → SNS + SES               → New device alert
```

### Knowledge Graph Maintenance

The knowledge graph **must be updated** every time:
- A new Lambda function is created
- A new API endpoint is added
- A new DynamoDB table is created
- A new React page or component is added
- A new EventBridge rule is configured
- A new SNS topic or subscription is added
- A new IAM permission is granted
- A new Terraform resource is defined

---

## APPENDIX A — CURRENT REPOSITORY MANIFEST

### Project Structure (Verified)

```
cloud-guardian-ui/
├── .claude/                          # Claude MCP settings
│   └── settings.local.json
├── .github/
│   └── workflows/
│       └── deploy.yml                # GitHub Actions CI/CD
├── src/
│   ├── App.js                        # Router + ProtectedRoute + AnimatePresence
│   ├── index.js                      # React entry point
│   ├── index.css                     # Global styles (42KB — dark navy theme)
│   ├── components/
│   │   ├── OnboardingWizard.js       # First-time user wizard
│   │   ├── Skeleton.js               # Loading skeleton components
│   │   └── Toast.js                  # Toast notification system
│   ├── layouts/
│   │   ├── MainLayout.js             # Sidebar + main content layout
│   │   └── MainLayout_backup.js      # Backup of original layout
│   └── pages/
│       ├── Admin.js                  # Admin panel with stats + charts
│       ├── Alerts.js                 # Alert management
│       ├── AuditTrail.js             # Audit log viewer
│       ├── Dashboard.js              # Main dashboard — EC2 metrics, risk score
│       ├── ForgotPassword.js         # OTP-based password reset
│       ├── Login.js                  # JWT login
│       ├── Profile.js                # Skill radar + career intelligence
│       ├── Sessions.js               # Device session management
│       ├── Settings.js               # Threshold config + panic stop
│       └── Signup.js                 # User registration + OTP
├── Lambda Services (each = separate deployment):
│   ├── auth_service_code/            # JWT + bcrypt + OTP
│   │   └── lambda_function.py
│   ├── prediction_engine_code/       # IsolationForest + temporal engine
│   │   └── lambda_function.py
│   ├── advisor_engine_lambda/        # Rule-based recommendations
│   ├── audit_service_lambda/         # Immutable event logging
│   ├── billing_service_lambda/       # Free-tier tracking
│   ├── career_intelligence_lambda/   # Role eligibility + salary
│   ├── course_recommendation_lambda/ # Cert mapping + roadmap
│   ├── device_trust_service_lambda/  # Device fingerprinting
│   ├── security_service_lambda/      # IAM analysis + SG scanning
│   └── skill_analysis_lambda/        # Error classification + scoring
├── terraform/
│   └── main.tf                       # IaC for DynamoDB, SNS, EventBridge, Lambda, API GW
├── CloudGuardianAI_Execution_Blueprint_v3.md  # Master blueprint
├── ENGINEERING_GOVERNANCE.md          # THIS FILE — governance protocol
├── Dockerfile                         # Multi-stage React build + nginx
├── docker-compose.yml                 # Frontend container orchestration
├── deploy_lambdas.py                  # Lambda deployment script
├── setup_endpoints.py                 # API Gateway setup script
├── package.json                       # React dependencies
└── README.md                          # Project documentation
```

### Technology Stack (Locked)

| Layer | Technology | Version | Status |
|-------|-----------|---------|--------|
| Frontend Framework | React | 19.2.5 | 🔒 LOCKED |
| Routing | react-router-dom | 7.14.1 | 🔒 LOCKED |
| Animation | framer-motion | 12.40.0 | 🔒 LOCKED |
| Charts | recharts | 3.8.1 | 🔒 LOCKED |
| Icons | lucide-react | 1.16.0 | 🔒 LOCKED |
| Build Tool | react-scripts (CRA) | 5.0.1 | 🔒 LOCKED |
| Backend | AWS Lambda (Python 3.12) | — | 🔒 LOCKED |
| Database | DynamoDB (PAY_PER_REQUEST) | — | 🔒 LOCKED |
| API Layer | API Gateway (REST) | — | 🔒 LOCKED |
| IaC | Terraform | — | 🔒 LOCKED |
| AI/ML | scikit-learn (IsolationForest, LinearRegression) | — | 🔒 LOCKED |

---

## APPENDIX B — CONTRACT REGISTRY

### API Endpoint Contracts

Every endpoint listed here is a **binding contract**. The response schema may be **extended** (new fields added) but never **reduced** (fields removed or renamed).

```
CONTRACT: GET /status
  Consumer: Dashboard.js
  Provider: usage-service Lambda
  Response must include: EC2 metrics (CPU, Network, Status)
  CORS: Access-Control-Allow-Origin: *

CONTRACT: GET /alerts
  Consumer: Alerts.js, Dashboard.js
  Provider: alert-service Lambda
  Response must include: alertId, message, severity, timestamp
  CORS: Access-Control-Allow-Origin: *

CONTRACT: POST /alerts
  Consumer: Alerts.js
  Provider: alert-service Lambda
  Body: { message, severity }
  Response must include: alertId confirmation

CONTRACT: GET /settings
  Consumer: Settings.js
  Provider: settings-service Lambda
  Response must include: threshold configs, auto_stop, safe_mode

CONTRACT: POST /settings
  Consumer: Settings.js
  Provider: settings-service Lambda
  Body: { threshold, auto_stop, safe_mode, preferences }

CONTRACT: POST /login
  Consumer: Login.js
  Provider: auth-service Lambda
  Body: { email, password }
  Response must include: token (JWT), user info
  On failure: { error: "message" }

CONTRACT: POST /signup
  Consumer: Signup.js
  Provider: auth-service Lambda
  Body: { email, password, name }
  Response must include: success confirmation

CONTRACT: GET /admin
  Consumer: Admin.js
  Provider: admin-service Lambda
  Response must include: alert counts, system health stats

CONTRACT: POST /stop
  Consumer: Settings.js
  Provider: control-service Lambda
  Response must include: EC2 stop confirmation
```

### DynamoDB Table Contracts

```
CONTRACT: cg_users
  PK: email (String)
  Required fields: email, password, role
  Accessed by: auth-service (read/write)
  IMMUTABLE: Primary key schema

CONTRACT: cg_settings
  PK: email (String)
  Required fields: threshold, auto_stop, safe_mode
  Accessed by: settings-service (read/write), automation-service (read)
  IMMUTABLE: Primary key schema

CONTRACT: cg_alerts
  PK: alertId (String)
  Required fields: alertId, message, severity, timestamp
  Accessed by: alert-service (read/write), admin-service (read)
  IMMUTABLE: Primary key schema

CONTRACT: CloudGuardian
  PK: id (String)
  Purpose: EC2 monitoring data cache
  Accessed by: usage-service (write), dashboard queries (read)
  IMMUTABLE: Primary key schema
```

---

## APPENDIX C — GOVERNANCE TEMPLATES

### Template 1: Pre-Implementation Checklist

Copy and fill for every feature:

```markdown
# Pre-Implementation Checklist — [Feature Name]

## Blueprint Reference
- Phase: [number]
- Task: [description from Blueprint v3]

## Repository Analysis
- [ ] All affected files read
- [ ] Dependency graph built
- [ ] Frontend → Backend mapping verified
- [ ] DynamoDB access patterns confirmed
- [ ] IAM permissions checked
- [ ] No contract violations detected

## Impact Analysis
- [ ] Affected files documented
- [ ] Affected Lambdas documented
- [ ] Affected pages documented
- [ ] Affected tables documented
- [ ] Regression risk assessed
- [ ] Rollback strategy defined

## Approval
- [ ] Ready for implementation
```

### Template 2: Post-Implementation Verification

```markdown
# Post-Implementation Verification — [Feature Name]

## Verification Gates
- [ ] Repository builds (npm run build)
- [ ] Lambda executes (CloudWatch logs clean)
- [ ] API Gateway responds (correct status codes)
- [ ] DynamoDB operations succeed
- [ ] Frontend renders correctly
- [ ] Regression tests pass
- [ ] Security review complete
- [ ] Performance acceptable

## Documentation Updates
- [ ] Blueprint v3 updated
- [ ] Traceability matrix updated
- [ ] README updated (if applicable)
- [ ] Knowledge graph updated

## Confidence Level
- Overall: [🟢 VERIFIED / 🔵 HIGH / 🟡 MEDIUM / 🔴 LOW]

## Status
- [ ] ✅ COMPLETE — all gates passed
- [ ] 🚧 IN PROGRESS — blocking gates: [list]
```

### Template 3: Knowledge Graph Update

```markdown
# Knowledge Graph Update — [Feature Name]

## New Traces Added
- [Page.js] → [/endpoint] → [lambda-function] → [DynamoDB table] → [IAM permission]

## Modified Traces
- [existing trace] — changed [what changed]

## New Dependencies
- [component A] now depends on [component B]

## New AWS Resources
- [resource type]: [resource name]
```

---

## GOVERNANCE PROTOCOL CHANGELOG

| Version | Date | Change |
|---------|------|--------|
| 1.0.0 | 2025-06-30 | Initial governance protocol — 11 rules + 3 appendices |

---

> **This document is a living protocol. It evolves with the project but never relaxes its standards.**
>
> **Every AI session begins by reading this document. Every implementation follows its rules.**
>
> **Cloud Guardian AI deserves engineering discipline, not just code generation.**
