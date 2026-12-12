import { DEFAULT_ACCOUNT_ID } from "../config/api";

const DEMO_USER_EMAIL = "demo@cloudguardian.ai";
const DEMO_TENANT_ID = "demo-org-001";

function buildDemoJwt(email = DEMO_USER_EMAIL, role = "SUPEROWNER", tenantId = DEMO_TENANT_ID) {
  const header = btoa(JSON.stringify({ alg: "HS256", typ: "JWT" }));
  const payload = btoa(JSON.stringify({ email, role, tenantId, iat: Math.floor(Date.now() / 1000) }));
  return `${header}.${payload}.demo-signature`;
}

export function getDemoAuthSession(email = DEMO_USER_EMAIL) {
  return {
    token: buildDemoJwt(email, "SUPEROWNER", DEMO_TENANT_ID),
    refreshToken: "demo-refresh-token-001",
    sessionId: "cg_sess_demo_9f2a4c1e",
    email,
    role: "SUPEROWNER",
    tenantId: DEMO_TENANT_ID,
    mfaEnabled: false,
    organizationName: "Cloud Guardian Demo Org"
  };
}

function jsonResponse(data, status = 200) {
  return new Response(JSON.stringify(data), {
    status,
    headers: { "Content-Type": "application/json" }
  });
}

function parseBody(options) {
  if (!options || !options.body) return {};
  try {
    return typeof options.body === "string" ? JSON.parse(options.body) : options.body;
  } catch {
    return {};
  }
}

const nowIso = () => new Date().toISOString();
const hoursAgoIso = (h) => new Date(Date.now() - h * 3600 * 1000).toISOString();

// In-session mutable demo stores
let demoSettings = {
  threshold: 80,
  autoStop: true,
  safeMode: true
};

let demoAlerts = [
  {
    alertId: "ALT-2026-091",
    email: DEMO_USER_EMAIL,
    timestamp: hoursAgoIso(1),
    level: "HIGH",
    severity: "HIGH",
    status: "DETECTED",
    message: "Public S3 bucket exposure detected on customer-telemetry-staging",
    rootCause: "PutBucketPublicAccessBlock disabled public ACL restrictions",
    evidence: ["s3:PutBucketPublicAccessBlock", "Region: us-east-1", "Actor: deploy-ci-role"],
    affectedResources: ["arn:aws:s3:::customer-telemetry-staging"],
    occurrences: 2,
    firstSeen: hoursAgoIso(3),
    lastSeen: hoursAgoIso(1)
  },
  {
    alertId: "ALT-2026-092",
    email: DEMO_USER_EMAIL,
    timestamp: hoursAgoIso(4),
    level: "MEDIUM",
    severity: "MEDIUM",
    status: "INVESTIGATING",
    message: "Unusual SSH ingress rule (0.0.0.0/0:22) added to staging security group",
    rootCause: "AuthorizeSecurityGroupIngress opened TCP/22 globally",
    evidence: ["sg-0a41f92c88b1e2", "Port: 22/tcp", "CIDR: 0.0.0.0/0"],
    affectedResources: ["arn:aws:ec2:us-east-1:123456789012:security-group/sg-0a41f92c88b1e2"],
    occurrences: 1,
    firstSeen: hoursAgoIso(4),
    lastSeen: hoursAgoIso(4)
  },
  {
    alertId: "ALT-2026-093",
    email: DEMO_USER_EMAIL,
    timestamp: hoursAgoIso(10),
    level: "SAFE",
    severity: "SAFE",
    status: "RESOLVED",
    message: "Idle EC2 instance auto-remediation completed within safe threshold",
    rootCause: "CPU utilization < 4% for 60 consecutive minutes",
    evidence: ["i-098ab34cd56ef7890", "CPU avg: 2.1%"],
    affectedResources: ["i-098ab34cd56ef7890"],
    occurrences: 1,
    firstSeen: hoursAgoIso(10),
    lastSeen: hoursAgoIso(10)
  }
];

let demoApiKeys = [
  {
    keyId: "cg_key_prod_84a1f9c2",
    name: "GitHub Actions CI/CD",
    createdAt: hoursAgoIso(240),
    lastUsedAt: hoursAgoIso(2),
    status: "ACTIVE"
  },
  {
    keyId: "cg_key_siem_12b7e301",
    name: "SIEM Telemetry Forwarder",
    createdAt: hoursAgoIso(480),
    lastUsedAt: hoursAgoIso(12),
    status: "ACTIVE"
  }
];

let demoApprovals = [
  {
    approvalId: "REQ-401",
    requestId: "REQ-401",
    tenantId: DEMO_TENANT_ID,
    action: "AUTO_STOP_PRODUCTION_EC2",
    status: "PENDING",
    requestedBy: "secops-engineer@cloudguardian.ai",
    requestedByRole: "ENGINEER",
    createdAt: hoursAgoIso(2),
    expiresAt: new Date(Date.now() + 46 * 3600000).toISOString(),
    approversRequired: ["ADMIN", "OWNER"],
    actionPayload: { instanceId: "i-0c9e8d7a6b5f4e3d2", region: "us-east-1", reason: "Sustained CPU anomaly > 94%" },
    approvals: []
  },
  {
    approvalId: "REQ-398",
    requestId: "REQ-398",
    tenantId: DEMO_TENANT_ID,
    action: "ROTATE_KMS_KEY_POLICY",
    status: "EXECUTED",
    requestedBy: "admin@cloudguardian.ai",
    requestedByRole: "ADMIN",
    createdAt: hoursAgoIso(36),
    expiresAt: new Date(Date.now() + 12 * 3600000).toISOString(),
    approversRequired: ["ADMIN", "OWNER"],
    actionPayload: { keyAlias: "alias/cloudguardian-data-key", enforceExternalId: true },
    approvals: [{ approvedBy: DEMO_USER_EMAIL, decision: "APPROVED" }]
  }
];

let demoChannels = [
  {
    channelId: "ch-slack-secops",
    type: "SLACK",
    config: { webhookUrl: "https://hooks.slack.com/services/DEMO/SECOPS/WEBHOOK" },
    severityFilter: ["CRITICAL", "HIGH"],
    digestMode: "IMMEDIATE",
    enabled: true
  },
  {
    channelId: "ch-email-oncall",
    type: "EMAIL",
    config: { email: "oncall-secops@cloudguardian.ai" },
    severityFilter: ["CRITICAL"],
    digestMode: "IMMEDIATE",
    enabled: true
  }
];

let demoGovernancePolicies = [
  {
    service: "ec2",
    securityRiskThreshold: 80,
    costRiskThreshold: 75,
    performanceRiskThreshold: 80,
    availabilityRiskThreshold: 85,
    automationRules: [
      {
        conditions: [{ metric: "CPU_PERCENT", operator: "LESS_THAN", value: 5 }],
        conditionLogic: "ALL",
        action: "SUGGEST_STOP",
        automationLevel: 2
      }
    ],
    workingHoursPolicy: { timezone: "UTC", peakStart: "09:00", peakEnd: "17:00", weekdaysOnly: true }
  },
  {
    service: "rds",
    securityRiskThreshold: 85,
    costRiskThreshold: 80,
    performanceRiskThreshold: 80,
    availabilityRiskThreshold: 90,
    automationRules: [],
    workingHoursPolicy: { timezone: "UTC", peakStart: "08:00", peakEnd: "18:00", weekdaysOnly: true }
  },
  {
    service: "s3",
    securityRiskThreshold: 95,
    costRiskThreshold: 70,
    performanceRiskThreshold: 80,
    availabilityRiskThreshold: 90,
    automationRules: [],
    workingHoursPolicy: { timezone: "UTC", peakStart: "09:00", peakEnd: "17:00", weekdaysOnly: true }
  },
  {
    service: "_notifications",
    preferences: { digestMode: "IMMEDIATE", includeLowRisk: false }
  }
];

let demoPolicyHistory = [
  {
    timestampService: `${hoursAgoIso(24)}#ec2`,
    timestamp: hoursAgoIso(24),
    service: "ec2",
    previousValue: { ...demoGovernancePolicies[0] },
    newValue: { ...demoGovernancePolicies[0] },
    changedBy: DEMO_USER_EMAIL,
    reason: "Initial baseline EC2 governance policy"
  }
];

