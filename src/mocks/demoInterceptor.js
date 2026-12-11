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
    requestId: "REQ-401",
    action: "AUTO_STOP_PRODUCTION_EC2",
    status: "PENDING",
    requestedBy: "secops-engineer@cloudguardian.ai",
    requestedByRole: "ENGINEER",
    createdAt: hoursAgoIso(2),
    actionPayload: { instanceId: "i-0c9e8d7a6b5f4e3d2", region: "us-east-1", reason: "Sustained CPU anomaly > 94%" },
    approvals: []
  },
  {
    requestId: "REQ-398",
    action: "ROTATE_KMS_KEY_POLICY",
    status: "EXECUTED",
    requestedBy: "admin@cloudguardian.ai",
    requestedByRole: "ADMIN",
    createdAt: hoursAgoIso(36),
    actionPayload: { keyAlias: "alias/cloudguardian-data-key", enforceExternalId: true },
    approvals: [{ approvedBy: DEMO_USER_EMAIL }]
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
  if (pathname.endsWith("/audit")) {
    const events = [
      { eventId: "evt-101", timestamp: hoursAgoIso(1), eventType: "AWS_CONNECTION_VERIFIED", user: DEMO_USER_EMAIL, resourceType: "IAM_ROLE", resourceId: DEFAULT_ACCOUNT_ID, sourceIP: "198.51.100.42", result: "SUCCESS" },
      { eventId: "evt-102", timestamp: hoursAgoIso(3), eventType: "SECURITY_POSTURE_SCAN", user: "system-scheduler", resourceType: "EC2_FLEET", resourceId: "us-east-1", sourceIP: "10.0.12.4", result: "SUCCESS" },
      { eventId: "evt-103", timestamp: hoursAgoIso(6), eventType: "UNAUTHORIZED_SSH_ATTEMPT", user: "external-actor", resourceType: "SECURITY_GROUP", resourceId: "sg-0a41f92c88b1e2", sourceIP: "185.220.101.4", result: "FAILURE" },
      { eventId: "evt-104", timestamp: hoursAgoIso(48), eventType: "POLICY_ROLLBACK_CHECKPOINT", user: DEMO_USER_EMAIL, resourceType: "GOVERNANCE", resourceId: "ec2-policy", sourceIP: "198.51.100.42", result: "SUCCESS" }
    ];
    if (searchParams.get("export") === "true") {
      const fmt = searchParams.get("format") || "csv";
      if (fmt === "json") {
        return new Response(JSON.stringify(events, null, 2), { status: 200, headers: { "Content-Type": "application/json" } });
      }
      const csv = ["timestamp,eventType,resourceId,sourceIP,result", ...events.map((e) => `${e.timestamp},${e.eventType},${e.resourceId},${e.sourceIP},${e.result}`)].join("\n");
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
    demoApprovals = demoApprovals.map((a) =>
      a.requestId === reqId
        ? { ...a, status: action === "approve" ? "EXECUTED" : "REJECTED", approvals: [{ approvedBy: DEMO_USER_EMAIL }] }
        : a
    );
    return jsonResponse({ message: `Approval ${action}d.` });
  }
  if (pathname.endsWith("/approvals")) {
    return jsonResponse(demoApprovals);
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
  if (pathname.endsWith("/stop") || pathname.endsWith("/emergency/action") || pathname.endsWith("/transfer-ownership")) {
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
    return jsonResponse({
      history: [
        { timestampService: `${hoursAgoIso(24)}#ec2`, timestamp: hoursAgoIso(24), changedBy: DEMO_USER_EMAIL, reason: "Adjusted idle CPU threshold to 5%" }
      ]
    });
  }
  if (pathname.endsWith("/governance/rollback")) {
    return jsonResponse({ message: "Governance policy rolled back." });
  }
  if (pathname.endsWith("/governance")) {
    if (method === "GET") return jsonResponse({ policies: demoGovernancePolicies });
    if (method === "POST") {
      const idx = demoGovernancePolicies.findIndex((p) => p.service === body.service);
      if (idx >= 0) demoGovernancePolicies[idx] = { ...demoGovernancePolicies[idx], ...body };
      else demoGovernancePolicies.push(body);
      return jsonResponse({ message: "Governance policy saved." });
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

  // ── Admin ──────────────────────────────────────────────────
  if (pathname.endsWith("/admin")) {
    return jsonResponse({
      total_users: 14,
      total_alerts: demoAlerts.length,
      high_risk_alerts: demoAlerts.filter((a) => a.level === "HIGH").length,
      recent_alerts: demoAlerts
    });
  }

  // ── Skills / Career / Roadmap (Profile page) ──────────────
  if (pathname.endsWith("/skills")) {
    return jsonResponse({
      maturity: "Architect",
      achievements: ["Zero-Trust Enforcer", "Cost Optimizer", "Multi-Tenant Guard"],
      skills: [
        { skill: "IAM Security", score: 92 },
        { skill: "CloudWatch Ops", score: 88 },
        { skill: "Cost Governance", score: 85 },
        { skill: "Incident Response", score: 90 },
        { skill: "Terraform IaC", score: 82 }
      ]
    });
  }
  if (pathname.endsWith("/career")) {
    return jsonResponse({
      career_paths: [
        { title: "Cloud Security Architect", match: 93, readiness: "High", salary_range: "$165k – $210k" },
        { title: "Principal DevSecOps Engineer", match: 88, readiness: "High", salary_range: "$155k – $195k" }
      ]
    });
  }
  if (pathname.endsWith("/roadmap")) {
    return jsonResponse({
      recommendations: [
        {
          title: "AWS Certified Security - Specialty",
          provider: "AWS Training",
          duration: "24 hours",
          url: "https://aws.amazon.com/certification/certified-security-specialty/",
          metadata: { roi: 9.5, market_demand: 9.8, salary_impact: "+18%" }
        }
      ]
    });
  }

  // Catch-all safe fallback in Demo Mode
  return jsonResponse({ ok: true, demo: true, path: pathname });
}
