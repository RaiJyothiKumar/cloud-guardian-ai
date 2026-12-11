import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import MainLayout from "../layouts/MainLayout";
import {
  XAxis, YAxis, CartesianGrid,
  Tooltip, ResponsiveContainer, Area, AreaChart,
  RadialBarChart, RadialBar, PieChart, Pie, Cell, BarChart, Bar
} from "recharts";
import {
  Cpu, ServerCrash, AlertTriangle, Shield,
  BrainCircuit, Lightbulb, Activity, ChevronRight, Zap
} from "lucide-react";
import { DashboardSkeleton } from "../components/Skeleton";
import AssetInventoryStrip from "../components/AssetInventoryStrip";
import AdvisorPillarDashboard from "../components/AdvisorPillarDashboard";

// ── Module F.2 Frontend Envelope Extraction & Badge Helper ────
function SourceBadge({ meta }) {
  if (!meta) return null;
  const { verified, source = "AWS_CLOUDWATCH", error, lastFetched } = meta;
  if (!verified) {
    return (
      <span
        className="badge"
        style={{
          background: "rgba(239, 68, 68, 0.18)", color: "#ef4444",
          border: "1px solid rgba(239, 68, 68, 0.35)", fontSize: 10,
          fontWeight: 700, padding: "2px 8px", borderRadius: 12, cursor: "help"
        }}
        title={error || "Unable to fetch live AWS telemetry — unverified"}
      >
        🔴 Failed
      </span>
    );
  }
  const ageMs = lastFetched ? Date.now() - new Date(lastFetched).getTime() : 0;
  const isCached = ageMs > 5 * 60 * 1000;
  return (
    <span
      className="badge"
      style={{
        background: isCached ? "rgba(245, 158, 11, 0.15)" : "rgba(16, 185, 129, 0.15)",
        color: isCached ? "#f59e0b" : "#10b981",
        border: `1px solid ${isCached ? "rgba(245, 158, 11, 0.3)" : "rgba(16, 185, 129, 0.3)"}`,
        fontSize: 10, fontWeight: 700, padding: "2px 8px", borderRadius: 12
      }}
      title={`Source: ${source} | Fetched: ${lastFetched || "Just now"}`}
    >
      {isCached ? `🟡 Cached (${source})` : `🟢 Live (${source})`}
    </span>
  );
}

function extractEnvelope(parsed) {
  if (parsed && typeof parsed === "object" && "value" in parsed && "verified" in parsed) {
    return {
      data: parsed.value || {},
      meta: {
        cpu: { verified: parsed.verified, source: parsed.source || "AWS_CLOUDWATCH", lastFetched: parsed.lastFetched, error: parsed.error },
        status: { verified: parsed.verified, source: parsed.source || "AWS_CLOUDWATCH", lastFetched: parsed.lastFetched, error: parsed.error },
        risk: { verified: parsed.verified, source: parsed.source || "AWS_CLOUDTRAIL", lastFetched: parsed.lastFetched, error: parsed.error },
        score: { verified: parsed.verified, source: parsed.source || "AWS_CONFIG", lastFetched: parsed.lastFetched, error: parsed.error },
        ai: { verified: parsed.verified, source: parsed.source || "AI_PREDICTION_ENGINE", lastFetched: parsed.lastFetched, error: parsed.error },
        advisor: { verified: parsed.verified, source: parsed.source || "CLOUD_ADVISOR", lastFetched: parsed.lastFetched, error: parsed.error },
        riskGauge: { verified: parsed.verified, source: parsed.source || "AWS_CONFIG", lastFetched: parsed.lastFetched, error: parsed.error },
        billing: { verified: parsed.verified, source: parsed.source || "AWS_CE", lastFetched: parsed.lastFetched, error: parsed.error },
        behavioral: { verified: parsed.verified, source: parsed.source || "AI_PREDICTION_ENGINE", lastFetched: parsed.lastFetched, error: parsed.error },
      }
    };
  }
  return {
    data: parsed || {},
    meta: {
      cpu: { verified: true, source: "AWS_CLOUDWATCH", lastFetched: new Date().toISOString(), error: null },
      status: { verified: true, source: "AWS_CLOUDWATCH", lastFetched: new Date().toISOString(), error: null },
      risk: { verified: true, source: "AWS_CLOUDTRAIL", lastFetched: new Date().toISOString(), error: null },
      score: { verified: true, source: "AWS_CONFIG", lastFetched: new Date().toISOString(), error: null },
      ai: { verified: true, source: "AI_PREDICTION_ENGINE", lastFetched: new Date().toISOString(), error: null },
      advisor: { verified: true, source: "CLOUD_ADVISOR", lastFetched: new Date().toISOString(), error: null },
      riskGauge: { verified: true, source: "AWS_CONFIG", lastFetched: new Date().toISOString(), error: null },
      billing: { verified: true, source: "AWS_CE", lastFetched: new Date().toISOString(), error: null },
      behavioral: { verified: true, source: "AI_PREDICTION_ENGINE", lastFetched: new Date().toISOString(), error: null },
    }
  };
}