const DEMO_ADVISOR_FINDINGS = [
  {
    findingId: "SEC-01",
    pillar: "SECURITY",
    title: "S3 Bucket Access Control & KMS Encryption Review",
    description: "Enforce Block Public Access and SSE-KMS encryption across staging telemetry buckets.",
    impact: "HIGH",
    effort: "EASY",
    resourceId: "arn:aws:s3:::customer-telemetry-staging",
    remediationSteps: [
      "Open AWS S3 Console -> Bucket Permissions",
      "Enable Block Public Access for all 4 settings",
      "Verify default encryption uses AWS-KMS (SSE-KMS)"
    ],
    awsDocsUrl: "https://docs.aws.amazon.com/AmazonS3/latest/userguide/access-control-block-public-access.html",
    occurrences: 1,
    firstSeen: hoursAgoIso(6),
    lastSeen: nowIso()
  },
  {
    findingId: "COST-01",
    pillar: "COST",
    title: "Idle EC2 Compute Right-Sizing Opportunity",
    description: "2 EC2 instances averaged under 6% CPU utilization over the past 72 hours.",
    impact: "MEDIUM",
    effort: "EASY",
    resourceId: "i-098ab34cd56ef7890",
    remediationSteps: [
      "Review CloudWatch CPU & NetworkIn metrics",
      "Downsize from t3.large to t3.small or schedule off-hours stop"
    ],
    awsDocsUrl: "https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/ec2-instance-resize.html",
    occurrences: 2,
    firstSeen: hoursAgoIso(12),
    lastSeen: nowIso()
  },
  {
    findingId: "PERF-01",
    pillar: "PERFORMANCE",
    title: "Lambda Memory Allocation Tuning",
    description: "Security scanner functions show headroom to optimize duration/cost ratio.",
    impact: "LOW",
    effort: "EASY",
    resourceId: "arn:aws:lambda:us-east-1:demo:function:security-service",
    remediationSteps: ["Run AWS Lambda Power Tuning", "Adjust memory from 512MB to 1024MB"],
    awsDocsUrl: "https://docs.aws.amazon.com/lambda/latest/dg/configuration-memory.html",
    occurrences: 1,
    firstSeen: hoursAgoIso(24),
    lastSeen: nowIso()
  },
  {
    findingId: "REL-01",
    pillar: "RELIABILITY",
    title: "Enable Multi-AZ Failover on Production RDS",
    description: "Primary PostgreSQL instance currently runs in a single Availability Zone.",
    impact: "HIGH",
    effort: "MEDIUM",
    resourceId: "arn:aws:rds:us-east-1:demo:db:cg-prod-db",
    remediationSteps: ["Open RDS Console -> Modify DB", "Enable Multi-AZ deployment"],
    awsDocsUrl: "https://docs.aws.amazon.com/AmazonRDS/latest/UserGuide/Concepts.MultiAZ.html",
    occurrences: 1,
    firstSeen: hoursAgoIso(48),
    lastSeen: nowIso()
  },
  {
    findingId: "OPS-01",
    pillar: "OPERATIONAL_EXCELLENCE",
    title: "Verify AWS Config Continuous Recording",
    description: "Ensure AWS Config recorder is active in all monitored regions.",
    impact: "MEDIUM",
    effort: "EASY",
    resourceId: "arn:aws:config:us-east-1:demo:recorder/default",
    remediationSteps: ["Navigate to AWS Config -> Settings", "Enable recording for all supported resources"],
    awsDocsUrl: "https://docs.aws.amazon.com/config/latest/developerguide/stop-start-recorder.html",
    occurrences: 1,
    firstSeen: hoursAgoIso(72),
    lastSeen: nowIso()
  }
];

function getConnectionsStore() {
  try {
    const raw = localStorage.getItem("cg_aws_connections_list");
    if (raw) return JSON.parse(raw);
  } catch {}
  const initial = [
    {
      accountId: DEFAULT_ACCOUNT_ID,
      roleArn: `arn:aws:iam::${DEFAULT_ACCOUNT_ID}:role/CloudGuardianReadOnlyRole`,
      alias: `Demo AWS Sandbox (${DEFAULT_ACCOUNT_ID})`,
      status: "CONNECTED",
      connectedAt: hoursAgoIso(48)
    }
  ];
  try {
    localStorage.setItem("cg_aws_connections_list", JSON.stringify(initial));
  } catch {}
  return initial;
}

