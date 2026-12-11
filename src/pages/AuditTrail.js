import { useEffect, useState } from "react";
import MainLayout from "../layouts/MainLayout";
import {
  ShieldCheck, ShieldAlert, MonitorSmartphone,
  ScrollText, AlertCircle, Search, Download, Terminal, Loader2,
  Activity, Archive, Calendar, Filter
} from "lucide-react";
import { AuditSkeleton } from "../components/Skeleton";
import { toast } from "../components/Toast";
import { motion, AnimatePresence } from "framer-motion";

const API = "https://zbh7jvxzl8.execute-api.us-east-1.amazonaws.com/prod";

function AuditTrail() {
  const [securityData, setSecurityData] = useState(null);
  const [deviceData,   setDeviceData]   = useState(null);
  const [auditLogs,    setAuditLogs]    = useState([]);
  const [loading,      setLoading]      = useState(true);
  const [error,        setError]        = useState(false);
  const [query,        setQuery]        = useState("");
  const [scope,        setScope]        = useState("active");
  const [dateFilter,   setDateFilter]   = useState("");
  const [statusFilter, setStatusFilter] = useState("ALL");
  const [archivedEventIds, setArchivedEventIds] = useState(() => JSON.parse(localStorage.getItem("cg_archived_logs") || "[]"));

  const [showExportModal, setShowExportModal] = useState(false);
  const [exportFormat, setExportFormat] = useState("csv");
  const [exportFrom, setExportFrom] = useState("");
  const [exportTo, setExportTo] = useState("");
  const [isExporting, setIsExporting] = useState(false);

  useEffect(() => { loadData(); }, []);

  const loadData = async () => {
    try {
      setLoading(true);
      setError(false);

      const user  = JSON.parse(localStorage.getItem("cg_user") || "{}");
      const token = localStorage.getItem("token");
      const email = user.email;

      if (!email || !token) { setError(true); setLoading(false); return; }

      const headers = { "Content-Type": "application/json", Authorization: `Bearer ${token}` };

      const [resSec, resDev, resAud] = await Promise.all([
        fetch(`${API}/security?email=${email}`,     { headers }).then(r => r.json()),
        fetch(`${API}/device-trust?email=${email}`, { headers }).then(r => r.json()),
        fetch(`${API}/audit?email=${email}`,        { headers }).then(r => r.json()),
      ]);

      setSecurityData(resSec);
      setDeviceData(resDev);
      setAuditLogs(resAud.events || []);
    } catch {
      setError(true);
    } finally {
      setLoading(false);
    }
  };

  const getScoreColor = (score) => {
    if (score >= 80) return "var(--green)";
    if (score >= 50) return "var(--amber)";
    return "var(--red)";
  };

  const handleExport = async () => {
    setIsExporting(true);
    try {
      const token = localStorage.getItem("token");
      const email = JSON.parse(localStorage.getItem("cg_user") || "{}").email;
      
      let url = `${API}/audit?email=${email}&export=true&format=${exportFormat}`;
      if (exportFrom) url += `&from=${exportFrom}`;
      if (exportTo) url += `&to=${exportTo}`;
      
      const res = await fetch(url, {
        headers: { Authorization: `Bearer ${token}` }
      });
      
      if (!res.ok) throw new Error("Export failed");
      
      const blob = await res.blob();
      const downloadUrl = URL.createObjectURL(blob);
      const link = document.createElement("a");
      link.href = downloadUrl;
      link.download = `audit_export_${Date.now()}.${exportFormat}`;
      document.body.appendChild(link);
      link.click();
      link.remove();
      URL.revokeObjectURL(downloadUrl);
      
      toast.success("Export Complete", `Your audit log has been exported as ${exportFormat.toUpperCase()}.`);
      setShowExportModal(false);
    } catch (e) {
      toast.error("Export Failed", "There was an error exporting your audit logs.");
    } finally {
      setIsExporting(false);
    }
  };

  const handleArchiveLog = (eventId) => {
    if (!eventId) return;
    const newArchived = [...archivedEventIds, eventId];
    setArchivedEventIds(newArchived);
    localStorage.setItem("cg_archived_logs", JSON.stringify(newArchived));
    toast.success("Log Archived", "The log entry has been moved to the archive.");
  };

  const now = Date.now();
  const ONE_DAY = 24 * 60 * 60 * 1000;
  
  const processedLogs = auditLogs.filter(log => {
    const isRecent = (now - new Date(log.timestamp).getTime()) < (24 * 60 * 60 * 1000);
    const isManuallyArchived = archivedEventIds.includes(log.eventId);
    
    if (scope === "active") {
       return isRecent && !isManuallyArchived;
    }
    return !isRecent || isManuallyArchived;
  });

  const filteredLogs = processedLogs.filter(log => {
    const t = query.toLowerCase();
    const textMatch = (
      (log.eventType || log.event || "").toLowerCase().includes(t) ||
      (log.resourceId || log.resource || "").toLowerCase().includes(t) ||
      (log.sourceIP || log.ip || "").toLowerCase().includes(t) ||
      (log.result || log.status || "").toLowerCase().includes(t)
    );
    
    if (scope === "archive") {
       if (statusFilter !== "ALL" && (log.result || log.status) !== statusFilter) return false;
       if (dateFilter) {
          const logDate = new Date(log.timestamp).toISOString().split('T')[0];
          if (logDate !== dateFilter) return false;
       }
    }
    
    return textMatch;
  });
  
  const recentFailures = auditLogs.filter(log => (log.result || log.status) !== "SUCCESS" && (now - new Date(log.timestamp).getTime()) < (7 * ONE_DAY)).length;
  const recentActions = auditLogs.filter(log => (now - new Date(log.timestamp).getTime()) < (1 * ONE_DAY)).length;

  // ── Loading ────────────────────────────────────────────────
  if (loading) return (
    <MainLayout active="audit">
      <AuditSkeleton />
    </MainLayout>
  );

  if (error || !securityData) return (
    <MainLayout active="audit">
      <div className="page-loader">
        <div className="panel loader-card" style={{ borderColor: "var(--red-border)" }}>
          <ShieldAlert size={34} className="red" style={{ margin: "0 auto 4px" }} />
          <h2 style={{ color: "var(--red-soft)" }}>Audit Data Unavailable</h2>
          <p className="metric-note">Unable to load security data. Please re-authenticate and retry.</p>
        </div>
      </div>
    </MainLayout>
  );

  // Gauge math
  const radius        = 40;
  const circumference = 2 * Math.PI * radius;
  const score         = securityData.score || 0;
  const strokeOffset  = circumference - (score / 100) * circumference;
  const scoreColor    = getScoreColor(score);

  return (
    <MainLayout active="audit">

      {/* ── Header ──────────────────────────────── */}
      <header className="page-header">
        <div>
          <p className="eyebrow">Compliance Engine</p>
          <h1 className="page-title">Security & Audit</h1>
          <p className="page-copy">
            IAM security posture, device trust fingerprints, and an immutable cryptographic audit trail of all platform operations.
          </p>
        </div>

        <div className="scope-toggle" style={{ display: "flex", gap: 10, background: "var(--surface)", padding: 6, borderRadius: 8, border: "1px solid var(--border)" }}>
          <button 
            className={`icon-btn ${scope === "active" ? "active" : ""}`}
            style={scope === "active" ? { background: "var(--blue-soft)", color: "var(--blue)" } : {}}
            onClick={() => setScope("active")}
          >
            <Activity size={16} style={{ marginRight: 6 }} /> Active
          </button>
          <button 
            className={`icon-btn ${scope === "archive" ? "active" : ""}`}
            style={scope === "archive" ? { background: "var(--surface-hover)", color: "var(--text)" } : {}}
            onClick={() => setScope("archive")}
          >
            <Archive size={16} style={{ marginRight: 6 }} /> Archive
          </button>
        </div>
      </header>

      {/* ── Security + Device panels ─────────────── */}
      {scope === "active" && (
      <section className="panel-grid" style={{ marginBottom: 24 }}>

        {/* Security Posture */}
        <div className="panel" style={{ display: "flex", flexDirection: "column" }}>
          <h2 className="panel-title">
            <ShieldCheck size={18} className="blue" /> AWS Security Posture
          </h2>

          <div style={{ display: "flex", alignItems: "center", gap: 24, marginBottom: 20 }}>
            <div className="svg-gauge-wrapper">
              <svg width="110" height="110" viewBox="0 0 110 110" style={{ transform: "rotate(-90deg)" }}>
                <circle cx="55" cy="55" r={radius} stroke="var(--surface-3)" strokeWidth="8" fill="transparent" />
                <circle
                  cx="55" cy="55" r={radius}
                  stroke={scoreColor} strokeWidth="8" fill="transparent"
                  strokeDasharray={circumference}
                  strokeDashoffset={strokeOffset}
                  strokeLinecap="round"
                  style={{ transition: "stroke-dashoffset 0.8s ease" }}
                />
              </svg>
              <div className="gauge-score">{score}</div>
            </div>
            <div>
              <p style={{ color: scoreColor, fontWeight: 700, fontSize: 16, display: "flex", alignItems: "center", gap: 8, marginBottom: 4 }}>
                <span className="pulse-dot" style={{ background: scoreColor, animation: "none" }} />
                {securityData.status}
              </p>
              <p className="metric-note">Security integrity check complete</p>
            </div>
          </div>

          <div style={{
            background: "var(--red-dim)", border: "1px solid var(--red-border)",
            borderRadius: "var(--radius)", padding: "16px 18px", marginTop: "auto",
          }}>
            <h4 style={{ color: "var(--text)", fontSize: 12, fontWeight: 700, marginBottom: 10, display: "flex", alignItems: "center", gap: 6, textTransform: "uppercase", letterSpacing: "0.06em" }}>
              <AlertCircle size={14} className="red" /> Detected Vulnerabilities
            </h4>
            {securityData.vulnerabilities?.length > 0 ? (
              <ul style={{ paddingLeft: 16, color: "var(--red-soft)", fontSize: 13, display: "flex", flexDirection: "column", gap: 5 }}>
                {securityData.vulnerabilities.map((v, i) => (
                  <li key={i} style={{ lineHeight: 1.5 }}>
                    {typeof v === 'object' ? (v.title || v.message || v.findingId || JSON.stringify(v)) : v}
                  </li>
                ))}
              </ul>
            ) : (
              <p style={{ color: "var(--green-soft)", fontSize: 13, fontWeight: 500 }}>
                No critical IAM or security group vulnerabilities detected.
              </p>
            )}
          </div>
        </div>

        {/* Device Trust */}
        <div className="panel" style={{ display: "flex", flexDirection: "column" }}>
          <h2 className="panel-title">
            <MonitorSmartphone size={18} className="indigo" /> Device Trust
          </h2>
          <div style={{ display: "flex", alignItems: "center", gap: 8, marginBottom: 16 }}>
            <span style={{ fontSize: 13, color: "var(--text-2)" }}>Overall Trust Score:</span>
            <span style={{ fontFamily: "Outfit, sans-serif", fontSize: 18, fontWeight: 700, color: "var(--blue-soft)" }}>
              {deviceData?.overall_trust_score ?? "—"}/100
            </span>
          </div>

          <div style={{ display: "flex", flexDirection: "column", gap: 10 }}>
            {deviceData?.active_sessions?.map((session, i) => {
              const trustColor = session.trust_score >= 80
                ? "var(--green-soft)" : session.trust_score >= 50
                  ? "var(--amber-soft)" : "var(--red-soft)";
              const trustBadge = session.trust_score >= 80
                ? "badge-green" : session.trust_score >= 50
                  ? "badge-amber" : "badge-red";
              return (
                <div key={i} style={{
                  background: "var(--surface-2)", border: "1px solid var(--border)",
                  borderRadius: "var(--radius)", padding: "14px 16px",
                  display: "flex", justifyContent: "space-between", alignItems: "center",
                }}>
                  <div>
                    <p style={{ fontWeight: 600, fontSize: 14, color: "var(--text)", marginBottom: 3 }}>
                      {session.device} — {session.browser}
                    </p>
                    <p style={{ fontSize: 12, color: "var(--muted)" }}>
                      {session.ip} &middot; {session.location}
                    </p>
                  </div>
                  <span className={`badge ${trustBadge}`} style={{ color: trustColor, flexShrink: 0 }}>
                    {session.trust_score}% Trust
                  </span>
                </div>
              );
            })}
          </div>
        </div>
      </section>
      )}

      {/* ── Audit Log Table ──────────────────────── */}
      <section className="panel">
        
        {scope === "active" && (
          <div style={{ display: "flex", gap: 16, marginBottom: 24 }}>
            <div style={{ flex: 1, background: "var(--surface-2)", border: "1px solid var(--border)", borderRadius: "var(--radius)", padding: "16px" }}>
              <p style={{ margin: 0, fontSize: 13, color: "var(--text-2)", fontWeight: 500 }}>Recent Actions (24h)</p>
              <h3 style={{ margin: "8px 0 0", fontSize: 24, fontWeight: 700, color: "var(--blue-soft)" }}>{recentActions}</h3>
            </div>
            <div style={{ flex: 1, background: "var(--red-dim)", border: "1px solid var(--red-border)", borderRadius: "var(--radius)", padding: "16px" }}>
              <p style={{ margin: 0, fontSize: 13, color: "var(--red-soft)", fontWeight: 500 }}>Recent Failures (7d)</p>
              <h3 style={{ margin: "8px 0 0", fontSize: 24, fontWeight: 700, color: "var(--red)" }}>{recentFailures}</h3>
            </div>
          </div>
        )}

        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: 16, marginBottom: 20 }}>
          <div>
            <h2 className="panel-title no-margin">
              <ScrollText size={18} className="blue" /> Immutable Audit Trail
            </h2>
            <p className="metric-note" style={{ marginTop: 4 }}>
              Cryptographically signed ledger of all security operations.
            </p>
          </div>

          <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
            <div className="search-input-wrapper">
              <Search size={13} className="search-icon-inside" />
              <input
                type="text"
                placeholder="Search logs…"
                value={query}
                onChange={e => setQuery(e.target.value)}
                aria-label="Search audit logs"
              />
            </div>
            
            {scope === "archive" && (
              <>
                <div className="search-input-wrapper" style={{ minWidth: 120 }}>
                  <Calendar size={13} className="search-icon-inside" />
                  <input
                    type="date"
                    value={dateFilter}
                    onChange={e => setDateFilter(e.target.value)}
                    style={{ paddingLeft: 30 }}
                  />
                </div>
                <div className="search-input-wrapper" style={{ minWidth: 120 }}>
                  <Filter size={13} className="search-icon-inside" />
                  <select
                    value={statusFilter}
                    onChange={e => setStatusFilter(e.target.value)}
                    style={{ paddingLeft: 30, border: "none", background: "transparent", outline: "none", fontSize: 13, width: "100%", color: "var(--text)" }}
                  >
                    <option value="ALL">All Status</option>
                    <option value="SUCCESS">Success</option>
                    <option value="FAILURE">Failure</option>
                  </select>
                </div>
              </>
            )}

            {scope === "archive" && (
            <button
              className="secondary-btn"
              style={{ padding: "8px 14px", fontSize: 13 }}
              onClick={() => setShowExportModal(true)}
              title="Export logs"
            >
              <Download size={13} /> Export
            </button>
            )}
          </div>
        </div>

        {filteredLogs.length === 0 ? (
          <div className="empty-state" style={{ minHeight: 160 }}>
            <Terminal size={28} className="muted" />
            <h2>No Records Found</h2>
            <p className="metric-note">
              {query ? "No log entries match your search." : "No audit log entries available."}
            </p>
          </div>
        ) : (
          <div className="custom-table-container">
            <table className="custom-table">
              <thead>
                <tr>
                  <th style={{ width: "20%" }}>Timestamp</th>
                  <th style={{ width: "28%" }}>Event</th>
                  <th style={{ width: "24%" }}>Resource</th>
                  <th style={{ width: "14%" }}>Source IP</th>
                  <th style={{ width: "14%" }}>Status</th>
                </tr>
              </thead>
              <tbody>
                {filteredLogs.map((log, i) => (
                  <tr key={i}>
                    <td style={{ color: "var(--muted)", fontSize: 12 }}>
                      {new Date(log.timestamp).toLocaleString()}
                    </td>
                    <td style={{ fontWeight: 600, fontSize: 13 }}>{log.eventType || log.event}</td>
                    <td style={{ color: "var(--blue-soft)", fontSize: 12, fontFamily: "monospace" }}>{log.resourceId || log.resource}</td>
                    <td style={{ color: "var(--muted)", fontSize: 12, fontFamily: "monospace" }}>{log.sourceIP || log.ip}</td>
                    <td>
                      <div style={{ display: "flex", alignItems: "center", gap: 12 }}>
                        <span className={`badge ${(log.result || log.status) === "SUCCESS" ? "badge-green" : "badge-red"}`}>
                          {log.result || log.status}
                        </span>
                        {scope === "active" && log.eventId && (
                          <button 
                            className="icon-btn" 
                            style={{ padding: 4 }} 
                            title="Archive log" 
                            onClick={() => handleArchiveLog(log.eventId)}
                          >
                            <Archive size={14} className="muted" />
                          </button>
                        )}
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>

      <AnimatePresence>
        {showExportModal && (
          <div className="confirm-modal-overlay">
            <motion.div
              className="confirm-modal-card"
              style={{ maxWidth: 450, width: "100%" }}
              initial={{ opacity: 0, y: 10, scale: 0.98 }}
              animate={{ opacity: 1, y: 0, scale: 1 }}
              exit={{ opacity: 0, y: 10, scale: 0.98 }}
              transition={{ duration: 0.2 }}
            >
              <div className="modal-header">
                <div style={{ display: "flex", gap: 12, alignItems: "center" }}>
                  <div style={{ width: 40, height: 40, borderRadius: "50%", background: "var(--blue-soft)", display: "flex", alignItems: "center", justifyContent: "center" }}>
                    <Download size={20} className="blue" />
                  </div>
                  <div>
                    <h3 className="modal-title" style={{ margin: 0, fontSize: 16 }}>Export Audit Trail</h3>
                    <p style={{ margin: "4px 0 0", fontSize: 13, color: "var(--muted)" }}>Download your security logs for external analysis.</p>
                  </div>
                </div>
              </div>
              <div className="modal-body" style={{ padding: "20px 24px" }}>
                <div className="form-group" style={{ marginBottom: 20 }}>
                  <label style={{ display: "block", marginBottom: 8, fontSize: 13, fontWeight: 500, color: "var(--text-2)" }}>Format</label>
                  <div style={{ display: "flex", gap: 16 }}>
                    <label style={{ display: "flex", alignItems: "center", gap: 8, cursor: "pointer", fontSize: 14 }}>
                      <input type="radio" name="format" value="csv" checked={exportFormat === "csv"} onChange={e => setExportFormat(e.target.value)} />
                      CSV
                    </label>
                    <label style={{ display: "flex", alignItems: "center", gap: 8, cursor: "pointer", fontSize: 14 }}>
                      <input type="radio" name="format" value="json" checked={exportFormat === "json"} onChange={e => setExportFormat(e.target.value)} />
                      JSON
                    </label>
                  </div>
                </div>

                <div style={{ display: "flex", gap: 16 }}>
                  <div className="form-group" style={{ flex: 1 }}>
                    <label style={{ display: "block", marginBottom: 8, fontSize: 13, fontWeight: 500, color: "var(--text-2)" }}>From Date (Optional)</label>
                    <input type="date" className="input-field" value={exportFrom} onChange={e => setExportFrom(e.target.value)} style={{ width: "100%", boxSizing: "border-box" }} />
                  </div>
                  <div className="form-group" style={{ flex: 1 }}>
                    <label style={{ display: "block", marginBottom: 8, fontSize: 13, fontWeight: 500, color: "var(--text-2)" }}>To Date (Optional)</label>
                    <input type="date" className="input-field" value={exportTo} onChange={e => setExportTo(e.target.value)} style={{ width: "100%", boxSizing: "border-box" }} />
                  </div>
                </div>
              </div>
              <div className="modal-footer" style={{ padding: "16px 24px", display: "flex", justifyContent: "flex-end", gap: 12, borderTop: "1px solid var(--border)", background: "var(--surface-1)" }}>
                <button className="secondary-btn" onClick={() => setShowExportModal(false)} disabled={isExporting}>
                  Cancel
                </button>
                <button className="primary-btn" onClick={handleExport} disabled={isExporting}>
                  {isExporting ? <><Loader2 size={14} className="spin" /> Exporting...</> : <><Download size={14} /> Export</>}
                </button>
              </div>
            </motion.div>
          </div>
        )}
      </AnimatePresence>

    </MainLayout>
  );
}

export default AuditTrail;
