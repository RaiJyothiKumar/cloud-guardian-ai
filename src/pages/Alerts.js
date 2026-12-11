import { useEffect, useState } from "react";
import MainLayout from "../layouts/MainLayout";
import { Search, AlertCircle, AlertTriangle, ShieldCheck, RefreshCw, Archive, Activity, Clock, FileText } from "lucide-react";
import { AlertsGridSkeleton } from "../components/Skeleton";

const API = "https://zbh7jvxzl8.execute-api.us-east-1.amazonaws.com/prod";

function getSeverity(level) {
  const s = String(level || "SAFE").toUpperCase();
  if (s === "CRITICAL" || s === "HIGH")   return "HIGH";
  if (s === "MEDIUM") return "MEDIUM";
  return "SAFE";
}

function SeverityBadge({ level }) {
  const s = getSeverity(level);
  const cls = s === "HIGH" ? "severity-high" : s === "MEDIUM" ? "severity-medium" : "severity-safe";
  const icon = s === "HIGH"
    ? <AlertCircle size={12} />
    : s === "MEDIUM"
      ? <AlertTriangle size={12} />
      : <ShieldCheck size={12} />;
  return <span className={`alert-badge ${cls}`}>{icon} {level || s}</span>;
}

function Alerts() {
  const [alerts, setAlerts]       = useState([]);
  const [loading, setLoading]     = useState(true);
  const [error, setError]         = useState(false);
  const [filter, setFilter]       = useState("ALL");
  const [scope, setScope]         = useState("active");
  const [query, setQuery]         = useState("");
  const [refreshing, setRefreshing] = useState(false);

  const loadAlerts = async (showRefresh = false) => {
    try {
      if (showRefresh) setRefreshing(true);
      setError(false);

      const user  = JSON.parse(localStorage.getItem("cg_user") || "{}");
      const token = localStorage.getItem("token");
      if (!user.email || !token) { setError(true); setLoading(false); return; }

      const res = await fetch(`${API}/alerts?email=${user.email}&scope=${scope}`, {
        headers: { "Content-Type": "application/json", Authorization: `Bearer ${token}` },
      });

      if (res.status === 401) { localStorage.clear(); window.location.href = "/"; return; }

      const raw = await res.json();
      let parsed = [];
      if (typeof raw.body === "string")   parsed = JSON.parse(raw.body);
      else if (Array.isArray(raw.body))   parsed = raw.body;
      else if (Array.isArray(raw))        parsed = raw;

      setAlerts(parsed);
    } catch {
      setError(true);
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  };

  useEffect(() => {
    setLoading(true);
    loadAlerts();
    const id = setInterval(() => loadAlerts(false), 30000);
    return () => clearInterval(id);
  }, [scope]);

  const updateStatus = async (email, timestamp, newStatus) => {
    try {
      const token = localStorage.getItem("token");
      const res = await fetch(`${API}/alerts`, {
        method: "PUT",
        headers: { "Content-Type": "application/json", Authorization: `Bearer ${token}` },
        body: JSON.stringify({ email, timestamp, status: newStatus })
      });
      if (res.ok) {
        // Optimistic UI update
        if (newStatus === "ARCHIVED" && scope === "active") {
          setAlerts(prev => prev.filter(a => !(a.email === email && a.timestamp === timestamp)));
        } else if (newStatus !== "ARCHIVED" && scope === "archive") {
          setAlerts(prev => prev.filter(a => !(a.email === email && a.timestamp === timestamp)));
        } else {
          setAlerts(prev => prev.map(a => (a.email === email && a.timestamp === timestamp) ? { ...a, status: newStatus } : a));
        }
      }
    } catch (e) {
      console.error("Failed to update status", e);
    }
  };

  const counts = {
    ALL:    alerts.length,
    HIGH:   alerts.filter(a => getSeverity(a.level || a.severity || a.Severity) === "HIGH").length,
    MEDIUM: alerts.filter(a => getSeverity(a.level || a.severity || a.Severity) === "MEDIUM").length,
    SAFE:   alerts.filter(a => getSeverity(a.level || a.severity || a.Severity) === "SAFE").length,
  };

  const filtered = alerts.filter(a => {
    const sev = getSeverity(a.level || a.severity || a.Severity);
    if (filter !== "ALL" && sev !== filter) return false;
    const term = query.toLowerCase();
    const evidenceStr = Array.isArray(a.evidence) ? a.evidence.join(" ") : String(a.evidence || "");
    const resourcesStr = Array.isArray(a.affectedResources) ? a.affectedResources.join(" ") : String(a.affectedResources || "");
    return (
      (a.message || a.rootCause || "").toLowerCase().includes(term) ||
      (evidenceStr).toLowerCase().includes(term) ||
      (resourcesStr).toLowerCase().includes(term) ||
      (a.alertId || "").toLowerCase().includes(term)
    );
  });

  const FILTERS = [
    { key: "ALL",    label: "All" },
    { key: "HIGH",   label: "High" },
    { key: "MEDIUM", label: "Medium" },
    { key: "SAFE",   label: "Safe" },
  ];

  const filterActiveClass = (key) => {
    if (filter !== key) return "";
    if (key === "HIGH")   return "active-red";
    if (key === "MEDIUM") return "active-amber";
    if (key === "SAFE")   return "active-green";
    return "active";
  };

  const NEXT_STATUS = {
    "DETECTED": ["INVESTIGATING", "RESOLVED", "ARCHIVED"],
    "INVESTIGATING": ["ACKNOWLEDGED", "RESOLVED", "ARCHIVED"],
    "ACKNOWLEDGED": ["RESOLVED", "ARCHIVED"],
    "RESOLVED": ["ARCHIVED"],
    "ARCHIVED": ["INVESTIGATING"]
  };

  return (
    <MainLayout active="alerts" alertCount={scope === "active" ? counts.HIGH : 0}>
      <header className="page-header">
        <div>
          <p className="eyebrow">Incident Response</p>
          <h1 className="page-title">Alert Intelligence</h1>
          <p className="page-copy">
            Verified security incidents with root cause analysis and deduplication.
          </p>
        </div>
        
        {/* J.3 Active vs Archive Scope Toggle */}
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

      <div className="alerts-toolbar">
        <div className="filter-pills">
          {FILTERS.map(f => (
            <button
              key={f.key}
              className={`filter-pill ${filter === f.key ? filterActiveClass(f.key) : ""}`}
              onClick={() => setFilter(f.key)}
            >
              {f.label} ({counts[f.key]})
            </button>
          ))}
        </div>

        <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
          <div className="search-input-wrapper">
            <Search size={13} className="search-icon-inside" />
            <input
              type="text"
              placeholder="Search alerts…"
              value={query}
              onChange={e => setQuery(e.target.value)}
            />
          </div>
          <button className="icon-btn" onClick={() => loadAlerts(true)} disabled={refreshing}>
            <RefreshCw size={14} className={refreshing ? "spin" : ""} />
          </button>
        </div>
      </div>

      {loading ? (
        <AlertsGridSkeleton n={6} />
      ) : error ? (
        <div className="panel" style={{ borderColor: "var(--red-border)" }}>
          <div className="empty-state">
            <AlertTriangle size={32} className="red" />
            <h2>Connection Error</h2>
            <p className="metric-note">Unable to retrieve alerts.</p>
          </div>
        </div>
      ) : filtered.length === 0 ? (
        <div className="panel">
          <div className="empty-state">
            {scope === "active" ? <ShieldCheck size={36} className="green" /> : <Archive size={36} className="text-muted" />}
            <h2>No {scope === "active" ? "Active" : "Archived"} Alerts</h2>
            <p className="metric-note">
              {query || filter !== "ALL" ? "No alerts match your current filters." : `There are no ${scope} security incidents.`}
            </p>
          </div>
        </div>
      ) : (
        <section className="alerts-grid">
          {filtered.map((alert, i) => {
            const sev       = getSeverity(alert.level || alert.severity || alert.Severity);
            const sevClass  = sev === "HIGH" ? "severity-high" : sev === "MEDIUM" ? "severity-medium" : "severity-safe";
            
            // J.1 & J.4 Field Extraction
            const rootCause = alert.rootCause || alert.Root_Cause || alert.message || "Unknown root cause";
            const evidence = Array.isArray(alert.evidence) ? alert.evidence : (alert.Evidence ? [alert.Evidence] : ["No evidence provided"]);
            const resources = Array.isArray(alert.affectedResources) ? alert.affectedResources : (alert.Affected_Resources || []);
            const confidence = alert.confidence ? `${(alert.confidence * 100).toFixed(0)}%` : "N/A";
            
            const firstSeen = alert.firstSeen || alert.timestamp || "—";
            const latestSeen = alert.latestSeen || alert.timestamp || "—";
            const occurrences = alert.occurrences || 1;
            const status = alert.status || "DETECTED";

            return (
              <article key={alert.alertId ? (alert.alertId + alert.timestamp) : i} className={`alert-card ${sevClass}`}>
                <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 12 }}>
                  <SeverityBadge level={alert.Severity || sev} />
                  
                  {/* J.2 State Machine Actions */}
                  <div style={{ display: "flex", gap: 8, alignItems: "center" }}>
                    <span className="status-pill" style={{ fontSize: 11, background: "var(--surface)", border: "1px solid var(--border)" }}>
                      {status}
                    </span>
                    <select 
                      className="form-input" 
                      style={{ padding: "4px 8px", fontSize: 12, height: 26 }}
                      value=""
                      onChange={(e) => updateStatus(alert.email, alert.timestamp, e.target.value)}
                    >
                      <option value="" disabled>Action...</option>
                      {(NEXT_STATUS[status] || []).map(st => (
                        <option key={st} value={st}>Mark as {st}</option>
                      ))}
                    </select>
                    <button 
                      className="icon-btn" 
                      style={{ color: "var(--red)", height: 26, width: 26 }}
                      onClick={async () => {
                        if(window.confirm("Are you sure you want to delete this alert?")) {
                          try {
                            const token = localStorage.getItem("token");
                            const res = await fetch(`${API}/alerts?email=${encodeURIComponent(alert.email)}&timestamp=${encodeURIComponent(alert.timestamp)}`, {
                              method: "DELETE",
                              headers: { Authorization: `Bearer ${token}` }
                            });
                            if (res.ok) {
                              setAlerts(prev => prev.filter(a => !(a.email === alert.email && a.timestamp === alert.timestamp)));
                            }
                          } catch (e) { console.error(e); }
                        }
                      }}
                      title="Delete Alert"
                    >
                      <svg xmlns="http://www.w3.org/2000/svg" width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><path d="M3 6h18"></path><path d="M19 6v14c0 1-1 2-2 2H7c-1 0-2-1-2-2V6"></path><path d="M8 6V4c0-1 1-2 2-2h4c1 0 2 1 2 2v2"></path></svg>
                    </button>
                  </div>
                </div>

                <p className="alert-message" style={{ fontWeight: 600, fontSize: 15, marginBottom: 6 }}>
                  {rootCause}
                </p>
                
                <div style={{ fontSize: 12, color: "var(--text-muted)", display: "flex", gap: 16, marginBottom: 16 }}>
                  <span style={{ display: "flex", alignItems: "center", gap: 4 }}><Clock size={12} /> {latestSeen}</span>
                  <span style={{ display: "flex", alignItems: "center", gap: 4 }}><RefreshCw size={12} /> {occurrences} {occurrences === 1 ? 'occurrence' : 'occurrences'}</span>
                  <span style={{ display: "flex", alignItems: "center", gap: 4 }}><ShieldCheck size={12} /> Confidence: {confidence}</span>
                </div>

                <div className="alert-detail-grid">
                  <div className="alert-detail" style={{ gridColumn: "1 / -1" }}>
                    <strong><FileText size={12} style={{ display: "inline", marginBottom: -2 }} /> Evidence</strong>
                    <ul style={{ margin: 0, paddingLeft: 16, marginTop: 4 }}>
                      {evidence.map((ev, idx) => (
                        <li key={idx}>
                          {typeof ev === "object" 
                            ? (ev.name && ev.value ? `${ev.type || "Metric"}: ${ev.name} = ${ev.value}` : JSON.stringify(ev)) 
                            : ev}
                        </li>
                      ))}
                    </ul>
                  </div>
                  <div className="alert-detail" style={{ gridColumn: "1 / -1" }}>
                    <strong>Affected Resources</strong>
                    <span>{resources.length > 0 ? resources.join(", ") : "None specified"}</span>
                  </div>
                </div>
                
                {alert.AWS_Best_Practice_Reference && (
                  <div style={{ marginTop: 12, paddingTop: 12, borderTop: "1px solid var(--border)" }}>
                    <a href={alert.AWS_Best_Practice_Reference} target="_blank" rel="noopener noreferrer" style={{fontSize: 12, color: "var(--blue)"}}>View AWS Remediation Guide &rarr;</a>
                  </div>
                )}
              </article>
            );
          })}
        </section>
      )}
    </MainLayout>
  );
}

export default Alerts;