export async function handleDemoRequest(url, options = {}) {
  const method = (options.method || "GET").toUpperCase();
  const body = parseBody(options);
  let pathname = url;
  let searchParams = new URLSearchParams();
  try {
    const parsedUrl = new URL(url, window.location.origin);
    pathname = parsedUrl.pathname.replace(/^\/prod/, "");
    searchParams = parsedUrl.searchParams;
  } catch {
    pathname = url.split("?")[0];
  }

  // ── Auth & Invites ─────────────────────────────────────────
  if (pathname.endsWith("/login") || pathname.endsWith("/login-mfa")) {
    return jsonResponse(getDemoAuthSession(body.email || DEMO_USER_EMAIL));
  }
  if (pathname.endsWith("/refresh")) {
    const s = getDemoAuthSession();
    return jsonResponse({ token: s.token, refreshToken: s.refreshToken });
  }
  if (pathname.endsWith("/send-otp") || pathname.endsWith("/verify-otp") || pathname.endsWith("/forgot-password") || pathname.endsWith("/reset-password") || pathname.endsWith("/accept-recovery")) {
    return jsonResponse({ message: "Demo Mode action completed successfully.", verified: true });
  }
  if (pathname.endsWith("/recover-account")) {
    return jsonResponse({ token: "demo-recovery-token-90210", message: "Recovery link generated." });
  }
  if (pathname.includes("/invite") && method === "GET") {
    return jsonResponse({ valid: true, invitedBy: DEMO_USER_EMAIL, inviteeEmail: "newmember@cloudguardian.ai", role: "ENGINEER", isNewUser: true });
  }
  if (pathname.includes("/accept-invite")) {
    return jsonResponse({ message: "Invitation accepted in Demo Mode." });
  }
  if (pathname.includes("/invite") && method === "POST") {
    return jsonResponse({
      emailSent: true,
      inviteToken: `demo-inv-${Date.now()}`,
      inviteLink: `${window.location.origin}/accept-invite?token=demo-inv-${Date.now()}`
    });
  }
  if (pathname.includes("/invite") && method === "DELETE") {
    return jsonResponse({ message: "Invite revoked." });
  }

  // ── Sessions ───────────────────────────────────────────────
  if (pathname.endsWith("/sessions/export")) {
    const csv = "sessionId,device,ip,location,status\ncg_sess_demo_9f2a,MacBook Pro (macOS),198.51.100.42,San Francisco US,ACTIVE";
    return jsonResponse({ exportUrl: `data:text/csv;charset=utf-8,${encodeURIComponent(csv)}` });
  }
  if (pathname.endsWith("/admin/sessions")) {
    return jsonResponse({ totalActive: 12, newToday: 4, highRisk: 1, revokedToday: 2 });
  }
  if (pathname.endsWith("/sessions")) {
    const scope = searchParams.get("scope");
    const activeList = [
      {
        sessionId: "cg_sess_demo_9f2a4c1e",
        displaySessionId: "cg_sess_****4c1e",
        device: "MacBook Pro (macOS)",
        browser: "Chrome 131",
        ip: "198.51.100.42",
        location: "San Francisco, US",
        loginTime: hoursAgoIso(1),
        riskScore: 8
      },
      {
        sessionId: "cg_sess_demo_7b12d09a",
        displaySessionId: "cg_sess_****d09a",
        device: "iPhone 16 Pro (iOS)",
        browser: "Safari Mobile",
        ip: "203.0.113.19",
        location: "San Jose, US",
        loginTime: hoursAgoIso(6),
        riskScore: 14
      }
    ];
    if (scope === "history") {
      return jsonResponse({ sessions: activeList, total: activeList.length });
    }
    return jsonResponse({
      currentDevice: activeList[0],
      recentActivity: [activeList[1]],
      suspiciousSessions: [
        {
          sessionId: "cg_sess_susp_33e9",
          displaySessionId: "cg_sess_****33e9",
          device: "Unknown Linux CLI",
          browser: "Headless Python/boto3",
          ip: "185.220.101.4",
          location: "Frankfurt, DE",
          loginTime: hoursAgoIso(3),
          riskScore: 87
        }
      ]
    });
  }
  if (pathname.endsWith("/revoke-session") || pathname.endsWith("/revoke-all-sessions")) {
    return jsonResponse({ success: true, message: "Session revocation simulated in Demo Mode." });
  }

  // ── API Keys ───────────────────────────────────────────────
  if (pathname.endsWith("/api-keys")) {
    if (method === "GET") return jsonResponse({ apiKeys: demoApiKeys });
    if (method === "POST") {
      const id = `cg_key_${Math.random().toString(36).slice(2, 10)}`;
      const rawKey = `cg_live_demo_${Math.random().toString(36).slice(2, 14)}`;
      demoApiKeys = [
        { keyId: id, name: body.name || "Demo Key", createdAt: nowIso(), lastUsedAt: null, status: "ACTIVE" },
        ...demoApiKeys
      ];
      return jsonResponse({ keyId: id, rawKey, message: "API key created." });
    }
    if (method === "DELETE") {
      const keyId = searchParams.get("keyId");
      demoApiKeys = demoApiKeys.map((k) => (k.keyId === keyId ? { ...k, status: "REVOKED" } : k));
      return jsonResponse({ message: "API key revoked." });
    }
  }

  // ── Dashboard / Telemetry / Billing / AI ───────────────────
  if (pathname.endsWith("/dashboard-summary")) {
    return jsonResponse({
      healthBar: {
        collectorStatus: "HEALTHY",
        collectorsHealthy: 6,
        collectorsTotal: 6,
        awsConnected: true,
        lastSyncRelative: "Just now",
        resourcesDiscovered: 24,
        aiConfidence: 94
      }
    });
  }
  if (pathname.endsWith("/status")) {
    const history = Array.from({ length: 12 }, (_, idx) => ({
      time: new Date(Date.now() - (11 - idx) * 5 * 60 * 1000).toISOString(),
      value: Math.round(28 + Math.sin(idx * 0.7) * 9 + (idx % 3) * 2)
    }));
    const hourlyHistogram = {};
    for (let h = 0; h < 24; h++) {
      hourlyHistogram[String(h)] = h >= 9 && h <= 17 ? 12 + (h % 5) * 3 : 2 + (h % 3);
    }
    return jsonResponse({
      verified: true,
      source: "AWS_CLOUDWATCH",
      lastFetched: nowIso(),
      error: null,
      value: {
        usage: 34,
        status: "RUNNING",
        risk: "SAFE",
        score: 94,
        threshold: demoSettings.threshold,
        prediction: "Workload stable — normal operating window (94% confidence)",
        advisor: "Right-size 2 idle staging EC2 instances to save ~$42/mo and enforce SSE-KMS on public S3 staging bucket.",
        hourlyHistogram,
        workingHourProfile: {
          timezone: "UTC",
          peakHours: [9, 10, 11, 13, 14, 15, 16, 17],
          quietHours: [0, 1, 2, 3, 4, 5, 6, 7, 8, 18, 19, 20, 21, 22, 23],
          learnedDays: 14,
          status: "LEARNED"
        },
        history
      }
    });
  }
  if (pathname.endsWith("/billing") || pathname.endsWith("/free-tier")) {
    return jsonResponse({
      forecast: { cost: "18.42" },
      free_tier_services: [
        { service: "Amazon EC2 (t2.micro / t3.micro)", currentUsage: 412, limit: 750, unit: "hrs", percentUsed: 55 },
        { service: "Amazon S3 Standard Storage", currentUsage: 1.8, limit: 5, unit: "GB", percentUsed: 36 },
        { service: "AWS Lambda Invocations", currentUsage: 185000, limit: 1000000, unit: "reqs", percentUsed: 19 },
        { service: "Amazon DynamoDB Storage", currentUsage: 3.4, limit: 25, unit: "GB", percentUsed: 14 }
      ]
    });
  }
  if (pathname.endsWith("/predict")) {
    return jsonResponse({
      verified: true,
      source: "AI_PREDICTION_ENGINE",
      lastFetched: nowIso(),
      prediction: "Workload stable — 0 anomalies forecasted over next 6 hours",
      aiScore: 94,
      confidence: 96
    });
  }
  if (pathname.endsWith("/advise")) {
    const pillar = (searchParams.get("pillar") || "all").toUpperCase();
    const filtered = pillar === "ALL" ? DEMO_ADVISOR_FINDINGS : DEMO_ADVISOR_FINDINGS.filter((f) => f.pillar === pillar);
    return jsonResponse({
      verified: true,
      source: "AWS_ADVISOR_ENGINE",
      lastFetched: nowIso(),
      dataPoints: filtered.length,
      error: null,
      value: filtered
    });
  }
  if (pathname.endsWith("/discovery")) {
    return jsonResponse({
      verified: true,
      source: "AWS_DISCOVERY_ENGINE",
      lastFetched: nowIso(),
      dataPoints: 24,
      error: null,
      value: [
        { service: "EC2", resourceType: "INSTANCE", lifecycleState: "IDLE", count: 2 },
        { service: "EC2", resourceType: "INSTANCE", lifecycleState: "RUNNING", count: 3 },
        { service: "LAMBDA", resourceType: "FUNCTION", lifecycleState: "ACTIVE", count: 12 },
        { service: "S3", resourceType: "BUCKET", lifecycleState: "PUBLIC_EXPOSED", count: 1 },
        { service: "S3", resourceType: "BUCKET", lifecycleState: "ACTIVE", count: 4 },
        { service: "RDS", resourceType: "DB_INSTANCE", lifecycleState: "AVAILABLE", count: 1 },
        { service: "IAM", resourceType: "ROLE", lifecycleState: "ROOT_KEY_ACTIVE", count: 1 }
      ]
    });
  }

  // ── Security, Compliance, Attack Paths, Timeline, Audit ────
  if (pathname.endsWith("/security/posture")) {
    return jsonResponse({
      score: 91,
      findings: [
        {
          id: "FIND-101",
          severity: "CRITICAL",
          title: "S3 Bucket Public Access Block Disabled",
          resource: "arn:aws:s3:::customer-telemetry-staging",
          remediation: {
            cli: "aws s3api put-public-access-block --bucket customer-telemetry-staging --public-access-block-configuration BlockPublicAcls=true,IgnorePublicAcls=true,BlockPublicPolicy=true,RestrictPublicBuckets=true"
          }
        },
        {
          id: "FIND-102",
          severity: "HIGH",
          title: "Security Group Ingress Open on Port 22",
          resource: "sg-0a41f92c88b1e2",
          remediation: {
            cli: "aws ec2 revoke-security-group-ingress --group-id sg-0a41f92c88b1e2 --protocol tcp --port 22 --cidr 0.0.0.0/0"
          }
        }
      ]
    });
  }
  if (pathname.endsWith("/security")) {
    return jsonResponse({
      score: 91,
      status: "HEALTHY",
      vulnerabilities: [
        "Public Access Block disabled on s3://customer-telemetry-staging",
        "TCP/22 open to 0.0.0.0/0 on staging security group sg-0a41f92c88b1e2"
      ]
    });
  }
  if (pathname.endsWith("/compliance")) {
    return jsonResponse({
      "CIS AWS v1.5": { score: 92 },
      "SOC 2 Type II": { score: 88 },
      "ISO 27001": { score: 90 },
      "PCI DSS": { score: 84 }
    });
  }
  if (pathname.endsWith("/security/attack-paths")) {
    return jsonResponse({
      attack_paths: [
        {
          entryPoint: "Internet (0.0.0.0/0:22)",
          pivot: "EC2 Bastion (sg-0a41f92c88b1e2)",
          target: "S3 Bucket (customer-telemetry-staging)",
          description: "Unrestricted SSH ingress paired with permissive instance role allows lateral read access to staging S3 objects."
        },
        {
          entryPoint: "Exposed IAM Access Key",
          pivot: "AssumeRole (deploy-ci-role)",
          target: "DynamoDB (cg_audit_logs)",
          description: "Long-lived CI credential without ExternalId condition could query telemetry tables."
        }
      ]
    });
  }
  if (pathname.endsWith("/security/timeline")) {
    return jsonResponse({
      events: [
        { timestamp: hoursAgoIso(1), title: "S3 Public Exposure Detected", severity: "HIGH" },
        { timestamp: hoursAgoIso(4), title: "Security Group Ingress Modified", severity: "MEDIUM" },
        { timestamp: hoursAgoIso(10), title: "Auto-Stop Guard Executed", severity: "SAFE" }
      ]
    });
  }
  if (pathname.endsWith("/security/scan") && method === "POST") {
    return jsonResponse({ jobId: "demo-scan-001", status: "QUEUED" });
  }
  if (pathname.includes("/security/scan/")) {
    return jsonResponse({ jobId: "demo-scan-001", status: "COMPLETE", progress: 100, findingsCount: 2 });
  }
  if (pathname.endsWith("/device-trust")) {
    return jsonResponse({
      overall_trust_score: 94,
      active_sessions: [
        { device: "MacBook Pro (macOS)", browser: "Chrome 131", ip: "198.51.100.42", location: "San Francisco, US", trust_score: 96 },
        { device: "iPhone 16 Pro (iOS)", browser: "Safari Mobile", ip: "203.0.113.19", location: "San Jose, US", trust_score: 91 }
      ]
    });
  }
  if (pathname.endsWith("/audit") || pathname.endsWith("/audit/export")) {
    const events = [
      { eventId: "evt-101", timestamp: hoursAgoIso(1), eventType: "AWS_CONNECTION_VERIFIED", user: DEMO_USER_EMAIL, resourceType: "IAM_ROLE", resourceId: DEFAULT_ACCOUNT_ID, sourceIP: "198.51.100.42", region: "us-east-1", result: "SUCCESS", risk: "LOW" },
      { eventId: "evt-102", timestamp: hoursAgoIso(3), eventType: "SECURITY_POSTURE_SCAN", user: "system-scheduler", resourceType: "EC2_FLEET", resourceId: "us-east-1", sourceIP: "10.0.12.4", region: "us-east-1", result: "SUCCESS", risk: "LOW" },
      { eventId: "evt-103", timestamp: hoursAgoIso(6), eventType: "UNAUTHORIZED_SSH_ATTEMPT", user: "external-actor", resourceType: "SECURITY_GROUP", resourceId: "sg-0a41f92c88b1e2", sourceIP: "185.220.101.4", region: "us-east-1", result: "FAILURE", risk: "HIGH" },
      { eventId: "evt-104", timestamp: hoursAgoIso(48), eventType: "POLICY_ROLLBACK_CHECKPOINT", user: DEMO_USER_EMAIL, resourceType: "GOVERNANCE", resourceId: "ec2-policy", sourceIP: "198.51.100.42", region: "us-east-1", result: "SUCCESS", risk: "MEDIUM" }
    ];
    if (pathname.endsWith("/audit/export") || searchParams.get("export") === "true") {
      const fmt = searchParams.get("format") || "csv";
      if (fmt === "json") {
        return new Response(JSON.stringify({ events }, null, 2), { status: 200, headers: { "Content-Type": "application/json" } });
      }
      const csv = ["timestamp,eventId,user,eventType,resourceType,resourceId,sourceIP,region,result,risk", ...events.map((e) => `${e.timestamp},${e.eventId},${e.user},${e.eventType},${e.resourceType},${e.resourceId},${e.sourceIP},${e.region},${e.result},${e.risk}`)].join("\n");
      return new Response(csv, { status: 200, headers: { "Content-Type": "text/csv" } });
    }
    return jsonResponse({ events });
  }

  // ── Alerts ─────────────────────────────────────────────────
  if (pathname.endsWith("/alerts")) {
    if (method === "GET") {
      const scope = searchParams.get("scope") || "active";
      const list = scope === "archive"
        ? demoAlerts.filter((a) => a.status === "ARCHIVED")
        : demoAlerts.filter((a) => a.status !== "ARCHIVED");
      return jsonResponse(list);
    }
    if (method === "PUT") {
      demoAlerts = demoAlerts.map((a) =>
        a.timestamp === body.timestamp ? { ...a, status: body.status } : a
      );
      return jsonResponse({ message: "Alert updated." });
    }
    if (method === "DELETE") {
      const ts = searchParams.get("timestamp");
      demoAlerts = demoAlerts.filter((a) => a.timestamp !== ts);
      return jsonResponse({ message: "Alert deleted." });
    }
  }

  // ── Approvals ──────────────────────────────────────────────
  if (pathname.includes("/approvals/")) {
    const parts = pathname.split("/");
    const action = parts[parts.length - 1];
    const reqId = parts[parts.length - 2];
    const nextStatus = action === "approve" ? "EXECUTED" : "REJECTED";
    demoApprovals = demoApprovals.map((a) =>
      a.requestId === reqId || a.approvalId === reqId
        ? {
            ...a,
            status: nextStatus,
            approvals: [
              ...(a.approvals || []),
              {
                approvedBy: DEMO_USER_EMAIL,
                approvedAt: new Date().toISOString(),
                decision: action === "approve" ? "APPROVED" : "REJECTED",
                comment: body.comment || `Action ${action}d in Demo Mode`
              }
            ]
          }
        : a
    );
    return jsonResponse({ message: `Approval ${action}d.`, approvalId: reqId, requestId: reqId, status: nextStatus });
  }
  if (pathname.endsWith("/approvals")) {
    if (method === "POST") {
      const reqId = `REQ-${Math.floor(500 + Math.random() * 499)}`;
      const createdTs = nowIso();
      const expIso = new Date(Date.now() + 48 * 3600000).toISOString();
      const item = {
        approvalId: reqId,
        requestId: reqId,
        tenantId: DEMO_TENANT_ID,
        action: body.action || "AUTOMATION_EXECUTE",
        status: "PENDING",
        requestedBy: DEMO_USER_EMAIL,
        requestedByRole: "SUPEROWNER",
        createdAt: createdTs,
        expiresAt: expIso,
        approversRequired: body.approversRequired || ["ADMIN", "OWNER"],
        actionPayload: body.actionPayload || {},
        approvals: []
      };
      demoApprovals = [item, ...demoApprovals];
      return jsonResponse({ message: "Approval request created", approvalId: reqId, requestId: reqId, status: "PENDING", expiresAt: expIso }, 201);
    }
    const statusFilter = (searchParams.get("status") || "ALL").toUpperCase();
    const list = statusFilter === "ALL" ? demoApprovals : demoApprovals.filter((a) => a.status === statusFilter);
    return jsonResponse(list);
  }

  // ── Settings / Team / MFA / Connections / Governance / Notifications ──
  if (pathname.endsWith("/settings")) {
    if (method === "GET") return jsonResponse(demoSettings);
    if (method === "POST") {
      demoSettings = {
        threshold: body.threshold ?? demoSettings.threshold,
        autoStop: body.autoStop ?? demoSettings.autoStop,
        safeMode: body.safeMode ?? demoSettings.safeMode
      };
      return jsonResponse({ message: "Demo settings saved.", settings: demoSettings });
    }
  }
  if (pathname.endsWith("/emergency/action") && method === "POST") {
    const reqId = `EMG-${Math.floor(500 + Math.random() * 499)}`;
    const createdTs = nowIso();
    const expIso = new Date(Date.now() + 48 * 3600000).toISOString();
    demoApprovals = [
      {
        approvalId: reqId,
        requestId: reqId,
        tenantId: DEMO_TENANT_ID,
        action: "EMERGENCY_ACTION",
        status: "PENDING",
        requestedBy: DEMO_USER_EMAIL,
        requestedByRole: "SUPEROWNER",
        createdAt: createdTs,
        expiresAt: expIso,
        approversRequired: ["ADMIN", "OWNER"],
        actionPayload: { emergencyAction: body.action || "QUARANTINE_RESOURCE", resourceId: body.resourceId || "demo-resource" },
        approvals: []
      },
      ...demoApprovals
    ];
    return jsonResponse({ message: "Emergency approval request queued.", approvalId: reqId, requestId: reqId, status: "PENDING" }, 201);
  }
  if (pathname.endsWith("/optimize/recommendations") && method === "GET") {
    return jsonResponse({
      count: 3,
      recommendations: [
        { recommendationId: "rec-ec2-stop-01", action: "EC2_STOP", resourceId: "i-0c9e8d7a6b5f4e3d2", resourceType: "EC2_INSTANCE", tags: { env: "staging" }, estimatedMonthlySavings: 42.5, recommendedLevel: "LEVEL_2_APPROVAL", safeForLevel3: true, reason: "Idle compute (<5% CPU over 168h)" },
        { recommendationId: "rec-ebs-snap-02", action: "EBS_SNAPSHOT_FLAG", resourceId: "vol-0demo000unattached", resourceType: "EBS_VOLUME", tags: { env: "dev" }, estimatedMonthlySavings: 14.0, recommendedLevel: "LEVEL_2_APPROVAL", safeForLevel3: true, reason: "Unattached EBS volume > 14 days" },
        { recommendationId: "rec-rds-stop-03", action: "RDS_STOP_START", resourceId: "cg-tenant-db", resourceType: "RDS_INSTANCE", tags: { env: "production" }, estimatedMonthlySavings: 68.0, recommendedLevel: "LEVEL_2_APPROVAL", safeForLevel3: false, reason: "RDS protected by Safety Floor for Level 3" }
      ]
    });
  }
  if (pathname.endsWith("/optimize/evaluate") && method === "POST") {
    const resObj = body.resource || body;
    const tags = resObj.tags || {};
    const envTag = String(tags.env || tags.Environment || "").toLowerCase();
    const rType = String(resObj.resourceType || "").toUpperCase();
    const level = String(body.automationLevel || "LEVEL_2_APPROVAL").toUpperCase();
    const isProtected = envTag === "prod" || envTag === "production" || ["RDS_CLUSTER", "RDS_INSTANCE", "DYNAMODB_TABLE", "S3_BUCKET"].includes(rType) || String(tags.protected || "").toLowerCase() === "true" || resObj.hasCustomerData === true;
    if (level === "LEVEL_3_AUTO" && isProtected) {
      return jsonResponse({
        evaluatedCount: 1, executedCount: 0, queuedCount: 0, blockedCount: 1,
        blocked: true, status: "BLOCKED_BY_SAFETY_FLOOR",
        reason: "Blocked by Safety Floor: production/database/protected resources cannot auto-execute",
        results: [{ resourceId: resObj.resourceId || "unknown", status: "BLOCKED_BY_SAFETY_FLOOR", executed: false, blocked: true }]
      });
    }
    if (level === "LEVEL_2_APPROVAL") {
      const optId = `OPT-${Math.floor(500 + Math.random() * 499)}`;
      demoApprovals = [{
        approvalId: optId, requestId: optId, tenantId: DEMO_TENANT_ID,
        action: "AUTOMATION_EXECUTE", status: "PENDING", requestedBy: DEMO_USER_EMAIL,
        requestedByRole: "SUPEROWNER", createdAt: nowIso(),
        expiresAt: new Date(Date.now() + 48 * 3600000).toISOString(),
        approversRequired: ["ADMIN", "OWNER"],
        actionPayload: { optimizationAction: body.action || "EC2_STOP", resourceId: resObj.resourceId || "demo-res" },
        approvals: []
      }, ...demoApprovals];
      return jsonResponse({ evaluatedCount: 1, executedCount: 0, queuedCount: 1, blockedCount: 0, blocked: false, status: "PENDING_APPROVAL", approvalId: optId, results: [{ approvalId: optId, status: "PENDING_APPROVAL" }] });
    }
    return jsonResponse({ evaluatedCount: 1, executedCount: 1, queuedCount: 0, blockedCount: 0, blocked: false, status: "EXECUTED", results: [{ status: "EXECUTED", executed: true }] });
  }
  if (pathname.endsWith("/stop") || pathname.endsWith("/transfer-ownership")) {
    return jsonResponse({ message: "Action simulated safely in Demo Mode." });
  }
  if (pathname.endsWith("/team")) {
    return jsonResponse({
      members: [
        { email: DEMO_USER_EMAIL, role: "SUPEROWNER", status: "ACTIVE" },
        { email: "secops-lead@cloudguardian.ai", role: "ADMIN", status: "ACTIVE" },
        { email: "cloud-engineer@cloudguardian.ai", role: "ENGINEER", status: "ACTIVE" },
        { email: "auditor@cloudguardian.ai", role: "VIEWER", status: "ACTIVE" }
      ]
    });
  }
  if (pathname.endsWith("/mfa-setup")) {
    return jsonResponse({
      uri: `otpauth://totp/CloudGuardianAI:${DEMO_USER_EMAIL}?secret=JBSWY3DPEHPK3PXP&issuer=CloudGuardianAI`,
      secret: "JBSWY3DPEHPK3PXP"
    });
  }
  if (pathname.endsWith("/mfa-verify") || pathname.endsWith("/mfa-disable")) {
    return jsonResponse({ message: "MFA state updated in Demo Mode." });
  }
  if (pathname.endsWith("/governance/history")) {
    const svc = (searchParams.get("service") || "").toLowerCase();
    const filtered = svc ? demoPolicyHistory.filter((h) => (h.service || "ec2").toLowerCase() === svc) : demoPolicyHistory;
    return jsonResponse({ history: filtered });
  }
  if (pathname.endsWith("/governance/rollback") || pathname.endsWith("/settings/rollback")) {
    const svc = (searchParams.get("service") || body.service || "ec2").toLowerCase();
    const targetTs = String(searchParams.get("to") || body.to || "").split("#")[0];
    const snap = demoPolicyHistory.find((h) => (h.service || "").toLowerCase() === svc && h.timestamp === targetTs);
    if (!snap) {
      return jsonResponse({ message: "Policy snapshot not found" }, 404);
    }
    const restored = { ...(snap.previousValue || snap.newValue), service: svc };
    const idx = demoGovernancePolicies.findIndex((p) => p.service === svc);
    if (idx >= 0) demoGovernancePolicies[idx] = restored;
    else demoGovernancePolicies.push(restored);
    const ts = nowIso();
    demoPolicyHistory = [
      { timestampService: `${ts}#${svc}`, timestamp: ts, service: svc, previousValue: restored, newValue: restored, changedBy: DEMO_USER_EMAIL, reason: `Rollback to snapshot ${targetTs}` },
      ...demoPolicyHistory
    ];
    return jsonResponse({ message: "Governance policy rolled back.", policy: restored });
  }
  if (pathname.endsWith("/governance")) {
    if (method === "GET") return jsonResponse({ policies: demoGovernancePolicies });
    if (method === "POST") {
      const svc = (body.service || "ec2").toLowerCase();
      const idx = demoGovernancePolicies.findIndex((p) => p.service === svc);
      const previousValue = idx >= 0 ? { ...demoGovernancePolicies[idx] } : { service: svc };
      const updatedPolicy = idx >= 0 ? { ...demoGovernancePolicies[idx], ...body, service: svc } : { ...body, service: svc };
      if (idx >= 0) demoGovernancePolicies[idx] = updatedPolicy;
      else demoGovernancePolicies.push(updatedPolicy);
      const ts = nowIso();
      demoPolicyHistory = [
        {
          timestampService: `${ts}#${svc}`,
          timestamp: ts,
          service: svc,
          previousValue,
          newValue: updatedPolicy,
          changedBy: DEMO_USER_EMAIL,
          reason: body.reason || `Updated ${svc.toUpperCase()} governance policy`
        },
        ...demoPolicyHistory
      ];
      return jsonResponse({ message: "Governance policy saved.", policy: updatedPolicy });
    }
  }
  if (pathname.endsWith("/notifications")) {
    if (method === "GET") return jsonResponse(demoChannels);
    if (method === "POST") {
      const created = { channelId: `ch-${Date.now()}`, ...body };
      demoChannels = [created, ...demoChannels];
      return jsonResponse(created);
    }
    if (method === "DELETE") {
      const cid = searchParams.get("channelId");
      demoChannels = demoChannels.filter((c) => c.channelId !== cid);
      return jsonResponse({ message: "Channel deleted." });
    }
  }
  if (pathname.includes("/connections")) {
    const saved = getConnectionsStore();
    if (method === "GET") return jsonResponse({ connections: saved });
    if (method === "POST") {
      const roleArn = (body.roleArn || "").trim();
      if (!roleArn || roleArn.includes("fake") || roleArn.includes("123456789012")) {
        return jsonResponse({
          message: "STS validation failed. Please ensure the Trust Policy is correct and grants Cloud Guardian access.",
          error: "AccessDenied"
        }, 400);
      }
      const accIdMatch = roleArn.match(/::(\d+):/);
      const accountId = accIdMatch ? accIdMatch[1] : DEFAULT_ACCOUNT_ID;
      const newConn = {
        accountId,
        roleArn,
        alias: body.alias || `AWS Account (${accountId})`,
        status: "CONNECTED",
        connectedAt: nowIso()
      };
      const updated = [...saved.filter((c) => c.accountId !== accountId), newConn];
      localStorage.setItem("cg_aws_connections_list", JSON.stringify(updated));
      return jsonResponse({ message: "AWS account connected successfully.", connection: newConn });
    }
    if (method === "DELETE") {
      const parts = pathname.split("/");
      const accId = parts[parts.length - 1];
      const updated = saved.filter((c) => c.accountId !== accId);
      localStorage.setItem("cg_aws_connections_list", JSON.stringify(updated));
      return jsonResponse({ message: "Connection removed successfully." });
    }
  }

  // ── Settings Support Access Consent (O.12) ─────────────────
  if (pathname.endsWith("/settings/support-access")) {
    const saved = JSON.parse(localStorage.getItem("cg_demo_support_access") || '{"supportAccessGranted":false,"supportAccessExpiresAt":"","supportAccessGrantedBy":""}');
    if (method === "POST") {
      const body = parseBody(options);
      const granted = Boolean(body.granted);
      const next = {
        tenantId: DEMO_TENANT_ID,
        supportAccessGranted: granted,
        supportAccessExpiresAt: granted ? new Date(Date.now() + 24 * 3600 * 1000).toISOString() : "",
        supportAccessGrantedBy: granted ? DEMO_USER_EMAIL : "",
      };
      localStorage.setItem("cg_demo_support_access", JSON.stringify(next));
      return jsonResponse({ message: granted ? "24-hour Support Access consent granted." : "Support Access consent revoked.", ...next });
    }
    return jsonResponse({ tenantId: DEMO_TENANT_ID, ...saved });
  }

  // ── SaaS Admin Control Plane (B.8, O.1-O.14) ───────────────
  if (pathname.endsWith("/admin/broadcast")) {
    const current = JSON.parse(localStorage.getItem("cg_demo_broadcast") || '{"active":false,"message":"","severity":"INFO","author":"demo@cloudguardian.ai","updatedAt":""}');
    if (method === "POST") {
      const body = parseBody(options);
      const msg = String(body.message || "").trim();
      const next = {
        active: Boolean(body.active) && Boolean(msg),
        message: msg,
        severity: String(body.severity || "INFO").toUpperCase(),
        author: DEMO_USER_EMAIL,
        updatedAt: nowIso(),
      };
      localStorage.setItem("cg_demo_broadcast", JSON.stringify(next));
      return jsonResponse({ message: "Global broadcast updated", broadcast: next });
    }
    return jsonResponse(current);
  }

  if (pathname.endsWith("/admin/impersonate") && method === "POST") {
    const body = parseBody(options);
    const consent = JSON.parse(localStorage.getItem("cg_demo_support_access") || "{}");
    const valid = Boolean(consent.supportAccessGranted) && consent.supportAccessExpiresAt && new Date(consent.supportAccessExpiresAt) > new Date();
    if (!valid) {
      return jsonResponse({ message: "Support access consent is not active or has expired for this tenant (O.12)." }, 403);
    }
    const tid = body.tenantId || DEMO_TENANT_ID;
    return jsonResponse({
      token: buildDemoJwt("viewer@demo-org.ai", "VIEWER", tid),
      tenantId: tid,
      email: "viewer@demo-org.ai",
      role: "VIEWER",
      impersonation: true,
      impersonatedBy: DEMO_USER_EMAIL,
      masked: true,
      expiresAt: new Date(Date.now() + 3600 * 1000).toISOString(),
    });
  }

  if (pathname.endsWith("/admin/tenants")) {
    const savedTenants = JSON.parse(
      localStorage.getItem("cg_demo_tenants") ||
        JSON.stringify([
          {
            tenantId: DEMO_TENANT_ID,
            name: "Cloud Guardian Demo Org",
            plan: "Enterprise",
            status: "ACTIVE",
            awsConnectedAccounts: 2,
            memberCount: 3,
            users: [
              { email: DEMO_USER_EMAIL, role: "SUPEROWNER", status: "ACTIVE" },
              { email: "secops@cloudguardian.ai", role: "ADMIN", status: "ACTIVE" },
              { email: "auditor@cloudguardian.ai", role: "VIEWER", status: "ACTIVE" },
            ],
            quotas: { maxAccounts: 25, maxResources: 500, maxAlerts: 5000, maxSessions: 100 },
            usage: { accounts: 2, resources: 48, alerts: demoAlerts.length, sessions: 3 },
          },
          {
            tenantId: "sandbox-org-002",
            name: "Sandbox Engineering Team",
            plan: "Free",
            status: "ACTIVE",
            awsConnectedAccounts: 1,
            memberCount: 1,
            users: [{ email: "sandbox-user@cloudguardian.local", role: "TEAMOWNER", status: "ACTIVE" }],
            quotas: { maxAccounts: 2, maxResources: 25, maxAlerts: 100, maxSessions: 5 },
            usage: { accounts: 1, resources: 6, alerts: 2, sessions: 1 },
          },
        ])
    );
    return jsonResponse({ tenants: savedTenants, totalTenants: savedTenants.length });
  }

  if (pathname.endsWith("/admin/tenant-quota") && method === "POST") {
    const body = parseBody(options);
    const saved = JSON.parse(localStorage.getItem("cg_demo_tenants") || "[]");
    const q = body.quotas || body;
    const next = saved.map((t) =>
      t.tenantId === body.tenantId
        ? {
            ...t,
            quotas: {
              ...(t.quotas || {}),
              maxAccounts: Number(q.maxAccounts || 5),
              maxResources: Number(q.maxResources || 50),
              maxAlerts: Number(q.maxAlerts || 500),
            },
          }
        : t
    );
    if (next.length) localStorage.setItem("cg_demo_tenants", JSON.stringify(next));
    return jsonResponse({ message: "Tenant quotas updated", tenantId: body.tenantId });
  }

  if (pathname.endsWith("/admin/tenant-plan") && method === "POST") {
    const body = parseBody(options);
    const saved = JSON.parse(localStorage.getItem("cg_demo_tenants") || "[]");
    const next = saved.map((t) => (t.tenantId === body.tenantId ? { ...t, plan: body.plan || "Pro" } : t));
    if (next.length) localStorage.setItem("cg_demo_tenants", JSON.stringify(next));
    return jsonResponse({ message: `Tenant plan switched to ${body.plan}`, tenantId: body.tenantId, plan: body.plan });
  }

  if (pathname.endsWith("/admin/tenant-status") && method === "POST") {
    const body = parseBody(options);
    const saved = JSON.parse(localStorage.getItem("cg_demo_tenants") || "[]");
    const act = String(body.action || body.status || "").toLowerCase();
    const targetStatus = act.startsWith("susp") ? "SUSPENDED" : "ACTIVE";
    const next = saved.map((t) => (t.tenantId === body.tenantId ? { ...t, status: targetStatus } : t));
    if (next.length) localStorage.setItem("cg_demo_tenants", JSON.stringify(next));
    return jsonResponse({ message: `Tenant status set to ${targetStatus}`, tenantId: body.tenantId, status: targetStatus });
  }

  if (pathname.endsWith("/admin/platform-health")) {
    return jsonResponse({ totalTenants: 2, activeTenants: 2, activeSessionsCount: 4, openAlertsCount: demoAlerts.length, tenantIsolationStatus: "PASSED", region: "us-east-1" });
  }
  if (pathname.endsWith("/admin/reliability")) {
    return jsonResponse({ uptimePercent30d: 99.96, slaStatus: "ON_TARGET", mttrMinutes: 11.4, errorBudgetRemainingPercent: 86, p50Ms: 34, p95Ms: 112, p99Ms: 185 });
  }
  if (pathname.endsWith("/admin/deployments")) {
    return jsonResponse({
      versionTag: "v3.2.0",
      gitSha: "demo-head-2b3",
      status: "SUCCESS",
      rollbackAvailable: true,
      lambdaServices: [
        { name: "auth_service_code", version: "$LATEST", runtime: "python3.12" },
        { name: "admin_service_code", version: "$LATEST", runtime: "python3.12" },
        { name: "optimization_engine_lambda", version: "$LATEST", runtime: "python3.12" },
      ],
    });
  }
  if (pathname.endsWith("/admin/ai-health")) {
    return jsonResponse({
      models: [
        { modelName: "cloudguardian-isolation-forest-v1", avgConfidence: 94.2, falsePositiveRate: 2.3, predictionCount: 18 },
        { modelName: "well-architected-advisor-v2", avgConfidence: 96.2, falsePositiveRate: 1.1, predictionCount: 30 },
      ],
    });
  }
  if (pathname.endsWith("/admin/incidents")) {
    return jsonResponse({
      tenantCount: 1,
      masked: false,
      totalCritical: 1,
      totalHigh: 2,
      commonCauses: [
        { cause: "Public S3 Bucket ACL Exposure", count: 1 },
        { cause: "IAM Privilege Escalation Path", count: 2 },
      ],
    });
  }
  if (pathname.endsWith("/admin/alert-trends")) {
    return jsonResponse({
      avgResolutionMinutes: 14.5,
      topAlertTypes: [
        { type: "IAM_PRIVILEGE_ESCALATION", count: 5 },
        { type: "EC2_IDLE_CPU_SPIKE", count: 4 },
        { type: "PUBLIC_PORT_22_EXPOSED", count: 3 },
      ],
    });
  }
  if (pathname.endsWith("/admin/security-overview")) {
    return jsonResponse({ masked: false, tenantCount: 2, avgSecurityScore: 89, attackPathsDetected: 3, findingsBySeverity: { CRITICAL: 1, HIGH: 2, MEDIUM: 1, LOW: 0 } });
  }
  if (pathname.endsWith("/admin/user-analytics")) {
    return jsonResponse({
      totalUsers: 14,
      dau: 9,
      mau: 14,
      highRiskUsersCount: 1,
      featureAdoption: { awsConnectedPercent: 100, mfaEnabledPercent: 78.6 },
    });
  }
  if (pathname.endsWith("/admin/reports/generate") && method === "POST") {
    const body = parseBody(options);
    const rType = body.reportType || "DAILY_HEALTH";
    return jsonResponse({
      reportId: `rep-${Date.now()}`,
      reportType: rType,
      generatedAt: nowIso(),
      format: "html",
      htmlContent: `<html><body><h1>Cloud Guardian ${rType}</h1><p>Generated in Demo Mode at ${nowIso()}</p></body></html>`,
    });
  }
  if (pathname.endsWith("/admin/admin-audit")) {
    return jsonResponse({
      retentionDays: 90,
      events: [
        { timestamp: hoursAgoIso(1), actorEmail: DEMO_USER_EMAIL, actorRole: "SUPEROWNER", eventType: "VIEWED_TENANT", action: "Listed hierarchical tenant inventory" },
        { timestamp: hoursAgoIso(2), actorEmail: DEMO_USER_EMAIL, actorRole: "SUPEROWNER", eventType: "BROADCAST_UPDATED", action: "Updated global announcement banner" },
      ],
    });
  }

  // ── Admin ──────────────────────────────────────────────────
  if (pathname.endsWith("/admin")) {
    return jsonResponse({
      total_users: 14,
      total_alerts: demoAlerts.length,
      high_risk_alerts: demoAlerts.filter((a) => a.level === "HIGH").length,
      recent_alerts: demoAlerts
    });
  }

  // ── Skills / Career / Roadmap / Module P.1-P.13 (Profile Command Center) ──
  const defaultProfileState = {
    resumeData: {
      fileName: "architect_cv.pdf",
      parsedSource: "TEXT_PAYLOAD",
      skills: ["AWS", "IAM & Security", "Infrastructure as Code", "Kubernetes", "Python"],
      certifications: ["AWS Certified Solutions Architect"],
      roles: ["Cloud Security Architect"],
      experienceYears: 6,
      textPreview: "Senior Cloud Security Engineer with 6 years in AWS, Terraform, Kubernetes, and Python.",
      uploadedAt: hoursAgoIso(12),
    },
    githubData: {
      username: "cloudguardian-demo",
      repoCount: 6,
      totalStars: 28,
      commitConsistencyScore: 86,
      devopsMaturity: "Advanced",
      hasIaC: true,
      hasCicd: true,
      hasDocker: true,
      verifiedSkills: ["AWS", "Infrastructure as Code", "Python", "CI/CD & DevOps"],
      languages: { Python: 4, HCL: 2 },
    },
    linkedinData: {
      headline: "Senior Cloud Security Engineer | Zero-Trust & FinOps",
      seniority: "Senior",
      skills: ["AWS", "IAM & Security", "Python"],
    },
    verifiedGrowth: {},
    certifications: [
      { certId: "CERT-DEMO1", name: "AWS Certified Security - Specialty", provider: "AWS", status: "EARNED", earnedDate: "2026-04-10" },
    ],
    mentorSessions: [
      {
        sessionId: "MNT-DEMO01",
        persona: "Security Engineer",
        targetRole: "cloud-security-architect",
        question: "Which gaps should I close first?",
        feedback: "Focus on verifying claimed container orchestration skills and automated IAM boundaries.",
        actionItems: ["Verify Kubernetes RBAC baseline lab", "Review least-privilege SCP boundary templates"],
        createdAt: hoursAgoIso(4),
      },
    ],
    interviewSessions: [
      {
        sessionId: "INT-DEMO01",
        targetRole: "cloud-security-architect",
        focusSkill: "IAM & Security",
        questions: [
          { category: "STAR Behavioral", question: "Describe remediating an over-privileged IAM role across multiple AWS accounts.", rubric: "Quantified risk reduction and guardrails." },
          { category: "Technical Deep-Dive", question: "How do KMS envelope encryption and ExternalId STS trust policies protect multi-tenant platforms?", rubric: "Prevents confused deputy and limits blast radius." },
          { category: "System Design", question: "Design an automated CloudWatch -> Anomaly -> Approval workflow with zero-downtime safety floors.", rubric: "SQS decoupling + safety floor + immutable audit." },
        ],
        createdAt: hoursAgoIso(6),
      },
    ],
  };
  const getDemoProfile = () => JSON.parse(localStorage.getItem("cg_demo_profile_p13") || JSON.stringify(defaultProfileState));
  const saveDemoProfile = (p) => localStorage.setItem("cg_demo_profile_p13", JSON.stringify(p));

  if (pathname.endsWith("/skills")) {
    return jsonResponse({
      userId: DEMO_USER_EMAIL,
      tenantId: DEMO_TENANT_ID,
      maturity: "Proficient",
      achievements: ["Security Champion", "Multi-Tenant Guard"],
      skills: [
        { skill: "IAM & Security", level: "Expert", score: 92 },
        { skill: "Monitoring & Observability", level: "Intermediate", score: 84 },
        { skill: "Infrastructure as Code", level: "Intermediate", score: 85 },
        { skill: "AWS Compute & Serverless", level: "Intermediate", score: 82 },
        { skill: "Cloud Storage", level: "Intermediate", score: 78 },
      ],
    });
  }

  if (pathname.endsWith("/profile/resume")) {
    const prof = getDemoProfile();
    if (method === "POST") {
      const body = parseBody(options);
      const next = {
        ...prof,
        resumeData: {
          ...prof.resumeData,
          fileName: body.fileName || "uploaded_resume.txt",
          textPreview: (body.resumeText || prof.resumeData.textPreview).slice(0, 400),
          uploadedAt: nowIso(),
        },
      };
      saveDemoProfile(next);
      return jsonResponse({ userId: DEMO_USER_EMAIL, resumeData: next.resumeData });
    }
    return jsonResponse({ userId: DEMO_USER_EMAIL, resumeData: prof.resumeData });
  }

  if (pathname.endsWith("/profile/linkedin") && method === "POST") {
    const body = parseBody(options);
    const prof = getDemoProfile();
    const next = {
      ...prof,
      linkedinData: {
        headline: body.headline || prof.linkedinData.headline,
        seniority: "Senior",
        skills: ["AWS", "IAM & Security", "Python", "Infrastructure as Code"],
      },
    };
    saveDemoProfile(next);
    return jsonResponse({ userId: DEMO_USER_EMAIL, linkedinData: next.linkedinData });
  }

  if (pathname.endsWith("/profile/github") && method === "POST") {
    const body = parseBody(options);
    const prof = getDemoProfile();
    const next = {
      ...prof,
      githubData: { ...prof.githubData, username: body.githubUsername || prof.githubData.username },
    };
    saveDemoProfile(next);
    return jsonResponse({ userId: DEMO_USER_EMAIL, githubData: next.githubData });
  }

  if (pathname.endsWith("/profile/knowledge-graph")) {
    const prof = getDemoProfile();
    const growth = prof.verifiedGrowth || {};
    const k8sVerified = Boolean(growth.Kubernetes?.verified);
    const dockerVerified = Boolean(growth.Docker?.verified);
    const nodes = [
      { skill: "IAM & Security", level: "Expert", sources: ["AWS", "RESUME", "LINKEDIN"], verified: true, status: "VERIFIED", confidence: 92, evidence: ["AWS CloudTrail telemetry", "Resume skill match"] },
      { skill: "Infrastructure as Code", level: "Intermediate", sources: ["GITHUB", "RESUME"], verified: true, status: "VERIFIED", confidence: 86, evidence: ["GitHub Terraform modules"] },
      { skill: "AWS", level: "Intermediate", sources: ["GITHUB", "CERTIFICATION", "RESUME"], verified: true, status: "VERIFIED", confidence: 88, evidence: ["Verified certification & GitHub repos"] },
      { skill: "Python", level: "Intermediate", sources: ["GITHUB", "RESUME"], verified: true, status: "VERIFIED", confidence: 84, evidence: ["GitHub Python repositories"] },
      {
        skill: "Kubernetes",
        level: k8sVerified ? "Intermediate" : "Beginner",
        sources: k8sVerified ? ["RESUME", "GROWTH_LAB"] : ["RESUME"],
        verified: k8sVerified,
        status: k8sVerified ? "VERIFIED" : "CLAIMED_UNVERIFIED",
        confidence: k8sVerified ? 80 : 35,
        evidence: [k8sVerified ? "Verified via Growth Loop lab" : "Claimed on Resume (awaiting lab verification)"],
      },
      ...(dockerVerified
        ? [{ skill: "Docker", level: "Intermediate", sources: ["GROWTH_LAB"], verified: true, status: "VERIFIED", confidence: 78, evidence: ["Verified via Growth Loop lab"] }]
        : []),
    ];
    const verifiedCount = nodes.filter((n) => n.verified).length;
    return jsonResponse({
      userId: DEMO_USER_EMAIL,
      nodes,
      summary: { totalSkills: nodes.length, verifiedCount, claimedUnverifiedCount: nodes.length - verifiedCount },
    });
  }

  if (pathname.endsWith("/profile/verify-growth") && method === "POST") {
    const body = parseBody(options);
    const skill = searchParams.get("skill") || body.skill || "Kubernetes";
    const prof = getDemoProfile();
    const next = {
      ...prof,
      verifiedGrowth: { ...(prof.verifiedGrowth || {}), [skill]: { verified: true, verifiedAt: nowIso() } },
    };
    saveDemoProfile(next);
    const verifiedCnt = 4 + Object.keys(next.verifiedGrowth).length;
    return jsonResponse({
      userId: DEMO_USER_EMAIL,
      skill,
      verified: true,
      careerScore: Math.min(99, 68 + Object.keys(next.verifiedGrowth).length * 7),
      verifiedCount: verifiedCnt,
    });
  }

  if (pathname.endsWith("/career")) {
    const prof = getDemoProfile();
    const growthBonus = Object.keys(prof.verifiedGrowth || {}).length * 6;
    const baseArch = Math.min(99, 86 + growthBonus);
    const baseDevops = Math.min(99, 78 + growthBonus);
    const target = searchParams.get("targetRole") || "cloud-security-architect";
    const matchPercent = target === "senior-devops" ? baseDevops : baseArch;
    return jsonResponse({
      targetRole: target,
      targetRoleTitle: target === "senior-devops" ? "Senior DevOps Engineer" : "Cloud Security Architect",
      matchPercent,
      salaryRange: target === "senior-devops" ? "$145,000 - $188,000 USD" : "$168,000 - $222,000 USD",
      prepTimeEstimate: growthBonus > 0 ? "Ready Now" : "2-4 weeks",
      strongSkills: ["IAM & Security", "Infrastructure as Code", "AWS", ...Object.keys(prof.verifiedGrowth || {})],
      weakSkills: prof.verifiedGrowth?.Kubernetes ? [] : ["Kubernetes"],
      missingSkills: prof.verifiedGrowth?.Docker ? [] : ["Docker"],
      applyLinks: [{ platform: "LinkedIn Jobs", url: "https://www.linkedin.com/jobs/search/?keywords=Cloud%20Security%20Architect" }],
      knowledgeGraphBacked: true,
      career_paths: [
        { roleId: "cloud-security-architect", title: "Cloud Security Architect", match: baseArch, matchPercent: baseArch, readiness: "High", salary_range: "$168k - $222k" },
        { roleId: "senior-devops", title: "Senior DevOps Engineer", match: baseDevops, matchPercent: baseDevops, readiness: "High", salary_range: "$145k - $188k" },
      ],
    });
  }

  if (pathname.endsWith("/market/intelligence")) {
    const role = searchParams.get("targetRole") || "cloud-security-architect";
    const loc = (searchParams.get("location") || "US").toUpperCase();
    const salaryMap = {
      US: role === "senior-devops" ? "$145,000 - $188,000 USD" : "$168,000 - $222,000 USD",
      IN: role === "senior-devops" ? "₹2,800,000 - ₹4,400,000 INR" : "₹3,400,000 - ₹5,600,000 INR",
      EU: role === "senior-devops" ? "€95,000 - €130,000 EUR" : "€112,000 - €152,000 EUR",
    };
    return jsonResponse({
      roleId: role,
      location: loc,
      market: {
        roleId: role,
        location: loc,
        salaryRange: salaryMap[loc] || salaryMap.US,
        demandTrendYoY: role === "cloud-security-architect" ? "+31% YoY" : "+22% YoY",
        openRolesEstimate: loc === "US" ? 9400 : loc === "IN" ? 5200 : 4800,
        certificationROI: [
          { cert: "AWS Certified Security - Specialty", avgLift: "+18%", demandIndex: 96 },
          { cert: "AWS Certified Solutions Architect - Associate", avgLift: "+14%", demandIndex: 94 },
        ],
      },
    });
  }

  if (pathname.endsWith("/profile/mentor-session")) {
    const prof = getDemoProfile();
    if (method === "POST") {
      const body = parseBody(options);
      const session = {
        sessionId: `MNT-${Date.now().toString().slice(-5)}`,
        persona: body.persona || "Security Engineer",
        targetRole: body.targetRole || "cloud-security-architect",
        question: body.question || "",
        feedback: `${body.persona || "Security Engineer"} Advice: Prioritize closing unverified claims via Growth Loop labs and automating IAM permission boundaries.`,
        actionItems: ["Verify remaining CLAIMED_UNVERIFIED skills", "Complete 1 System Design mock session"],
        createdAt: nowIso(),
      };
      const next = { ...prof, mentorSessions: [session, ...(prof.mentorSessions || [])] };
      saveDemoProfile(next);
      return jsonResponse({ userId: DEMO_USER_EMAIL, session });
    }
    return jsonResponse({ userId: DEMO_USER_EMAIL, sessions: prof.mentorSessions || [] });
  }

  if (pathname.endsWith("/profile/interview-prep") && method === "POST") {
    const body = parseBody(options);
    const prof = getDemoProfile();
    const focus = body.focusSkill || "IAM & Security";
    const session = {
      sessionId: `INT-${Date.now().toString().slice(-5)}`,
      targetRole: body.targetRole || "cloud-security-architect",
      focusSkill: focus,
      questions: [
        { category: "STAR Behavioral", question: `Tell me about resolving a critical cloud exposure involving ${focus}.`, rubric: "Situation, risk quantification, automated guardrail." },
        { category: "Technical Deep-Dive", question: `How do you validate ${focus} controls across multi-tenant environments?`, rubric: "Least privilege & automated tests." },
        { category: "System Design", question: "Design an approval-gated autonomous cloud remediation pipeline.", rubric: "Event-driven queue + safety floor." },
      ],
      createdAt: nowIso(),
    };
    const next = { ...prof, interviewSessions: [session, ...(prof.interviewSessions || [])] };
    saveDemoProfile(next);
    return jsonResponse({ userId: DEMO_USER_EMAIL, session });
  }

  if (pathname.endsWith("/profile/interview-sessions")) {
    const prof = getDemoProfile();
    return jsonResponse({ userId: DEMO_USER_EMAIL, sessions: prof.interviewSessions || [] });
  }

  if (pathname.endsWith("/profile/certifications")) {
    const prof = getDemoProfile();
    if (method === "POST") {
      const body = parseBody(options);
      const certEntry = {
        certId: `CERT-${Date.now().toString().slice(-4)}`,
        name: body.name || "AWS Certification",
        provider: body.provider || "AWS",
        status: "EARNED",
      };
      const next = { ...prof, certifications: [...(prof.certifications || []), certEntry] };
      saveDemoProfile(next);
      return jsonResponse({ userId: DEMO_USER_EMAIL, certification: certEntry, certifications: next.certifications });
    }
    return jsonResponse({ userId: DEMO_USER_EMAIL, certifications: prof.certifications || [] });
  }

  if (pathname.endsWith("/profile/learning-progress")) {
    const prof = getDemoProfile();
    const extraGrowth = Object.keys(prof.verifiedGrowth || {}).length;
    const score = Math.min(99, 80 + extraGrowth * 6);
    return jsonResponse({
      userId: DEMO_USER_EMAIL,
      careerScore: score,
      verifiedSkillsCount: 4 + extraGrowth,
      claimedUnverifiedCount: prof.verifiedGrowth?.Kubernetes ? 0 : 1,
      certsCount: (prof.certifications || []).length,
      interviewCount: (prof.interviewSessions || []).length,
      mentorCount: (prof.mentorSessions || []).length,
      growthStreakDays: 3 + extraGrowth * 2,
      achievements: [
        { id: "ach_first_source", title: "Profile Signal Connected", rarity: "COMMON", criteria: "Sync at least 1 skill source", earned: true },
        { id: "ach_zero_trust", title: "Zero-Trust Practitioner", rarity: "RARE", criteria: "Verify IAM & Security capability", earned: true },
        { id: "ach_iac_master", title: "Infrastructure as Code Architect", rarity: "RARE", criteria: "Verify Terraform capability", earned: true },
        { id: "ach_full_guardian", title: "Full-Spectrum Cloud Guardian", rarity: "EPIC", criteria: "Verify >= 4 skills & complete mentor/interview prep", earned: true },
      ],
    });
  }

  if (pathname.endsWith("/roadmap") || pathname.endsWith("/profile/roadmap")) {
    return jsonResponse({
      daily: [
        { id: "day-1", title: "Verify Kubernetes RBAC lab in sandbox", estimatedMinutes: 35, priority: "HIGH" },
        { id: "day-2", title: "Review IAM least-privilege attack paths", estimatedMinutes: 25, priority: "MEDIUM" },
      ],
      weekly: [
        { id: "week-1", focus: "Close Knowledge Graph unverified claims", deliverable: "Ship reproducible Terraform module + Verify Growth" },
      ],
      monthly: [
        { id: "month-1", theme: "Security Specialty Certification & Architecture Readiness", milestone: "Achieve >= 85% verified match" },
      ],
      basedOnVelocity: { paceStatus: "ACCELERATING", weeklyHoursTarget: 6 },
      recommendations: [
        {
          title: "AWS Certified Security - Specialty",
          provider: "AWS",
          duration: "40 hours",
          url: "https://aws.amazon.com/certification/certified-security-specialty/",
          metadata: { roi: 9, market_demand: 10, salary_impact: "Very High" },
        },
      ],
    });
  }

  // Catch-all safe fallback in Demo Mode
  return jsonResponse({ ok: true, demo: true, path: pathname });
}
