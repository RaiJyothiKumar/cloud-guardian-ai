# 🛡️ Cloud Guardian AI

<div align="center">
  <h3>The Ultimate AI-Powered AWS Security & Career Intelligence Platform</h3>
  <p>A full-stack serverless platform built with React 19, Python 3.12, DynamoDB, API Gateway, and 16 AWS Lambda microservices.</p>
</div>

<br />

## 🌟 Overview

Cloud Guardian AI is a comprehensive cloud governance platform that continuously monitors your AWS environment using artificial intelligence. It acts as a digital bodyguard for your infrastructure while actively mapping your cloud usage to personalized career advancement paths.

**Current Status: 100% Complete — 16 Lambda functions coded, 10 React pages, full architecture deployed**

### 🔑 Key Features

1. **🚀 Multi-Tenant Enterprise Architecture (Phase 8)**
   - Strict data partitioning via DynamoDB with tenant ID (email)
   - Cross-account execution via STS (Security Token Service) AssumeRole
   - Verified admin verification tools parsing extensive multi-tenant telemetry payloads

1. **📊 Live EC2 Monitoring Dashboard**
   - Real-time CloudWatch metrics (CPU, Network I/O) with auto-refresh every 5 seconds
   - Animated risk gauge, free-tier usage tracking, and hourly activity behavioral charts
   - Live telemetry history with AreaChart visualization

2. **🧠 AI Prediction Engine (IsolationForest)**
   - Unsupervised anomaly detection using `scikit-learn` IsolationForest on 7-day CloudWatch data
   - Behavioral Temporal Engine using `LinearRegression` to predict inactive windows
   - Dynamic risk score (0-100) combining anomaly score, threshold breach, and CPU spike metrics

3. **🔐 Full Authentication System**
   - JWT (PyJWT) + bcrypt password hashing with 24-hour token expiry
   - OTP verification via AWS SES with SHA256 hashing and 10-minute TTL
   - Forgot password flow with email-based OTP recovery

4. **🎓 Career Intelligence Engine**
   - CloudTrail-based skill analysis across EC2, Lambda, IAM, and S3 domains
   - Role eligibility matching (Cloud Architect, Serverless Developer, Security Engineer)
   - Personalized learning roadmap with certification links (AWS Skill Builder, Coursera, Udemy)

5. **🔒 Security & Audit Engine**
   - IAM posture scanning (password policy, access key age rotation check)
   - EC2 Security Group vulnerability detection (0.0.0.0/0 open port scanning)
   - Device fingerprinting with trust scores and session management
   - Immutable DynamoDB audit trail with CSV export

6. **💰 Free-Tier Forecaster**
   - Real-time AWS Cost Explorer integration with cached fallback
   - EC2 hours usage tracking against 750-hour free-tier limit
   - Month-end cost and usage forecasting

7. **💅 Premium User Interface**
   - Dark navy theme with glassmorphism design system (42KB custom CSS)
   - Framer Motion page transitions with AnimatePresence
   - Dark/Light mode toggle with localStorage persistence
   - Responsive sidebar with mobile overlay navigation
   - Skeleton loading states, toast notifications, and onboarding wizard

---

## 🏗️ Architecture

```mermaid
graph TD
    A[React 19 Frontend] -->|REST API + JWT| B[AWS API Gateway]

    subgraph Lambda Microservices
        B -->|GET /status| C[usage-service]
        B -->|POST /login, /signup| D[auth-service]
        B -->|GET,POST /alerts| E[alert-service]
        B -->|GET,POST /settings| F[settings-service]
        B -->|GET /admin| G[admin-service]
        B -->|POST /stop| H[control-service]
        B -->|GET /predict| I[prediction-engine]
        B -->|GET /billing| J[billing-service]
        B -->|GET /advise| K[advisor-engine]
        B -->|GET /security| L[security-service]
        B -->|GET /audit| M[audit-service]
        B -->|GET /device-trust| N[device-trust-service]
        B -->|GET /skills| O[skill-analysis]
        B -->|GET /career| P[career-intelligence]
        B -->|GET /roadmap| Q[course-recommendation]
    end

    C -->|CloudWatch GetMetricStatistics| R[(AWS CloudWatch)]
    D -->|Read/Write| S[(DynamoDB: cg_users)]
    E -->|Read/Write| T[(DynamoDB: cg_alerts)]
    I -->|IsolationForest| R
    I -->|Store Predictions| U[(DynamoDB: cg_predictions)]
    L -->|DescribeSecurityGroups| V[(AWS IAM / EC2)]
    J -->|GetCostAndUsage| W[(AWS Cost Explorer)]
    O -->|LookupEvents| X[(AWS CloudTrail)]

    subgraph Automation
        Y[EventBridge cg_hourly_automation] -->|rate 1 hour| Z[automation-service]
        Z --> H
    end

    E -->|Publish Alert| AA[SNS: cg_security_alerts]
```

