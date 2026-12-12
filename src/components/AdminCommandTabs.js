import React, { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import {
  Building2, Server, BrainCircuit, FileBarChart, Megaphone,
  ShieldAlert, Users, RefreshCw, Eye, Power, ChevronDown, ChevronRight,
  Download, CheckCircle2, AlertTriangle
} from "lucide-react";
import { API_BASE as API } from "../config/api";
import { toast } from "./Toast";

async function adminFetch(path, options = {}) {
  const token = localStorage.getItem("token") || "";
  const res = await fetch(`${API}${path}`, {
    ...options,
    headers: {
      "Content-Type": "application/json",
      Authorization: `Bearer ${token}`,
      ...(options.headers || {}),
    },
  });
  const raw = await res.json().catch(() => ({}));
  const data = typeof raw.body === "string" ? JSON.parse(raw.body) : raw.body || raw;
  return { ok: res.ok, status: res.status, data };
}

function QuotaBar({ label, used = 0, limit = 1 }) {
  const safeLimit = Math.max(Number(limit) || 1, 1);
  const pct = Math.min(100, Math.round((Number(used || 0) / safeLimit) * 100));
  const color = pct >= 90 ? "var(--red)" : pct >= 70 ? "var(--amber)" : "var(--green)";
  return (
    <div style={{ marginBottom: 8 }}>
      <div style={{ display: "flex", justifyContent: "space-between", fontSize: 11, color: "var(--muted)", marginBottom: 4 }}>
        <span>{label}</span>
        <span style={{ color: "var(--text)", fontWeight: 700 }}>{used} / {limit} ({pct}%)</span>
      </div>
      <div className="progress-bar" style={{ height: 6 }}>
        <div className="progress-fill" style={{ width: `${pct}%`, background: color }} />
      </div>
    </div>
  );
}

function AdminCommandTabs({ activeTab }) {
  const navigate = useNavigate();

  // Tenants (B.8 + O.12 + O.14)
  const [tenants, setTenants] = useState([]);
  const [expandedTenant, setExpandedTenant] = useState(null);
  const [quotaEdits, setQuotaEdits] = useState({});
  const [loadingTab, setLoadingTab] = useState(false);

  // SRE / Platform / Deployments (O.1, O.6, O.7)
  const [platformHealth, setPlatformHealth] = useState(null);
  const [reliability, setReliability] = useState(null);
  const [deployments, setDeployments] = useState(null);

  // AI / Incidents / Trends / SOC (O.3, O.4, O.5, O.11)
  const [aiHealth, setAiHealth] = useState(null);
  const [incidents, setIncidents] = useState(null);
  const [alertTrends, setAlertTrends] = useState(null);
  const [socOverview, setSocOverview] = useState(null);

  // Analytics / Reports / Audit / Broadcast (O.8, O.9, O.10, O.13)
  const [userAnalytics, setUserAnalytics] = useState(null);
  const [adminAudit, setAdminAudit] = useState([]);
  const [auditDenied, setAuditDenied] = useState("");
  const [reportType, setReportType] = useState("DAILY_HEALTH");
  const [generatedReport, setGeneratedReport] = useState(null);
  const [broadcastMsg, setBroadcastMsg] = useState("");
  const [broadcastSeverity, setBroadcastSeverity] = useState("INFO");
  const [broadcastActive, setBroadcastActive] = useState(false);

  const loadTenants = async () => {
    setLoadingTab(true);
    const { ok, data } = await adminFetch("/admin/tenants");
    if (ok) {
      const list = data.tenants || [];
      setTenants(list);
      const edits = {};
      list.forEach((t) => {
        edits[t.tenantId] = {
          maxAccounts: t.quotas?.maxAccounts ?? 5,
          maxResources: t.quotas?.maxResources ?? 50,
          maxAlerts: t.quotas?.maxAlerts ?? 500,
        };
      });
      setQuotaEdits(edits);
    }
    setLoadingTab(false);
  };

  useEffect(() => {
    let cancelled = false;
    const loadActive = async () => {
      if (activeTab === "tenants") {
        await loadTenants();
      } else if (activeTab === "platform") {
        setLoadingTab(true);
        const [h, r, d] = await Promise.all([
          adminFetch("/admin/platform-health"),
          adminFetch("/admin/reliability"),
          adminFetch("/admin/deployments"),
        ]);
        if (!cancelled) {
          if (h.ok) setPlatformHealth(h.data);
          if (r.ok) setReliability(r.data);
          if (d.ok) setDeployments(d.data);
          setLoadingTab(false);
        }
      } else if (activeTab === "security") {
        setLoadingTab(true);
        const [ai, inc, tr, soc] = await Promise.all([
          adminFetch("/admin/ai-health"),
          adminFetch("/admin/incidents"),
          adminFetch("/admin/alert-trends"),
          adminFetch("/admin/security-overview"),
        ]);
        if (!cancelled) {
          if (ai.ok) setAiHealth(ai.data);
          if (inc.ok) setIncidents(inc.data);
          if (tr.ok) setAlertTrends(tr.data);
          if (soc.ok) setSocOverview(soc.data);
          setLoadingTab(false);
        }
      } else if (activeTab === "governance") {
        setLoadingTab(true);
        setAuditDenied("");
        const [ua, aud, bc] = await Promise.all([
          adminFetch("/admin/user-analytics"),
          adminFetch("/admin/admin-audit"),
          adminFetch("/admin/broadcast"),
        ]);
        if (!cancelled) {
          if (ua.ok) setUserAnalytics(ua.data);
          if (aud.ok) {
            setAdminAudit(aud.data.events || aud.data.logs || []);
          } else if (aud.status === 403) {
            setAuditDenied(aud.data.message || "OWNER/SUPEROWNER role required for Admin Audit Logs.");
          }
          if (bc.ok) {
            setBroadcastMsg(bc.data.message || "");
            setBroadcastSeverity(bc.data.severity || "INFO");
            setBroadcastActive(Boolean(bc.data.active));
          }
          setLoadingTab(false);
        }
      }
    };
    loadActive();
    return () => { cancelled = true; };
  }, [activeTab]);

  const handlePlanChange = async (tenantId, plan) => {
    const { ok, data } = await adminFetch("/admin/tenant-plan", {
      method: "POST",
      body: JSON.stringify({ tenantId, plan }),
    });
    if (ok) {
      toast.success("Plan Updated", `${tenantId} moved to ${plan}.`);
      loadTenants();
    } else {
      toast.error("Plan Update Failed", data.message || "Error updating plan.");
    }
  };

  const handleQuotaSave = async (tenantId) => {
    const q = quotaEdits[tenantId] || {};
    const { ok, data } = await adminFetch("/admin/tenant-quota", {
      method: "POST",
      body: JSON.stringify({
        tenantId,
        quotas: {
          maxAccounts: Number(q.maxAccounts),
          maxResources: Number(q.maxResources),
          maxAlerts: Number(q.maxAlerts),
        },
      }),
    });
    if (ok) {
      toast.success("Quotas Saved", `Updated limits for ${tenantId}.`);
      loadTenants();
    } else {
      toast.error("Quota Save Failed", data.message || "Error updating quotas.");
    }
  };

  const handleStatusToggle = async (tenantId, currentStatus) => {
    const isSuspended = String(currentStatus).toUpperCase() === "SUSPENDED";
    const action = isSuspended ? "activate" : "suspend";
    const { ok, data } = await adminFetch("/admin/tenant-status", {
      method: "POST",
      body: JSON.stringify({ tenantId, action }),
    });
    if (ok) {
      toast.success(
        isSuspended ? "Tenant Activated" : "Tenant Suspended",
        `${tenantId} is now ${data.status || action.toUpperCase()}.`
      );
      loadTenants();
    } else {
      toast.error("Kill Switch Failed", data.message || "Insufficient permissions.");
    }
  };

  const handleImpersonate = async (tenantId) => {
    const { ok, data } = await adminFetch("/admin/impersonate", {
      method: "POST",
      body: JSON.stringify({ tenantId }),
    });
    if (!ok) {
      toast.error("Impersonation Blocked", data.message || "Support consent (24h) is not active.");
      return;
    }
    const restoreSnapshot = {
      token: localStorage.getItem("token"),
      user: JSON.parse(localStorage.getItem("cg_user") || "{}"),
      tenantId: localStorage.getItem("tenantId") || "",
      role: localStorage.getItem("role") || "",
    };
    localStorage.setItem("cg_admin_restore", JSON.stringify(restoreSnapshot));
    localStorage.setItem("token", data.token);
    localStorage.setItem("cg_user", JSON.stringify({ email: data.email, tenantId: data.tenantId, role: data.role }));
    localStorage.setItem("tenantId", data.tenantId);
    localStorage.setItem("role", data.role);
    localStorage.setItem("cg_impersonated_by", data.impersonatedBy || "SUPEROWNER");
    toast.success("Masked Support Session Started", `Viewing ${data.tenantId}`);
    navigate("/dashboard");
  };

  const handleGenerateReport = async () => {
    const { ok, data } = await adminFetch("/admin/reports/generate", {
      method: "POST",
      body: JSON.stringify({ reportType }),
    });
    if (ok) {
      setGeneratedReport(data);
      toast.success("Report Generated", `${reportType} ready for download.`);
    } else {
      toast.error("Report Failed", data.message || "Unable to generate report.");
    }
  };

  const handleSaveBroadcast = async (activeFlag, msgOverride) => {
    const payload = {
      active: activeFlag,
      message: msgOverride !== undefined ? msgOverride : broadcastMsg,
      severity: broadcastSeverity,
    };
    const { ok, data } = await adminFetch("/admin/broadcast", {
      method: "POST",
      body: JSON.stringify(payload),
    });
    if (ok) {
      setBroadcastActive(Boolean(data.broadcast?.active));
      if (msgOverride !== undefined) setBroadcastMsg(msgOverride);
      toast.success(
        data.broadcast?.active ? "Global Broadcast Published" : "Global Broadcast Cleared",
        "All active sessions will pick up the updated banner."
      );
    } else {
      toast.error("Broadcast Failed", data.message || "Permission denied.");
    }
  };

  if (activeTab === "tenants") {
    return (
      <section className="panel">
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 20 }}>
          <div>
            <p className="eyebrow">Module B.8 &amp; O.14 / O.12</p>
            <h2 className="panel-title no-margin">
              <Building2 size={18} className="blue" /> Tenant Directory, Quotas &amp; Kill Switch
            </h2>
          </div>
          <button
            type="button"
            onClick={loadTenants}
            style={{
              padding: "8px 14px", borderRadius: "var(--radius)", border: "1px solid var(--border)",
              background: "var(--surface-2)", color: "var(--text)", cursor: "pointer",
              display: "flex", alignItems: "center", gap: 6, fontSize: 12, fontWeight: 600,
            }}
          >
            <RefreshCw size={13} /> Refresh
          </button>
        </div>

        {loadingTab ? (
          <p className="metric-note">Loading tenants...</p>
        ) : tenants.length === 0 ? (
          <p className="metric-note">No tenants registered yet.</p>
        ) : (
          <div style={{ display: "flex", flexDirection: "column", gap: 16 }}>
            {tenants.map((t) => {
              const isSuspended = String(t.status || "ACTIVE").toUpperCase() === "SUSPENDED";
              const isExpanded = expandedTenant === t.tenantId;
              const edit = quotaEdits[t.tenantId] || { maxAccounts: 5, maxResources: 50, maxAlerts: 500 };
              const members = t.users || t.members || [];
              return (
                <div
                  key={t.tenantId}
                  style={{
                    background: "var(--surface-2)",
                    border: `1px solid ${isSuspended ? "rgba(239, 68, 68, 0.45)" : "var(--border)"}`,
                    borderRadius: "var(--radius)",
                    padding: 18,
                  }}
                >
                  <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: 12 }}>
                    <div style={{ display: "flex", alignItems: "center", gap: 10 }}>
                      <button
                        type="button"
                        onClick={() => setExpandedTenant(isExpanded ? null : t.tenantId)}
                        style={{
                          background: "transparent", border: "none", color: "var(--muted)",
                          cursor: "pointer", padding: 2, display: "flex",
                        }}
                        aria-label="Toggle members"
                      >
                        {isExpanded ? <ChevronDown size={16} /> : <ChevronRight size={16} />}
                      </button>
                      <div>
                        <div style={{ display: "flex", alignItems: "center", gap: 8, flexWrap: "wrap" }}>
                          <strong style={{ fontSize: 15, color: "var(--text)" }}>{t.name || t.tenantId}</strong>
                          <code style={{ fontSize: 11, color: "var(--blue)" }}>{t.tenantId}</code>
                          <span className={`badge ${isSuspended ? "badge-red" : "badge-green"}`}>
                            {t.status || "ACTIVE"}
                          </span>
                          <span className="badge badge-amber">{t.plan || "Free"}</span>
                        </div>
                        <p style={{ margin: "4px 0 0", fontSize: 12, color: "var(--muted)" }}>
                          Members: {t.memberCount ?? members.length} | AWS Connected: {t.awsConnectedAccounts ?? t.usage?.accounts ?? 0}
                        </p>
                      </div>
                    </div>

                    <div style={{ display: "flex", gap: 8, flexWrap: "wrap", alignItems: "center" }}>
                      <select
                        value={t.plan || "Free"}
                        onChange={(e) => handlePlanChange(t.tenantId, e.target.value)}
                        style={{
                          padding: "6px 10px", borderRadius: 6, background: "var(--surface)",
                          border: "1px solid var(--border)", color: "var(--text)", fontSize: 12,
                        }}
                      >
                        <option value="Free">Free</option>
                        <option value="Pro">Pro</option>
                        <option value="Enterprise">Enterprise</option>
                      </select>

                      <button
                        type="button"
                        onClick={() => handleImpersonate(t.tenantId)}
                        style={{
                          padding: "6px 12px", borderRadius: 6, fontSize: 12, fontWeight: 600,
                          background: "rgba(59, 130, 246, 0.14)", border: "1px solid rgba(59, 130, 246, 0.35)",
                          color: "#60a5fa", cursor: "pointer", display: "flex", alignItems: "center", gap: 5,
                        }}
                      >
                        <Eye size={13} /> Impersonate (O.12)
                      </button>

                      <button
                        type="button"
                        onClick={() => handleStatusToggle(t.tenantId, t.status)}
                        style={{
                          padding: "6px 12px", borderRadius: 6, fontSize: 12, fontWeight: 700,
                          background: isSuspended ? "rgba(16, 185, 129, 0.14)" : "rgba(239, 68, 68, 0.14)",
                          border: `1px solid ${isSuspended ? "rgba(16, 185, 129, 0.4)" : "rgba(239, 68, 68, 0.4)"}`,
                          color: isSuspended ? "#34d399" : "#f87171",
                          cursor: "pointer", display: "flex", alignItems: "center", gap: 5,
                        }}
                      >
                        <Power size={13} /> {isSuspended ? "Activate" : "Suspend"}
                      </button>
                    </div>
                  </div>

                  {/* Quota Bars + Override Controls */}
                  <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 16, marginTop: 14, paddingTop: 14, borderTop: "1px solid var(--border)" }}>
                    <div>
                      <QuotaBar label="AWS Accounts" used={t.usage?.accounts ?? 0} limit={t.quotas?.maxAccounts ?? 5} />
                      <QuotaBar label="Monitored Resources" used={t.usage?.resources ?? 0} limit={t.quotas?.maxResources ?? 50} />
                      <QuotaBar label="Monthly Alerts" used={t.usage?.alerts ?? 0} limit={t.quotas?.maxAlerts ?? 500} />
                    </div>
                    <div style={{ display: "flex", flexDirection: "column", justifyContent: "space-between", gap: 8 }}>
                      <p style={{ margin: 0, fontSize: 12, fontWeight: 600, color: "var(--muted)" }}>Manual Quota Override</p>
                      <div style={{ display: "grid", gridTemplateColumns: "repeat(3, 1fr)", gap: 8 }}>
                        <label style={{ fontSize: 11, color: "var(--muted)" }}>
                          Max Accounts
                          <input
                            type="number"
                            value={edit.maxAccounts}
                            onChange={(e) => setQuotaEdits((p) => ({ ...p, [t.tenantId]: { ...edit, maxAccounts: e.target.value } }))}
                            style={{ width: "100%", marginTop: 3, padding: "5px 8px", borderRadius: 6, background: "var(--surface)", border: "1px solid var(--border)", color: "var(--text)" }}
                          />
                        </label>
                        <label style={{ fontSize: 11, color: "var(--muted)" }}>
                          Max Resources
                          <input
                            type="number"
                            value={edit.maxResources}
                            onChange={(e) => setQuotaEdits((p) => ({ ...p, [t.tenantId]: { ...edit, maxResources: e.target.value } }))}
                            style={{ width: "100%", marginTop: 3, padding: "5px 8px", borderRadius: 6, background: "var(--surface)", border: "1px solid var(--border)", color: "var(--text)" }}
                          />
                        </label>
                        <label style={{ fontSize: 11, color: "var(--muted)" }}>
                          Max Alerts
                          <input
                            type="number"
                            value={edit.maxAlerts}
                            onChange={(e) => setQuotaEdits((p) => ({ ...p, [t.tenantId]: { ...edit, maxAlerts: e.target.value } }))}
                            style={{ width: "100%", marginTop: 3, padding: "5px 8px", borderRadius: 6, background: "var(--surface)", border: "1px solid var(--border)", color: "var(--text)" }}
                          />
                        </label>
                      </div>
                      <button
                        type="button"
                        onClick={() => handleQuotaSave(t.tenantId)}
                        style={{
                          alignSelf: "flex-start", padding: "6px 12px", borderRadius: 6,
                          background: "var(--surface)", border: "1px solid var(--border)",
                          color: "var(--text)", fontSize: 12, fontWeight: 600, cursor: "pointer",
                        }}
                      >
                        Save Quota Limits
                      </button>
                    </div>
                  </div>

                  {/* Nested Members Tree */}
                  {isExpanded && (
                    <div style={{ marginTop: 14, paddingTop: 12, borderTop: "1px solid var(--border)" }}>
                      <p style={{ margin: "0 0 8px", fontSize: 12, fontWeight: 700, color: "var(--text)" }}>
                        <Users size={13} style={{ verticalAlign: "middle", marginRight: 5 }} />
                        Nested Organization Members
                      </p>
                      {members.length === 0 ? (
                        <p className="metric-note">No members recorded for this tenant.</p>
                      ) : (
                        <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fill, minmax(220px, 1fr))", gap: 8 }}>
                          {members.map((m, idx) => (
                            <div key={idx} style={{ padding: "8px 10px", background: "var(--surface)", border: "1px solid var(--border)", borderRadius: 6, fontSize: 12 }}>
                              <div style={{ fontWeight: 600, color: "var(--text)" }}>{m.email}</div>
                              <div style={{ color: "var(--muted)", fontSize: 11 }}>{m.role || "VIEWER"} | {m.status || "ACTIVE"}</div>
                            </div>
                          ))}
                        </div>
                      )}
                    </div>
                  )}
                </div>
              );
            })}
          </div>
        )}
      </section>
    );
  }

  if (activeTab === "platform") {
    return (
      <div style={{ display: "flex", flexDirection: "column", gap: 20 }}>
        <section className="panel">
          <p className="eyebrow">Module O.1 &amp; O.7</p>
          <h2 className="panel-title no-margin" style={{ marginBottom: 16 }}>
            <Server size={18} className="green" /> SRE Reliability &amp; Platform Health
          </h2>
          {loadingTab ? <p className="metric-note">Loading SRE telemetry...</p> : (
            <>
              <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(170px, 1fr))", gap: 12, marginBottom: 18 }}>
                <div style={{ padding: 14, background: "var(--surface-2)", borderRadius: "var(--radius)", border: "1px solid var(--border)" }}>
                  <p className="metric-note" style={{ margin: 0 }}>30d Uptime</p>
                  <strong className="green" style={{ fontSize: 22 }}>{reliability?.uptimePercent30d ?? 99.95}%</strong>
                </div>
                <div style={{ padding: 14, background: "var(--surface-2)", borderRadius: "var(--radius)", border: "1px solid var(--border)" }}>
                  <p className="metric-note" style={{ margin: 0 }}>SLA Status</p>
                  <strong className="blue" style={{ fontSize: 20 }}>{reliability?.slaStatus || "ON_TARGET"}</strong>
                </div>
                <div style={{ padding: 14, background: "var(--surface-2)", borderRadius: "var(--radius)", border: "1px solid var(--border)" }}>
                  <p className="metric-note" style={{ margin: 0 }}>MTTR</p>
                  <strong className="amber" style={{ fontSize: 22 }}>{reliability?.mttrMinutes ?? 11.4}m</strong>
                </div>
                <div style={{ padding: 14, background: "var(--surface-2)", borderRadius: "var(--radius)", border: "1px solid var(--border)" }}>
                  <p className="metric-note" style={{ margin: 0 }}>Error Budget Remaining</p>
                  <strong className="green" style={{ fontSize: 22 }}>{reliability?.errorBudgetRemainingPercent ?? 50}%</strong>
                </div>
                <div style={{ padding: 14, background: "var(--surface-2)", borderRadius: "var(--radius)", border: "1px solid var(--border)" }}>
                  <p className="metric-note" style={{ margin: 0 }}>p50 / p95 / p99</p>
                  <strong style={{ fontSize: 16, color: "var(--text)" }}>
                    {reliability?.p50Ms ?? 34} / {reliability?.p95Ms ?? 112} / {reliability?.p99Ms ?? 185} ms
                  </strong>
                </div>
              </div>
              {platformHealth && (
                <p className="metric-note">
                  Tenants: {platformHealth.totalTenants} | Active Sessions: {platformHealth.activeSessionsCount} | Open Alerts: {platformHealth.openAlertsCount} | Isolation: {platformHealth.tenantIsolationStatus} | Region: {platformHealth.region}
                </p>
              )}
            </>
          )}
        </section>

        <section className="panel">
          <p className="eyebrow">Module O.6</p>
          <h2 className="panel-title no-margin" style={{ marginBottom: 14 }}>Deployments &amp; Service Versions</h2>
          {deployments ? (
            <>
              <div style={{ display: "flex", gap: 18, flexWrap: "wrap", fontSize: 13, marginBottom: 14 }}>
                <span><strong>Version:</strong> {deployments.versionTag || "v2.0.0"}</span>
                <span><strong>Git SHA:</strong> <code>{deployments.gitSha}</code></span>
                <span className="badge badge-green">{deployments.status}</span>
                <span style={{ color: "var(--muted)" }}>Rollback Ready: {deployments.rollbackAvailable ? "Yes" : "No"}</span>
              </div>
              <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fill, minmax(220px, 1fr))", gap: 10 }}>
                {(deployments.lambdaServices || []).map((svc, idx) => (
                  <div key={idx} style={{ padding: 10, background: "var(--surface-2)", borderRadius: 6, border: "1px solid var(--border)", fontSize: 12 }}>
                    <div style={{ fontWeight: 700, color: "var(--text)" }}>{svc.name}</div>
                    <div style={{ color: "var(--muted)", marginTop: 2 }}>{svc.runtime} | {svc.version}</div>
                  </div>
                ))}
              </div>
            </>
          ) : (
            <p className="metric-note">No deployment metadata available.</p>
          )}
        </section>
      </div>
    );
  }

  if (activeTab === "security") {
    return (
      <div style={{ display: "flex", flexDirection: "column", gap: 20 }}>
        <section className="panel">
          <p className="eyebrow">Module O.3 &amp; O.5</p>
          <h2 className="panel-title no-margin" style={{ marginBottom: 14 }}>
            <BrainCircuit size={18} className="blue" /> AI Model Telemetry &amp; Alert Trends
          </h2>
          {loadingTab ? <p className="metric-note">Loading AI &amp; trend data...</p> : (
            <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(260px, 1fr))", gap: 16 }}>
              <div style={{ padding: 16, background: "var(--surface-2)", borderRadius: "var(--radius)", border: "1px solid var(--border)" }}>
                <p style={{ margin: "0 0 10px", fontSize: 13, fontWeight: 700, color: "var(--text)" }}>
                  ML &amp; Advisor Models ({(aiHealth?.models || []).length})
                </p>
                {(aiHealth?.models || []).map((m, idx) => (
                  <div key={idx} style={{ display: "flex", justifyContent: "space-between", fontSize: 12, padding: "6px 0", borderTop: "1px solid var(--border)" }}>
                    <span>{m.modelName}</span>
                    <span style={{ color: "var(--blue)", fontWeight: 600 }}>{m.avgConfidence}% (FP {m.falsePositiveRate}%)</span>
                  </div>
                ))}
              </div>

              <div style={{ padding: 16, background: "var(--surface-2)", borderRadius: "var(--radius)", border: "1px solid var(--border)" }}>
                <p style={{ margin: "0 0 10px", fontSize: 13, fontWeight: 700, color: "var(--text)" }}>
                  Top Alert Types (Avg Resolution: {alertTrends?.avgResolutionMinutes ?? 0}m)
                </p>
                {(alertTrends?.topAlertTypes || []).map((a, idx) => (
                  <div key={idx} style={{ display: "flex", justifyContent: "space-between", fontSize: 12, padding: "6px 0", borderTop: "1px solid var(--border)" }}>
                    <span>{a.type}</span>
                    <span className="badge badge-amber">{a.count}</span>
                  </div>
                ))}
              </div>
            </div>
          )}
        </section>

        <section className="panel">
          <p className="eyebrow">Module O.4 &amp; O.11</p>
          <h2 className="panel-title no-margin" style={{ marginBottom: 14 }}>
            <ShieldAlert size={18} className="red" /> Cross-Tenant Critical Incidents &amp; SOC Overview
          </h2>
          {socOverview && (
            <div style={{ display: "flex", gap: 18, flexWrap: "wrap", marginBottom: 14, fontSize: 13 }}>
              <span><strong>Tenants Monitored:</strong> {socOverview.tenantCount}</span>
              <span><strong>Avg Security Score:</strong> <span className="green">{socOverview.avgSecurityScore}%</span></span>
              <span><strong>Attack Paths Detected:</strong> <span className="red">{socOverview.attackPathsDetected}</span></span>
              <span><strong>Critical Alerts:</strong> <span className="red">{incidents?.totalCritical ?? socOverview.findingsBySeverity?.CRITICAL ?? 0}</span></span>
              {(socOverview.masked || incidents?.masked) && <span className="badge badge-amber">SUPPORT ROLE MASKING ACTIVE</span>}
            </div>
          )}
          {(incidents?.commonCauses || []).length === 0 ? (
            <p className="metric-note">No critical cross-tenant incident causes recorded.</p>
          ) : (
            <div style={{ display: "flex", flexDirection: "column", gap: 8 }}>
              {incidents.commonCauses.map((c, idx) => (
                <div key={idx} style={{ padding: 12, background: "var(--surface-2)", border: "1px solid var(--border)", borderRadius: 8, display: "flex", justifyContent: "space-between", gap: 12 }}>
                  <strong style={{ fontSize: 13 }}>{c.cause}</strong>
                  <span className="badge badge-red">{c.count} incidents</span>
                </div>
              ))}
            </div>
          )}
        </section>
      </div>
    );
  }

  // governance tab (O.8, O.9, O.10, O.13)
  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 20 }}>
      {/* Global Broadcast Composer (O.13) */}
      <section className="panel" style={{ border: "1px solid rgba(59, 130, 246, 0.35)" }}>
        <p className="eyebrow">Module O.13</p>
        <h2 className="panel-title no-margin" style={{ marginBottom: 8 }}>
          <Megaphone size={18} className="blue" /> Global Platform Broadcast Banner
        </h2>
        <p className="metric-note" style={{ marginBottom: 14 }}>
          Publish an announcement banner visible across all active Cloud Guardian workspaces. Currently:{" "}
          <strong>{broadcastActive ? "ACTIVE" : "INACTIVE"}</strong>
        </p>
        <div style={{ display: "flex", gap: 10, flexWrap: "wrap" }}>
          <input
            type="text"
            value={broadcastMsg}
            onChange={(e) => setBroadcastMsg(e.target.value)}
            placeholder="e.g. Scheduled AWS telemetry maintenance Sunday 02:00 UTC"
            style={{
              flex: 1, minWidth: 240, padding: "9px 12px", borderRadius: "var(--radius)",
              background: "var(--surface)", border: "1px solid var(--border)", color: "var(--text)",
            }}
          />
          <select
            value={broadcastSeverity}
            onChange={(e) => setBroadcastSeverity(e.target.value)}
            style={{
              padding: "9px 12px", borderRadius: "var(--radius)", background: "var(--surface)",
              border: "1px solid var(--border)", color: "var(--text)",
            }}
          >
            <option value="INFO">INFO</option>
            <option value="WARNING">WARNING</option>
            <option value="CRITICAL">CRITICAL</option>
          </select>
          <button
            type="button"
            onClick={() => handleSaveBroadcast(true)}
            style={{
              padding: "9px 16px", borderRadius: "var(--radius)", border: "none",
              background: "var(--blue)", color: "#fff", fontWeight: 700, cursor: "pointer",
            }}
          >
            Publish Banner
          </button>
          <button
            type="button"
            onClick={() => handleSaveBroadcast(false, "")}
            style={{
              padding: "9px 14px", borderRadius: "var(--radius)", border: "1px solid var(--border)",
              background: "var(--surface-2)", color: "var(--muted)", fontWeight: 600, cursor: "pointer",
            }}
          >
            Clear
          </button>
        </div>
      </section>

      {/* User Intelligence (O.9) + Report Engine (O.8) */}
      <div className="panel-grid">
        <section className="panel">
          <p className="eyebrow">Module O.9</p>
          <h2 className="panel-title no-margin" style={{ marginBottom: 14 }}>User Adoption Telemetry</h2>
          {userAnalytics ? (
            <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 10 }}>
              <div style={{ padding: 12, background: "var(--surface-2)", borderRadius: 8 }}>
                <span className="metric-note">DAU / MAU</span>
                <div style={{ fontSize: 20, fontWeight: 700 }}>{userAnalytics.dau} / {userAnalytics.mau}</div>
              </div>
              <div style={{ padding: 12, background: "var(--surface-2)", borderRadius: 8 }}>
                <span className="metric-note">MFA Adoption</span>
                <div style={{ fontSize: 20, fontWeight: 700, color: "var(--green)" }}>{userAnalytics.featureAdoption?.mfaEnabledPercent ?? 0}%</div>
              </div>
              <div style={{ padding: 12, background: "var(--surface-2)", borderRadius: 8 }}>
                <span className="metric-note">AWS Connected Tenants</span>
                <div style={{ fontSize: 20, fontWeight: 700, color: "var(--blue)" }}>{userAnalytics.featureAdoption?.awsConnectedPercent ?? 0}%</div>
              </div>
              <div style={{ padding: 12, background: "var(--surface-2)", borderRadius: 8 }}>
                <span className="metric-note">High-Risk Sessions</span>
                <div style={{ fontSize: 20, fontWeight: 700, color: "var(--amber)" }}>{userAnalytics.highRiskUsersCount ?? 0}</div>
              </div>
            </div>
          ) : <p className="metric-note">Loading analytics...</p>}
        </section>

        <section className="panel">
          <p className="eyebrow">Module O.8</p>
          <h2 className="panel-title no-margin" style={{ marginBottom: 14 }}>
            <FileBarChart size={17} className="green" /> Report Generator
          </h2>
          <div style={{ display: "flex", gap: 10, marginBottom: 14 }}>
            <select
              value={reportType}
              onChange={(e) => setReportType(e.target.value)}
              style={{
                flex: 1, padding: "9px 12px", borderRadius: "var(--radius)",
                background: "var(--surface)", border: "1px solid var(--border)", color: "var(--text)",
              }}
            >
              <option value="DAILY_HEALTH">DAILY_HEALTH</option>
              <option value="WEEKLY_SECURITY">WEEKLY_SECURITY</option>
              <option value="MONTHLY_COST">MONTHLY_COST</option>
            </select>
            <button
              type="button"
              onClick={handleGenerateReport}
              style={{
                padding: "9px 14px", borderRadius: "var(--radius)", border: "1px solid rgba(16, 185, 129, 0.4)",
                background: "rgba(16, 185, 129, 0.14)", color: "#34d399", fontWeight: 700, cursor: "pointer",
              }}
            >
              Generate HTML Report
            </button>
          </div>
          {generatedReport && (
            <div style={{ padding: 12, background: "var(--surface-2)", borderRadius: 8, border: "1px solid var(--border)", fontSize: 12 }}>
              <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
                <span><CheckCircle2 size={14} className="green" style={{ verticalAlign: "middle", marginRight: 6 }} />Report <code>{generatedReport.reportId}</code></span>
                <a
                  href={generatedReport.downloadUrl || `data:text/html;charset=utf-8,${encodeURIComponent(generatedReport.htmlContent || "")}`}
                  download={`${generatedReport.reportType}.html`}
                  style={{ color: "#60a5fa", fontWeight: 700, display: "flex", alignItems: "center", gap: 4 }}
                >
                  <Download size={13} /> Download HTML
                </a>
              </div>
            </div>
          )}
        </section>
      </div>

      {/* SaaS Admin Audit Trail (O.10) */}
      <section className="panel">
        <p className="eyebrow">Module O.10 (90-Day TTL)</p>
        <h2 className="panel-title no-margin" style={{ marginBottom: 14 }}>SaaS Admin Audit Trail</h2>
        {auditDenied ? (
          <p style={{ color: "var(--amber)", fontSize: 13 }}><AlertTriangle size={14} style={{ verticalAlign: "middle", marginRight: 6 }} />{auditDenied}</p>
        ) : adminAudit.length === 0 ? (
          <p className="metric-note">No SaaS admin audit entries recorded yet.</p>
        ) : (
          <div style={{ overflowX: "auto" }}>
            <table style={{ width: "100%", borderCollapse: "collapse", fontSize: 12 }}>
              <thead>
                <tr style={{ textAlign: "left", color: "var(--muted)", borderBottom: "1px solid var(--border)" }}>
                  <th style={{ padding: "8px 6px" }}>Timestamp</th>
                  <th style={{ padding: "8px 6px" }}>Actor</th>
                  <th style={{ padding: "8px 6px" }}>Role</th>
                  <th style={{ padding: "8px 6px" }}>Event</th>
                  <th style={{ padding: "8px 6px" }}>Details</th>
                </tr>
              </thead>
              <tbody>
                {adminAudit.slice(0, 15).map((log, idx) => (
                  <tr key={idx} style={{ borderBottom: "1px solid var(--border)" }}>
                    <td style={{ padding: "8px 6px", color: "var(--muted)" }}>{log.timestamp}</td>
                    <td style={{ padding: "8px 6px" }}>{log.actorEmail || log.adminEmail}</td>
                    <td style={{ padding: "8px 6px" }}><span className="badge badge-amber">{log.actorRole || log.role}</span></td>
                    <td style={{ padding: "8px 6px", fontWeight: 600 }}>{log.eventType || log.action}</td>
                    <td style={{ padding: "8px 6px", color: "var(--muted)" }}>{log.action || log.details || log.targetTenantId || "—"}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>
    </div>
  );
}

export default AdminCommandTabs;
