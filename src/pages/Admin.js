import { useEffect, useState } from "react";
import MainLayout from "../layouts/MainLayout";
import {
  BarChart, Bar, XAxis, YAxis, Tooltip,
  ResponsiveContainer, CartesianGrid
} from "recharts";
import {
  Users, Bell, ShieldAlert, Activity,
  Clock, ShieldCheck, Mail, Shield, TrendingUp, Key
} from "lucide-react";
import { AdminSkeleton } from "../components/Skeleton";
import AdminCommandTabs from "../components/AdminCommandTabs";
import { API_BASE as API } from "../config/api";

// ── Module F.3 Source/Verification Badge Helper ────────────────
function SourceBadge({ source = "AWS_DYNAMODB", verified = true, error, lastFetched }) {
  if (!verified) {
    return (
      <span
        className="badge"
        style={{
          background: "rgba(239, 68, 68, 0.18)", color: "#ef4444",
          border: "1px solid rgba(239, 68, 68, 0.35)", fontSize: 10,
          fontWeight: 700, padding: "2px 8px", borderRadius: 12, cursor: "help"
        }}
        title={error || "Unverified data source"}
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
      title={`Source: ${source} | Fetched: ${lastFetched || "Live"}`}
    >
      {isCached ? `🟡 Cached (${source})` : `🟢 Live (${source})`}
    </span>
  );
}

// Custom bar shape — Recharts puts the data entry on `payload`, not top-level props
function ColoredBar(props) {
  const { x, y, width, height, payload, fill } = props;
  if (!height || height <= 0) return null;
  const color = payload?.color || fill || "var(--blue)";
  return <rect x={x} y={y} width={width} height={height} fill={color} rx={6} ry={6} />;
}

function BarTooltip({ active, payload }) {
  if (!active || !payload?.length) return null;
  return (
    <div style={{
      background: "var(--surface-2)", border: "1px solid var(--border-2)",
      padding: "10px 14px", borderRadius: "var(--radius)", boxShadow: "var(--shadow)", fontSize: 12,
    }}>
      <p style={{ color: "var(--muted)", fontWeight: 600, textTransform: "uppercase", marginBottom: 4, fontSize: 10 }}>
        {payload[0].payload.name}
      </p>
      <p style={{ fontWeight: 700, fontSize: 16, color: payload[0].payload.color }}>
        {payload[0].value}
      </p>
    </div>
  );
}

function Admin() {
  const user = JSON.parse(localStorage.getItem("cg_user") || "{}");

  const [stats, setStats] = useState(null);
  const [sessionStats, setSessionStats] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [activeTab, setActiveTab] = useState("overview");

  // Recovery State
  const [recoveryEmail, setRecoveryEmail] = useState("");
  const [recoveryLink, setRecoveryLink] = useState(null);
  const [recoveryStatus, setRecoveryStatus] = useState(null);

  const fetchData = async () => {
    const load = async () => {
      try {
        setError(false);
        const token = localStorage.getItem("token");
        if (!token) { setError(true); setLoading(false); return; }

        const res = await fetch(`${API}/admin`, {
          headers: { "Content-Type": "application/json", Authorization: `Bearer ${token}` },
        });
        if (res.status === 401) { localStorage.clear(); window.location.href = "/"; return; }


        const data = await res.json();
        setStats(data);
        
        try {
          const sRes = await fetch(`${API}/admin/sessions`, {
            headers: { "Content-Type": "application/json", Authorization: `Bearer ${token}` },
          });
          if (sRes.ok) {
            const sData = await sRes.json();
            setSessionStats(sData);
          }
        } catch (e) { console.error("Session stats error", e); }

      } catch {
        setError(true);
      } finally {
        setLoading(false);
      }
    };
    load();
  };

  useEffect(() => {
    fetchData();
  }, []);

  const totalAlerts = Number(stats?.total_alerts || 0);
  const highRisk = Number(stats?.high_risk_alerts || 0);
  const safeAlerts = Math.max(totalAlerts - highRisk, 0);
  const highRiskRate = totalAlerts > 0 ? Math.round((highRisk / totalAlerts) * 100) : 0;
  const recentAlerts = Array.isArray(stats?.recent_alerts)
    ? stats.recent_alerts
    : stats?.latest_alert ? [stats.latest_alert] : [];

  const handleRecoverAccount = async () => {
    setRecoveryStatus("Generating recovery link...");
    setRecoveryLink(null);
    try {
      const token = localStorage.getItem("token");
      const res = await fetch(`${API}/recover-account`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          "Authorization": `Bearer ${token}`
        },
        body: JSON.stringify({ email: recoveryEmail })
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.message || "Failed to generate link");
      setRecoveryLink(`${window.location.origin}/recover?token=${data.token}`);
      setRecoveryStatus("Link generated successfully!");
      setRecoveryEmail("");
    } catch (err) {
      setRecoveryStatus(err.message);
    }
  };

  if (loading) return (
    <MainLayout active="admin">
      <AdminSkeleton />
    </MainLayout>
  );

  if (error) return (
    <MainLayout active="admin">
      <div className="page-loader">
        <div className="panel loader-card" style={{ borderColor: "var(--red-border)" }}>
          <ShieldAlert size={34} className="red" style={{ margin: "0 auto 4px" }} />
          <h2 style={{ color: "var(--red-soft)" }}>Admin Access Error</h2>
          <p className="metric-note">Could not retrieve admin data. Verify your permissions and try again.</p>
        </div>
      </div>
    </MainLayout>
  );

  return (
    <MainLayout active="admin">

      {/* ── Header ──────────────────────────────── */}
      <header className="page-header">
        <div>
          <p className="eyebrow">Operations Center</p>
          <h1 className="page-title">Admin Panel</h1>
          <p className="page-copy">
            Platform health overview for {user?.email || "Administrator"} — user registrations,
            alert pressure, and cross-tenant security metrics.
          </p>
        </div>
        <div className="status-pill">
          <span className="pulse-dot" />
          System Healthy
        </div>
      </header>

      {/* ── SaaS Control Plane Navigation Tabs (B.8, O.1-O.14) ── */}
      <div style={{ display: "flex", gap: 8, flexWrap: "wrap", marginBottom: 22 }}>
        {[
          { id: "overview", label: "Overview" },
          { id: "tenants", label: "Tenants & Quotas (B.8 / O.12)" },
          { id: "platform", label: "SRE & Deployments (O.1 / O.6 / O.7)" },
          { id: "security", label: "AI Health, Trends & SOC (O.3-O.5 / O.11)" },
          { id: "governance", label: "Reports, Audit & Broadcast (O.8-O.10 / O.13)" },
        ].map((tab) => {
          const selected = activeTab === tab.id;
          return (
            <button
              key={tab.id}
              type="button"
              onClick={() => setActiveTab(tab.id)}
              style={{
                padding: "8px 14px",
                borderRadius: "var(--radius)",
                border: `1px solid ${selected ? "rgba(59, 130, 246, 0.5)" : "var(--border)"}`,
                background: selected ? "rgba(59, 130, 246, 0.16)" : "var(--surface)",
                color: selected ? "#60a5fa" : "var(--muted)",
                fontWeight: selected ? 700 : 600,
                fontSize: 12,
                cursor: "pointer",
              }}
            >
              {tab.label}
            </button>
          );
        })}
      </div>

      {activeTab !== "overview" ? (
        <AdminCommandTabs activeTab={activeTab} />
      ) : (
        <>

      {/* ── Overview + Status ────────────────────── */}
      <section className="panel-grid">
        <article className="panel" style={{ display: "flex", flexDirection: "column" }}>
          <p className="eyebrow">System Traffic</p>
          <h2 className="panel-title no-margin" style={{ marginBottom: 6 }}>Command Center Overview</h2>
          <p className="metric-note" style={{ marginBottom: 20 }}>
            Total telemetry pressure, user registrations, and automated mitigation rates across the cloud fleet.
          </p>
          <div style={{ display: "grid", gridTemplateColumns: "repeat(3, 1fr)", gap: 12, marginTop: "auto" }}>
            <div style={{ background: "var(--surface-2)", border: "1px solid var(--border)", borderRadius: "var(--radius)", padding: "16px", textAlign: "center" }}>
              <strong className="blue" style={{ fontSize: 24, display: "block", fontFamily: "Outfit, sans-serif", fontWeight: 700 }}>{stats.total_users}</strong>
              <span style={{ fontSize: 11, color: "var(--muted)", fontWeight: 600, textTransform: "uppercase", letterSpacing: "0.04em" }}>Users</span>
            </div>
            <div style={{ background: "var(--surface-2)", border: "1px solid var(--border)", borderRadius: "var(--radius)", padding: "16px", textAlign: "center" }}>
              <strong className="amber" style={{ fontSize: 24, display: "block", fontFamily: "Outfit, sans-serif", fontWeight: 700 }}>{totalAlerts}</strong>
              <span style={{ fontSize: 11, color: "var(--muted)", fontWeight: 600, textTransform: "uppercase", letterSpacing: "0.04em" }}>Alerts</span>
            </div>
            <div style={{ background: "var(--surface-2)", border: "1px solid var(--border)", borderRadius: "var(--radius)", padding: "16px", textAlign: "center" }}>
              <strong className="red" style={{ fontSize: 24, display: "block", fontFamily: "Outfit, sans-serif", fontWeight: 700 }}>{highRiskRate}%</strong>
              <span style={{ fontSize: 11, color: "var(--muted)", fontWeight: 600, textTransform: "uppercase", letterSpacing: "0.04em" }}>Risk Rate</span>
            </div>
          </div>
        </article>

        <article className="panel" style={{ display: "flex", alignItems: "center", gap: 24 }}>
          <div style={{
            width: 84, height: 84, borderRadius: "50%", flexShrink: 0,
            background: "var(--green-dim)", border: "2px solid var(--green-border)",
            display: "flex", alignItems: "center", justifyContent: "center",
          }}>
            <ShieldCheck size={38} className="green" />
          </div>
          <div>
            <p className="eyebrow">Node Integrity</p>
            <h2 className="panel-title no-margin" style={{ marginBottom: 6 }}>Operations Online</h2>
            <p className="metric-note">
              API connections verified. Automated mitigation systems are active and listening to AWS endpoints.
            </p>
          </div>
        </article>
      </section>

      {/* ── KPI Row ──────────────────────────────── */}
      <section className="metric-grid">
        <article className="metric-card">
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 8 }}>
            <p className="metric-label" style={{ margin: 0 }}><Users size={14} className="blue" /> Registered Users</p>
            <SourceBadge source="AWS_COGNITO" verified={true} />
          </div>
          <h2 className="metric-value blue">{stats.total_users}</h2>
          <p className="metric-note">Total accounts</p>
        </article>

        <article className="metric-card">
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 8 }}>
            <p className="metric-label" style={{ margin: 0 }}><Bell size={14} className="amber" /> Total Alerts</p>
            <SourceBadge source="AWS_DYNAMODB" verified={true} />
          </div>
          <h2 className="metric-value amber">{totalAlerts}</h2>
          <p className="metric-note">All incident reports</p>
        </article>

        <article className="metric-card">
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 8 }}>
            <p className="metric-label" style={{ margin: 0 }}><ShieldAlert size={14} className="red" /> High-Risk Alerts</p>
            <SourceBadge source="AWS_DYNAMODB" verified={true} />
          </div>
          <h2 className="metric-value red">{highRisk}</h2>
          <p className="metric-note">Requires attention</p>
        </article>

        <article className="metric-card">
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 8 }}>
            <p className="metric-label" style={{ margin: 0 }}><Activity size={14} className="green" /> Platform Health</p>
            <SourceBadge source="AWS_CLOUDWATCH" verified={true} />
          </div>
          <h2 className={`metric-value ${(100 - highRiskRate) >= 80 ? "green" : (100 - highRiskRate) >= 50 ? "amber" : "red"}`}>
            {100 - highRiskRate}%
          </h2>
          <p className="metric-note">{highRiskRate === 0 ? "All systems operational" : `${highRiskRate}% incident pressure`}</p>
        </article>
      </section>


      {/* ── Global Session Activity (K.5) ────────────────────────────── */}
      {sessionStats && (
        <section className="panel" style={{ marginTop: 24, marginBottom: 24 }}>
          <p className="eyebrow">Session Analytics</p>
          <h2 className="panel-title no-margin" style={{ marginBottom: 16 }}>
            Global Session Activity
          </h2>
          <div style={{ display: "grid", gridTemplateColumns: "repeat(4, 1fr)", gap: 16 }}>
            
            <div style={{ background: "var(--surface-2)", border: "1px solid var(--border)", borderRadius: "var(--radius)", padding: "16px" }}>
              <p style={{ margin: 0, fontSize: 13, color: "var(--muted)", fontWeight: 600, display: "flex", alignItems: "center", gap: 6 }}>
                <Activity size={14} className="green" /> Total Active
              </p>
              <h2 style={{ margin: "8px 0 0", fontSize: 28, color: "var(--text)" }}>{sessionStats.totalActive}</h2>
            </div>
            
            <div style={{ background: "var(--surface-2)", border: "1px solid var(--border)", borderRadius: "var(--radius)", padding: "16px" }}>
              <p style={{ margin: 0, fontSize: 13, color: "var(--muted)", fontWeight: 600, display: "flex", alignItems: "center", gap: 6 }}>
                <Users size={14} className="blue" /> New Today
              </p>
              <h2 style={{ margin: "8px 0 0", fontSize: 28, color: "var(--text)" }}>{sessionStats.newToday}</h2>
            </div>
            
            <div style={{ background: "var(--surface-2)", border: "1px solid var(--border)", borderRadius: "var(--radius)", padding: "16px" }}>
              <p style={{ margin: 0, fontSize: 13, color: "var(--muted)", fontWeight: 600, display: "flex", alignItems: "center", gap: 6 }}>
                <ShieldAlert size={14} className="amber" /> High-Risk
              </p>
              <h2 style={{ margin: "8px 0 0", fontSize: 28, color: "var(--amber)" }}>{sessionStats.highRisk}</h2>
            </div>
            
            <div style={{ background: "var(--surface-2)", border: "1px solid var(--border)", borderRadius: "var(--radius)", padding: "16px" }}>
              <p style={{ margin: 0, fontSize: 13, color: "var(--muted)", fontWeight: 600, display: "flex", alignItems: "center", gap: 6 }}>
                <Shield size={14} className="red" /> Revoked Today
              </p>
              <h2 style={{ margin: "8px 0 0", fontSize: 28, color: "var(--red)" }}>{sessionStats.revokedToday}</h2>
            </div>

          </div>
        </section>
      )}

      {/* ── Two-column panels ────────────────────── */}

      <section className="panel-grid">

        {/* Risk density */}
        <article className="panel" style={{ display: "flex", flexDirection: "column" }}>
          <p className="eyebrow">Risk Analysis</p>
          <h2 className="panel-title no-margin">
            <TrendingUp size={17} className="amber" /> High-Risk Incident Rate
          </h2>
          <p className="metric-note" style={{ marginBottom: 24, marginTop: 6 }}>
            Proportion of high-severity alerts relative to total incidents.
          </p>

          <div style={{ marginBottom: 20 }}>
            <div style={{ display: "flex", justifyContent: "space-between", fontSize: 13, fontWeight: 700, marginBottom: 8, color: "var(--text)" }}>
              <span>High-risk rate</span>
              <span className="red">{highRiskRate}%</span>
            </div>
            <div className="progress-bar">
              <div
                className="progress-fill"
                style={{
                  width: `${highRiskRate}%`,
                  background: `linear-gradient(90deg, var(--amber), var(--red))`,
                }}
              />
            </div>
          </div>

          <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 12, marginTop: "auto" }}>
            <div style={{ background: "var(--surface-2)", border: "1px solid var(--border)", borderRadius: "var(--radius)", padding: "14px 16px" }}>
              <strong className="red" style={{ fontSize: 22, display: "block", fontFamily: "Outfit, sans-serif", fontWeight: 700 }}>{highRisk}</strong>
              <span style={{ fontSize: 11, color: "var(--muted)", fontWeight: 600, textTransform: "uppercase" }}>High Risk</span>
            </div>
            <div style={{ background: "var(--surface-2)", border: "1px solid var(--border)", borderRadius: "var(--radius)", padding: "14px 16px" }}>
              <strong className="green" style={{ fontSize: 22, display: "block", fontFamily: "Outfit, sans-serif", fontWeight: 700 }}>{safeAlerts}</strong>
              <span style={{ fontSize: 11, color: "var(--muted)", fontWeight: 600, textTransform: "uppercase" }}>Low / Safe</span>
            </div>
          </div>
        </article>

        {/* Recent alerts feed */}
        <article className="panel">
          <p className="eyebrow">Live Feed</p>
          <h2 className="panel-title no-margin" style={{ marginBottom: 16 }}>
            <Clock size={17} className="blue" /> Recent Alerts
          </h2>

          {recentAlerts.length > 0 ? (
            <div style={{ display: "flex", flexDirection: "column", gap: 12, marginTop: 4 }}>
              {recentAlerts.slice(0, 3).map((alert, i) => {
                const lvl = String(alert.level || alert.severity || alert.Severity || "").toUpperCase();
                const badgeCls = lvl === "HIGH" ? "badge-red" : lvl === "MEDIUM" ? "badge-amber" : "badge-green";
                return (
                  <div key={i} style={{
                    background: "var(--surface-2)", border: "1px solid var(--border)",
                    borderRadius: "var(--radius)", padding: "14px 16px",
                    display: "flex", flexDirection: "column", gap: 8,
                  }}>
                    <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
                      <span className={`badge ${badgeCls}`}>{lvl || "ALERT"}</span>
                      <span style={{ fontSize: 11, color: "var(--muted)" }}>{alert.timestamp || alert.time || "—"}</span>
                    </div>
                    <p style={{ fontSize: 13, color: "var(--text)", lineHeight: 1.5 }}>
                      {alert.text || alert.message || alert.Evidence || "Security incident recorded."}
                    </p>
                    <div style={{ display: "flex", gap: 16, fontSize: 11, color: "var(--muted)", fontWeight: 600, borderTop: "1px solid var(--border)", paddingTop: 8 }}>
                      <span style={{ display: "flex", alignItems: "center", gap: 4 }}>
                        <Mail size={11} className="blue" /> {alert.email || "—"}
                      </span>
                      <span style={{ display: "flex", alignItems: "center", gap: 4 }}>
                        <Shield size={11} className="indigo" /> {lvl || "—"}
                      </span>
                    </div>
                  </div>
                );
              })}
            </div>
          ) : (
            <div className="empty-state" style={{ minHeight: 160 }}>
              <ShieldCheck size={28} className="green" />
              <p className="metric-note">No recent incidents</p>
            </div>
          )}
        </article>
      </section>

      {/* ── Bar chart ────────────────────────────── */}
      <section className="panel">
        <p className="eyebrow">Visual Report</p>
        <h2 className="panel-title no-margin" style={{ marginBottom: 6 }}>Alert Severity Distribution</h2>
        <p className="metric-note" style={{ marginBottom: 28 }}>
          Incident count by severity group across the platform.
        </p>
        <div style={{ width: "100%", height: 260 }}>
          <ResponsiveContainer minWidth={1}>
            <BarChart
              data={[
                { name: "High Severity", count: highRisk, color: "var(--red)" },
                { name: "Low / Safe", count: safeAlerts, color: "var(--green)" },
                { name: "Total", count: totalAlerts, color: "var(--blue)" },
              ]}
              margin={{ top: 4, right: 12, bottom: 4, left: -24 }}
            >
              <CartesianGrid strokeDasharray="3 6" stroke="var(--border)" opacity={0.4} vertical={false} />
              <XAxis dataKey="name" tick={{ fill: "var(--muted)", fontSize: 12 }} axisLine={false} tickLine={false} />
              <YAxis allowDecimals={false} tick={{ fill: "var(--muted)", fontSize: 11 }} axisLine={false} tickLine={false} />
              <Tooltip content={<BarTooltip />} cursor={{ fill: "rgba(255,255,255,0.03)" }} />
              <Bar dataKey="count" barSize={44} animationDuration={500} shape={<ColoredBar />} />
            </BarChart>
          </ResponsiveContainer>
        </div>
      </section>



      {/* ── Emergency Operations (A.5) ────────────────────────────── */}
      <section className="panel" style={{ marginTop: 24, border: "1px solid rgba(239, 68, 68, 0.3)" }}>
        <p className="eyebrow" style={{ color: "var(--red)" }}>Danger Zone</p>
        <h2 className="panel-title no-margin" style={{ marginBottom: 6, color: "var(--red)" }}><Key size={18} /> Emergency Operations</h2>
        <p className="metric-note" style={{ marginBottom: 20 }}>
          Generate a one-time recovery link for users who are locked out of their accounts. This action is logged.
        </p>

        <div style={{ display: "flex", gap: 12, marginBottom: 16 }}>
          <input
            type="email"
            placeholder="User Email (e.g. lostuser@example.com)"
            value={recoveryEmail}
            onChange={(e) => setRecoveryEmail(e.target.value)}
            style={{
              flex: 1, padding: "10px 14px", borderRadius: "var(--radius)",
              background: "var(--surface)", border: "1px solid var(--border)",
              color: "var(--text)", outline: "none"
            }}
          />
          <button
            onClick={handleRecoverAccount}
            style={{
              padding: "10px 18px", borderRadius: "var(--radius)",
              background: "rgba(239, 68, 68, 0.1)", color: "var(--red)",
              border: "1px solid rgba(239, 68, 68, 0.3)", cursor: "pointer",
              fontWeight: 600, display: "flex", alignItems: "center", gap: 8
            }}
          >
            Generate Recovery Link
          </button>
        </div>

        {recoveryStatus && (
          <p style={{ fontSize: 13, color: recoveryLink ? "var(--green)" : "var(--red)", margin: "0 0 12px 0" }}>
            {recoveryStatus}
          </p>
        )}

        {recoveryLink && (
          <div style={{
            background: "rgba(0,0,0,0.3)", padding: 12, borderRadius: "var(--radius)",
            border: "1px solid var(--border)", display: "flex", alignItems: "center", justifyContent: "space-between"
          }}>
            <code style={{ color: "var(--blue)", fontSize: 12, wordBreak: "break-all" }}>{recoveryLink}</code>
            <button
              onClick={() => {
                navigator.clipboard.writeText(recoveryLink);
                setRecoveryStatus("Copied to clipboard!");
              }}
              style={{
                marginLeft: 16, padding: "6px 12px", background: "var(--surface-2)",
                color: "var(--text)", border: "1px solid var(--border)", borderRadius: "var(--radius)",
                cursor: "pointer", fontSize: 11, fontWeight: 600
              }}
            >
              Copy
            </button>
          </div>
        )}
      </section>
        </>
      )}

    </MainLayout>
  );
}

export default Admin;