### DynamoDB Tables (10)

| Table | Primary Key | Purpose |
|-------|-------------|---------|
| `cg_users` | `email` | User accounts + bcrypt passwords |
| `cg_settings` | `email` | Threshold configs + governance settings |
| `cg_alerts` | `alertId` | Security incident records |
| `CloudGuardian` | `id` | EC2 monitoring data cache |
| `cg_audit_logs` | `userId` + `timestamp` | Immutable audit trail |
| `cg_device_sessions` | `sessionId` | Device fingerprints + trust scores |
| `cg_predictions` | `email` | IsolationForest results + risk scores |
| `cg_billing_history` | `email` | Free-tier usage + cost forecasts |
| `cg_skill_profiles` | `userId` | Cloud skill scores per category |
| `cg_career_profiles` | `userId` | Role eligibility + salary ranges |

### Frontend Pages (10)

| Page | Route | Description |
|------|-------|-------------|
| Dashboard | `/dashboard` | Live EC2 metrics, risk gauge, AI predictions, billing gauge |
| Settings | `/settings` | Threshold slider, auto-stop, panic stop with audit |
| Alerts | `/alerts` | Severity badges, search, filter, auto-refresh |
| Admin | `/admin` | Platform stats, bar charts, recent alert feed |
| Profile | `/profile` | Radar chart skills, career paths, learning roadmap |
| Audit Trail | `/audit` | Security posture, device trust, audit log table |
| Sessions | `/sessions` | Device cards with session revocation |
| Login | `/` | JWT login with split-panel design |
| Signup | `/signup` | Registration with OTP verification |
| Forgot Password | `/forgot-password` | OTP-based password reset |

---

## 🚀 Getting Started

### Prerequisites
- Node.js (v18+)
- AWS CLI configured with active credentials
- Python 3.12+
- Docker & Docker Compose (Optional)

### Local UI Development
```bash
# Install dependencies
npm install

# Start the local development server on http://localhost:3000
npm start
```

### Docker Deployment
```bash
docker-compose up -d --build
```
*The app will be available at `http://localhost:8080`*

### Infrastructure as Code (Terraform)
```bash
cd terraform
terraform init
terraform plan    # Review changes
terraform apply   # Deploy (creates DynamoDB tables, SNS, EventBridge, Lambda, API Gateway)
```

---

## 🛠️ Tech Stack

| Layer | Technology | Version |
|-------|-----------|---------|
| Frontend | React, React Router, Framer Motion, Recharts, Lucide React | 19, 7, 12, 3, 1 |
| Styling | Vanilla CSS (Custom Design System) | — |
| Backend | AWS Lambda (Python 3.12) | 16 microservices |
| API | Amazon API Gateway (REST) | prod stage |
| Database | Amazon DynamoDB (PAY_PER_REQUEST) | 10 tables |
| AI/ML | scikit-learn (IsolationForest, LinearRegression) | CPU-only, free tier |
| Auth | JWT (PyJWT) + bcrypt + OTP (SES) | HS256, 24hr expiry |
| DevOps | Docker, GitHub Actions CI/CD, Terraform | — |
| Monitoring | CloudWatch, CloudTrail, SNS, EventBridge | — |

---

## 📁 Project Structure

```
cloud-guardian-ui/
├── src/
│   ├── App.js                         # Router + ProtectedRoute + AnimatePresence
│   ├── index.css                      # Design system (42KB)
│   ├── components/                    # OnboardingWizard, Skeleton, Toast
│   ├── layouts/MainLayout.js          # Sidebar + responsive layout
│   └── pages/                         # 10 React pages
├── auth_service_code/                 # JWT + bcrypt + OTP (713 lines)
├── prediction_engine_code/            # IsolationForest + temporal (681 lines)
├── security_service_lambda/           # IAM + SG scanning
├── billing_service_lambda/            # Free-tier tracking
├── skill_analysis_lambda/             # CloudTrail skill scoring
├── career_intelligence_lambda/        # Role eligibility
├── course_recommendation_lambda/      # Cert mapping
├── device_trust_service_lambda/       # Device fingerprinting
├── audit_service_lambda/              # Immutable logging
├── advisor_engine_lambda/             # Rule-based advice
├── terraform/main.tf                  # IaC definitions
├── ENGINEERING_GOVERNANCE.md          # 11-rule governance protocol
├── TRACEABILITY_MATRIX.md             # Component relationship truth
├── CloudGuardianAI_Execution_Blueprint_v3.md
├── Dockerfile                         # Multi-stage React build
├── docker-compose.yml                 # Container orchestration
└── .github/workflows/deploy.yml       # CI/CD pipeline
```

---

## 👨‍💻 Author

Built as a capstone engineering project demonstrating full-stack expertise across Cloud Architecture, AI/ML integration, Security, and modern Frontend UI/UX design.