// ── Custom chart tooltip ──────────────────────────────────────
function ChartTooltip({ active, payload, label }) {
  if (!active || !payload?.length) return null;
  return (
    <div style={{
      background: "var(--surface-2)",
      border: "1px solid var(--border-2)",
      padding: "10px 14px",
      borderRadius: "var(--radius)",
      boxShadow: "var(--shadow)",
      fontSize: 12,
    }}>
      <p style={{ color: "var(--muted)", fontWeight: 600, marginBottom: 4 }}>
        {new Date(label).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit", second: "2-digit" })}
      </p>
      <p style={{ color: "var(--blue-soft)", fontWeight: 700, fontSize: 14 }}>
        {payload[0].value}% CPU
      </p>
    </div>
  );
}

function Dashboard() {
  const navigate = useNavigate();

  const [data, setData] = useState({
    usage: 0, status: "UNKNOWN", risk: "SAFE",
    score: 100, prediction: "Loading…", advisor: "Loading…", threshold: 80,
    hourlyHistogram: null,
  });
  const [envelopeMeta, setEnvelopeMeta] = useState({
    cpu: { verified: true, source: "AWS_CLOUDWATCH", lastFetched: new Date().toISOString(), error: null },
    status: { verified: true, source: "AWS_CLOUDWATCH", lastFetched: new Date().toISOString(), error: null },
    risk: { verified: true, source: "AWS_CLOUDTRAIL", lastFetched: new Date().toISOString(), error: null },
    score: { verified: true, source: "AWS_CONFIG", lastFetched: new Date().toISOString(), error: null },
    ai: { verified: true, source: "AI_PREDICTION_ENGINE", lastFetched: new Date().toISOString(), error: null },
    advisor: { verified: true, source: "CLOUD_ADVISOR", lastFetched: new Date().toISOString(), error: null },
    riskGauge: { verified: true, source: "AWS_CONFIG", lastFetched: new Date().toISOString(), error: null },
    billing: { verified: true, source: "AWS_CE", lastFetched: new Date().toISOString(), error: null },
    behavioral: { verified: true, source: "AI_PREDICTION_ENGINE", lastFetched: new Date().toISOString(), error: null },
  });
  const [billing, setBilling] = useState(null);
  const [summary, setSummary] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError]     = useState(false);

  const loadDashboard = async (showLoader = false) => {
    try {
      if (showLoader) setLoading(true);
      setError(false);

      const token    = localStorage.getItem("token");
      const userData = JSON.parse(localStorage.getItem("cg_user") || "{}");
      if (!token) { setError(true); setLoading(false); return; }

      const headers = { "Content-Type": "application/json", Authorization: `Bearer ${token}` };

      // Parallel fetch: /status + /billing (Rule 3: build live pipeline first)
      const [statusRes, billingRes, summaryRes] = await Promise.all([
        fetch(
          `https://zbh7jvxzl8.execute-api.us-east-1.amazonaws.com/prod/status?email=${userData.email}`,
          { method: "GET", headers }
        ),
        fetch(
          `https://zbh7jvxzl8.execute-api.us-east-1.amazonaws.com/prod/billing?email=${userData.email}`,
          { method: "GET", headers }
        ).catch(() => null),
        fetch(
          `https://zbh7jvxzl8.execute-api.us-east-1.amazonaws.com/prod/dashboard-summary?email=${userData.email}`,
          { method: "GET", headers }
        ).catch(() => null),
      ]);

      if (statusRes.status === 401) { localStorage.clear(); window.location.href = "/"; return; }

      const raw    = await statusRes.json();
      const parsed = typeof raw.body === "string" ? JSON.parse(raw.body) : raw.body || raw;
      const envelope = extractEnvelope(parsed);
      setData(envelope.data);
      setEnvelopeMeta(envelope.meta);

      // Parse billing response (with fallback per Rule 2)
      if (billingRes && billingRes.ok) {
        try {
          const billingRaw = await billingRes.json();
          const billingParsed = typeof billingRaw.body === "string" ? JSON.parse(billingRaw.body) : billingRaw.body || billingRaw;
          setBilling(billingParsed);
        } catch {
          // Billing parse failed — frontend uses fallback
        }
      }

      if (summaryRes && summaryRes.ok) {
        try {
          const summaryRaw = await summaryRes.json();
          const summaryParsed = typeof summaryRaw.body === "string" ? JSON.parse(summaryRaw.body) : summaryRaw.body || summaryRaw;
          setSummary(summaryParsed);
        } catch {
        }
      }
    } catch {
      setError(true);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadDashboard(true);
    const id = setInterval(() => loadDashboard(false), 5000);
    return () => clearInterval(id);
  }, []);

  const isSafe    = data.risk === "SAFE";
  const isRunning = data.status === "RUNNING";

  // ── Loading ────────────────────────────────────────────────
  if (loading) return (
    <MainLayout active="dashboard">
      <DashboardSkeleton />
    </MainLayout>
  );

  // ── Error ──────────────────────────────────────────────────
  if (error) return (
    <MainLayout active="dashboard">
      <div className="page-loader">
        <div className="panel loader-card" style={{ borderColor: "var(--red-border)" }}>
          <AlertTriangle size={36} className="red" style={{ margin: "0 auto 4px" }} />
          <h2 style={{ color: "var(--red-soft)" }}>Dashboard Unavailable</h2>
          <p className="metric-note">Unable to retrieve live metrics. Please check your network connection.</p>
        </div>
      </div>
    </MainLayout>
  );

  return (
    <MainLayout active="dashboard">

      {/* ── Page Header ───────────────────────────── */}
      <header className="page-header">
        <div>
          <p className="eyebrow">AWS EC2 Monitor</p>
          <h1 className="page-title">Dashboard</h1>
          <p className="page-copy">
            Live telemetry, AI risk assessment, and automated infrastructure health for your AWS EC2 fleet.
          </p>
        </div>
        <div className="status-pill">
          <span className="pulse-dot" />
          Guard Active &mdash; Limit {data.threshold}%
        </div>
      </header>

      {/* ── I.3 Tenant-Facing Health Bar ──────────────────────── */}
      {summary && summary.healthBar && (
        <div style={{
          display: 'flex', flexWrap: 'wrap', justifyContent: 'space-between',
          background: 'var(--surface)', padding: '12px 24px', borderRadius: 'var(--radius)',
          border: '1px solid var(--border-2)', marginBottom: '24px', boxShadow: 'var(--shadow)'
        }}>
          <div style={{ display: 'flex', gap: '24px', alignItems: 'center', flexWrap: 'wrap' }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
              <span style={{ fontSize: '14px', fontWeight: 600, color: summary.healthBar.collectorStatus === 'HEALTHY' ? 'var(--green)' : 'var(--red)' }}>
                {summary.healthBar.collectorStatus === 'HEALTHY' ? '🟢' : '🔴'} Collectors: {summary.healthBar.collectorStatus} ({summary.healthBar.collectorsHealthy}/{summary.healthBar.collectorsTotal})
              </span>
            </div>
            <div style={{ width: '1px', height: '16px', background: 'var(--border)' }} />
            <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
              <span style={{ fontSize: '14px', fontWeight: 600, color: summary.healthBar.awsConnected ? 'var(--green)' : 'var(--red)' }}>
                {summary.healthBar.awsConnected ? '🟢 AWS: Connected' : '🔴 AWS: Not Connected — [Connect Now →]'}
              </span>
            </div>
            <div style={{ width: '1px', height: '16px', background: 'var(--border)' }} />
            <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
              <span style={{ fontSize: '14px', fontWeight: 600, color: 'var(--text-2)' }}>
                🔄 Last Sync: {summary.healthBar.lastSyncRelative}
              </span>
            </div>
            <div style={{ width: '1px', height: '16px', background: 'var(--border)' }} />
            <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
              <span style={{ fontSize: '14px', fontWeight: 600, color: 'var(--text-2)' }}>
                📦 Resources: {summary.healthBar.resourcesDiscovered}
              </span>
            </div>
            <div style={{ width: '1px', height: '16px', background: 'var(--border)' }} />
            <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
              <span style={{ fontSize: '14px', fontWeight: 600, color: 'var(--text-2)' }}>
                🤖 AI: {summary.healthBar.aiConfidence}%
              </span>
            </div>
          </div>
        </div>
      )}

      {/* ── Additive Module G.4 & I.4 Asset Inventory Strip ──── */}
      <AssetInventoryStrip />

      {/* ── Metric Cards ──────────────────────────── */}
      <section className="metric-grid">

        <article className="metric-card">
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 8 }}>
            <p className="metric-label" style={{ margin: 0 }}><Cpu size={14} className="blue" /> EC2 CPU Usage</p>
            <SourceBadge meta={envelopeMeta.cpu} />
          </div>
          <h2 className="metric-value blue">{data.usage}%</h2>
          <div className="metric-bar">
            <div className="metric-bar-fill" style={{ width: `${data.usage}%`, background: "var(--blue)" }} />
          </div>
          <p className="metric-note">Live telemetry stream</p>
        </article>

        <article className="metric-card">
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 8 }}>
            <p className="metric-label" style={{ margin: 0 }}>
              <ServerCrash size={14} className={isRunning ? "green" : "red"} /> Instance Status
            </p>
            <SourceBadge meta={envelopeMeta.status} />
          </div>
          <h2 className={`metric-value ${isRunning ? "green" : "red"}`}>{data.status}</h2>
          <div style={{ display: "flex", alignItems: "center", gap: 6, marginTop: 12 }}>
            <span style={{
              width: 7, height: 7, borderRadius: "50%",
              background: isRunning ? "var(--green)" : "var(--red)",
              boxShadow: isRunning ? "0 0 6px var(--green)" : "0 0 6px var(--red)",
              flexShrink: 0,
            }} />
            <span style={{ fontSize: 12, color: "var(--muted)" }}>
              {isRunning ? "Instance healthy" : "Instance stopped"}
            </span>
          </div>
          <p className="metric-note" style={{ marginTop: 8 }}>Real-time health check</p>
        </article>

        <article className="metric-card">
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 8 }}>
            <p className="metric-label" style={{ margin: 0 }}>
              <AlertTriangle size={14} className={isSafe ? "green" : "red"} /> Risk Assessment
            </p>
            <SourceBadge meta={envelopeMeta.risk} />
          </div>
          <h2 className={`metric-value ${isSafe ? "green" : "red"}`}>{data.risk}</h2>
          <div style={{ display: "flex", gap: 4, marginTop: 12 }}>
            {[1, 2, 3].map(step => (
              <div key={step} style={{
                flex: 1, height: 3, borderRadius: 99,
                background: !isSafe ? "var(--red)" : step === 1 ? "var(--green)" : "var(--surface-3)",
              }} />
            ))}
          </div>
          <p className="metric-note" style={{ marginTop: 8 }}>Dynamic threat analysis</p>
        </article>

        <article className="metric-card">
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 8 }}>
            <p className="metric-label" style={{ margin: 0 }}><Shield size={14} className="indigo" /> Security Score</p>
            <SourceBadge meta={envelopeMeta.score} />
          </div>
          <h2 className="metric-value indigo">{data.score}</h2>
          <div className="metric-bar">
            <div className="metric-bar-fill" style={{ width: `${data.score}%`, background: "var(--indigo)" }} />
          </div>
          <p className="metric-note">Overall security posture</p>
        </article>

      </section>

      {/* ── I.1 New Dashboard Cards (Additive) ─────────────── */}
      <section className="metric-grid" style={{ marginTop: 24 }}>
        <article className="metric-card">
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 8 }}>
            <p className="metric-label" style={{ margin: 0 }}><Shield size={14} className="green" /> AWS Account Health</p>
          </div>
          <h2 className="metric-value green">{summary?.healthBar?.aiConfidence || data.score}%</h2>
          <div className="metric-bar">
            <div className="metric-bar-fill" style={{ width: `${summary?.healthBar?.aiConfidence || data.score}%`, background: "var(--green)" }} />
          </div>
          <p className="metric-note">Overall AI-derived health score</p>
        </article>

        <article className="metric-card">
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 8 }}>
            <p className="metric-label" style={{ margin: 0 }}><ServerCrash size={14} className="blue" /> Resources Scanned</p>
          </div>
          <h2 className="metric-value blue">{summary?.healthBar?.resourcesDiscovered || "—"}</h2>
          <div className="metric-bar">
            <div className="metric-bar-fill" style={{ width: `100%`, background: "var(--blue)" }} />
          </div>
          <p className="metric-note">Total AWS assets under management</p>
        </article>

        <article className="metric-card">
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 8 }}>
            <p className="metric-label" style={{ margin: 0 }}><Zap size={14} className="amber" /> Cost Forecast</p>
          </div>
          <h2 className="metric-value amber">${billing?.forecast?.cost || "0.00"}</h2>
          <p className="metric-note" style={{ marginTop: 8 }}>Estimated end-of-month spend</p>
        </article>

        <article className="metric-card">
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 8 }}>
            <p className="metric-label" style={{ margin: 0 }}><Activity size={14} className="indigo" /> Hourly Activity</p>
          </div>
          <h2 className="metric-value indigo">
            {data.workingHourProfile ? `${data.workingHourProfile.peakHours.length} Peak Hrs` : "—"}
          </h2>
          <p className="metric-note" style={{ marginTop: 8 }}>Temporal engine learning profile</p>
        </article>
      </section>

      {/* ── AI Panels ─────────────────────────────── */}
      <section className="panel-grid">

        <article className="panel" style={{ display: "flex", flexDirection: "column" }}>
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 12 }}>
            <h2 className="panel-title" style={{ margin: 0 }}>
              <BrainCircuit size={18} className="blue" /> AI Prediction Engine
            </h2>
            <SourceBadge meta={envelopeMeta.ai} />
          </div>
          <div style={{
            background: "var(--blue-dim)",
            border: "1px solid var(--blue-border)",
            borderRadius: "var(--radius)",
            padding: 20,
            flex: 1,
            display: "flex",
            flexDirection: "column",
            justifyContent: "center",
            gap: 10,
          }}>
            <p style={{ fontWeight: 700, fontSize: 18, color: "var(--indigo-soft)", lineHeight: 1.4 }}>
              {data.prediction}
            </p>
            <div style={{ display: "flex", alignItems: "center", gap: 6, color: "var(--muted)", fontSize: 12 }}>
              <Zap size={13} className="indigo" />
              <span>ML prediction based on historical telemetry</span>
            </div>
          </div>
        </article>

        <article className="panel" style={{ display: "flex", flexDirection: "column" }}>
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 12 }}>
            <h2 className="panel-title" style={{ margin: 0 }}>
              <Lightbulb size={18} className="amber" /> Cloud Advisor
            </h2>
            <SourceBadge meta={envelopeMeta.advisor} />
          </div>
          <div style={{
            background: "var(--amber-dim)",
            border: "1px solid var(--amber-border)",
            borderRadius: "var(--radius)",
            padding: 20,
            flex: 1,
            display: "flex",
            flexDirection: "column",
            justifyContent: "center",
            gap: 10,
          }}>
            <p style={{ fontWeight: 500, fontSize: 14, color: "var(--text)", lineHeight: 1.6, fontStyle: "italic" }}>
              "{data.advisor}"
            </p>
            <div style={{ display: "flex", alignItems: "center", gap: 6, color: "var(--muted)", fontSize: 12 }}>
              <Shield size={13} className="amber" />
              <span>Real-time infrastructure recommendations</span>
            </div>
          </div>
        </article>

      </section>

      {/* ── Module G.5.2 Real-Time 5-Pillar Advisor Dashboard ── */}
      <AdvisorPillarDashboard />

      {/* ── Additional AI Insights & Gauges (Phase 4F) ── */}
      <section className="panel-grid" style={{ marginTop: 24, marginBottom: 24 }}>
        
        {/* Risk Gauge */}
        <article className="panel" style={{ display: "flex", flexDirection: "column", alignItems: "center" }}>
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", width: "100%", marginBottom: 8 }}>
            <h2 className="panel-title" style={{ margin: 0 }}>
              <Activity size={18} className="red" /> Risk Gauge
            </h2>
            <SourceBadge meta={envelopeMeta.riskGauge} />
          </div>
          <div style={{ width: 180, height: 180, marginTop: 10 }}>
            <ResponsiveContainer>
              <RadialBarChart 
                cx="50%" cy="50%" innerRadius="70%" outerRadius="100%" barSize={15} 
                data={[{ name: "Risk", value: data.score, fill: isSafe ? "var(--green)" : "var(--red)" }]}
                startAngle={180} endAngle={0}
              >
                <RadialBar minAngle={15} background clockWise dataKey="value" cornerRadius={10} />
              </RadialBarChart>
            </ResponsiveContainer>
          </div>
          <div style={{ marginTop: -40, textAlign: "center" }}>
            <h2 className="metric-value">{data.score}</h2>
            <p className="metric-note">Overall Risk Score</p>
          </div>
        </article>

        {/* I.2 Free Tier Guardian Card (Full Version) */}
        <article className="panel" style={{ display: "flex", flexDirection: "column", gridColumn: "span 2" }}>
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", width: "100%", marginBottom: 16 }}>
            <h2 className="panel-title" style={{ margin: 0 }}>
              <Zap size={18} className="amber" /> Free Tier Guardian
            </h2>
            <div style={{ display: "flex", alignItems: "center", gap: 12 }}>
              <span style={{ fontSize: 12, fontWeight: 600, color: "var(--text-2)", background: "var(--surface-3)", padding: "4px 10px", borderRadius: 12 }}>
                {new Date(new Date().getFullYear(), new Date().getMonth() + 1, 0).getDate() - new Date().getDate()} Days until reset
              </span>
              <SourceBadge meta={envelopeMeta.billing} />
            </div>
          </div>
          
          <div style={{ display: "flex", flexDirection: "column", gap: 16 }}>
            {billing?.free_tier_services ? (
              billing.free_tier_services.map((svc, i) => {
                const used = Math.min(svc.percentUsed, 100);
                const color = used > 80 ? "var(--red)" : used > 60 ? "var(--amber)" : "var(--green)";
                return (
                  <div key={i} style={{ display: "flex", flexDirection: "column", gap: 6 }}>
                    <div style={{ display: "flex", justifyContent: "space-between", fontSize: 12, fontWeight: 600, color: "var(--text)" }}>
                      <span>{svc.service}</span>
                      <span>{svc.currentUsage} / {svc.limit} {svc.unit} ({svc.percentUsed}%)</span>
                    </div>
                    <div style={{ width: "100%", height: 8, background: "var(--surface-3)", borderRadius: 4, overflow: "hidden" }}>
                      <div style={{ width: `${used}%`, height: "100%", background: color, transition: "width 0.5s ease" }} />
                    </div>
                  </div>
                );
              })
            ) : (
              <p style={{ fontSize: 12, color: "var(--muted)", textAlign: "center" }}>Loading Free Tier data...</p>
            )}
          </div>
        </article>

        {/* Behavioral Pattern — Live from prediction engine hourlyHistogram */}
        <article className="panel" style={{ display: "flex", flexDirection: "column" }}>
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 12 }}>
            <h2 className="panel-title" style={{ margin: 0 }}>
              <BrainCircuit size={18} className="indigo" /> Hourly Activity
            </h2>
            <SourceBadge meta={envelopeMeta.behavioral} />
          </div>
          <div style={{ width: "100%", height: 180, display: "flex", alignItems: "center", justifyContent: "center" }}>
          <ResponsiveContainer minWidth={1}>
              <BarChart data={(() => {
                const histo = data.hourlyHistogram;
                if (histo && typeof histo === "object") {
                  // Live data from behavioral temporal engine
                  return Object.entries(histo)
                    .map(([hour, count]) => ({ hour: String(hour).padStart(2, "0"), count: Number(count) }))
                    .sort((a, b) => a.hour.localeCompare(b.hour));
                }
                // Fallback: show zeroes rather than fake data (Rule 3)
                return Array.from({ length: 24 }, (_, i) => ({
                  hour: String(i).padStart(2, "0"),
                  count: 0,
                }));
              })()} margin={{ top: 10, right: 0, left: -20, bottom: 0 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="var(--border)" vertical={false} />
                <XAxis dataKey="hour" stroke="var(--muted)" fontSize={11} tickLine={false} axisLine={false} />
                <YAxis stroke="var(--muted)" fontSize={11} tickLine={false} axisLine={false} />
                <Bar dataKey="count" fill="var(--indigo)" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
          {!data.hourlyHistogram && (
            <p style={{ fontSize: 10, color: "var(--muted)", textAlign: "center", marginTop: 4, fontStyle: "italic" }}>
              Behavioral data will appear after login activity is recorded
            </p>
          )}
          {data.workingHourProfile && (
            <div style={{ marginTop: 6, textAlign: "center" }}>
              <span style={{ fontSize: 11, fontWeight: 600, color: "var(--text)", background: "var(--surface-3)", padding: "2px 8px", borderRadius: 10 }}>
                ⏰ Peak: UTC {data.workingHourProfile.peakHours?.slice(0, 4).join(", ")}h ({data.workingHourProfile.learnedDays}d Learned)
              </span>
            </div>
          )}
        </article>

      </section>

      {/* ── Telemetry Chart ───────────────────────── */}
      {data.history?.length > 0 && (
        <section className="panel" style={{ marginBottom: 24 }}>
          <h2 className="panel-title">
            <Activity size={18} className="blue" /> CPU Telemetry History
          </h2>
          <div style={{ width: "100%", height: 220, marginTop: 16 }}>
          <ResponsiveContainer minWidth={1}>
              <AreaChart data={data.history} margin={{ left: -20, right: 10, top: 4, bottom: 0 }}>
                <defs>
                  <linearGradient id="areaGrad" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%"  stopColor="var(--blue)" stopOpacity={0.2} />
                    <stop offset="95%" stopColor="var(--blue)" stopOpacity={0}   />
                  </linearGradient>
                </defs>
                <CartesianGrid strokeDasharray="3 3" stroke="var(--border)" opacity={0.4} vertical={false} />
                <XAxis
                  dataKey="time"
                  tickFormatter={t => new Date(t).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" })}
                  stroke="var(--muted)" fontSize={11} tickLine={false} axisLine={false}
                />
                <YAxis
                  stroke="var(--muted)" fontSize={11} tickLine={false} axisLine={false} domain={[0, 100]}
                />
                <Tooltip content={<ChartTooltip />} />
                <Area
                  type="monotone"
                  dataKey="value"
                  stroke="var(--blue)"
                  strokeWidth={2}
                  fill="url(#areaGrad)"
                  dot={false}
                  activeDot={{ r: 5, stroke: "var(--bg)", strokeWidth: 2, fill: "var(--blue)" }}
                />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        </section>
      )}

      {/* ── CTA Banner ────────────────────────────── */}
      <section
        className="panel"
        style={{
          cursor: "pointer",
          border: "1px solid var(--blue-border)",
          background: "linear-gradient(90deg, var(--blue-dim), var(--indigo-dim))",
          display: "flex",
          justifyContent: "space-between",
          alignItems: "center",
          gap: 24,
        }}
        onClick={() => navigate("/audit")}
        role="link"
        tabIndex={0}
        onKeyDown={e => e.key === "Enter" && navigate("/audit")}
      >
        <div style={{ flex: 1 }}>
          <h2 className="panel-title" style={{ color: "var(--blue-soft)", marginBottom: 6 }}>
            <Shield size={18} className="blue" /> Security Engine Active
          </h2>
          <p className="page-copy" style={{ margin: 0, fontSize: 13 }}>
            Audit trails, device trust scores, IAM vulnerability checks, and session monitoring are all running.
            View the full security report.
          </p>
        </div>
        <div style={{
          width: 36, height: 36, borderRadius: "50%",
          background: "var(--surface-2)", border: "1px solid var(--border-2)",
          display: "flex", alignItems: "center", justifyContent: "center", flexShrink: 0,
        }}>
          <ChevronRight size={18} className="blue" />
        </div>
      </section>

    </MainLayout>
  );
}

export default Dashboard;
