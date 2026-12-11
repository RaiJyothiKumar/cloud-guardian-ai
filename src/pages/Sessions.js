import { useEffect, useState } from "react";
import MainLayout from "../layouts/MainLayout";
import { toast } from "../components/Toast";
import { Server, ShieldAlert, Monitor, Smartphone, Loader2, AlertTriangle, X, Download } from "lucide-react";
import { SessionsGridSkeleton } from "../components/Skeleton";

const API = "https://zbh7jvxzl8.execute-api.us-east-1.amazonaws.com/prod";

function getDeviceIcon(device) {
  const s = String(device || "").toLowerCase();
  if (s.includes("phone") || s.includes("android") || s.includes("iphone") || s.includes("mobile")) {
    return <Smartphone size={22} className="indigo" />;
  }
  return <Monitor size={22} className="blue" />;
}

export default function Sessions() {
  const [activeTab, setActiveTab] = useState("overview"); // "overview" | "history"

  // Data States
  const [overviewData, setOverviewData] = useState({ currentDevice: null, recentActivity: [], suspiciousSessions: [] });
  const [historyData, setHistoryData] = useState([]);
  const [historyTotal, setHistoryTotal] = useState(0);
  const [historyPage, setHistoryPage] = useState(1);
  const [historyLimit] = useState(10);
  
  // Filter States
  const [filters, setFilters] = useState({ ip: "", browser: "" });

  // UI States
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [revokingIds, setRevokingIds] = useState([]);
  const [successIds, setSuccessIds] = useState([]);
  const [errorIds, setErrorIds] = useState([]);
  
  // Modals
  const [confirmModal, setConfirmModal] = useState({ open: false, sessionId: null, device: "" });
  const [confirmAllModal, setConfirmAllModal] = useState(false);
  const [revokingAll, setRevokingAll] = useState(false);

  // Load Data
  const loadData = async (showLoader = true) => {
    if (showLoader) setLoading(true);
    setError("");
    try {
      const user = JSON.parse(localStorage.getItem("cg_user") || "{}");
      const token = localStorage.getItem("token");
      const currentSessionId = localStorage.getItem("sessionId") || "";
      const myMasked = currentSessionId ? `cg_sess_****${currentSessionId.slice(-4)}` : "";

      if (!user.email || !token) { 
        setError("Session expired. Please sign in again."); 
        setLoading(false); 
        return; 
      }

      if (activeTab === "overview") {
        const res = await fetch(`${API}/sessions?email=${user.email}&currentSessionId=${myMasked}`, {
          headers: { "Content-Type": "application/json", Authorization: `Bearer ${token}` },
        });
        if (res.status === 401) { localStorage.clear(); window.location.href = "/"; return; }
        const raw = await res.json();
        const data = typeof raw.body === "string" ? JSON.parse(raw.body) : raw.body || raw;
        
        if (res.ok) {
          setOverviewData({
            currentDevice: data.currentDevice || null,
            recentActivity: data.recentActivity || [],
            suspiciousSessions: data.suspiciousSessions || []
          });
        } else {
          setError(data.message || "Failed to load overview.");
        }
      } else {
        const params = new URLSearchParams({
          email: user.email,
          scope: "history",
          page: historyPage,
          limit: historyLimit,
          ...(filters.ip && { ip: filters.ip }),
          ...(filters.browser && { browser: filters.browser })
        });

        const res = await fetch(`${API}/sessions?${params.toString()}`, {
          headers: { "Content-Type": "application/json", Authorization: `Bearer ${token}` },
        });
        if (res.status === 401) { localStorage.clear(); window.location.href = "/"; return; }
        const raw = await res.json();
        const data = typeof raw.body === "string" ? JSON.parse(raw.body) : raw.body || raw;
        
        if (res.ok) {
          setHistoryData(data.sessions || []);
          setHistoryTotal(data.total || 0);
        } else {
          setError(data.message || "Failed to load history.");
        }
      }
    } catch {
      setError("Network error. Please check your connection.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => { loadData(); }, [activeTab, historyPage]);

  // Actions
  const handleExport = async () => {
    try {
      const user = JSON.parse(localStorage.getItem("cg_user") || "{}");
      const token = localStorage.getItem("token");
      const res = await fetch(`${API}/sessions/export?email=${user.email}`, {
        headers: { "Content-Type": "application/json", Authorization: `Bearer ${token}` },
      });
      const raw = await res.json();
      const data = typeof raw.body === "string" ? JSON.parse(raw.body) : raw.body || raw;
      if (res.ok && data.exportUrl) {
        toast.success("Export ready", "Downloading CSV...");
        // Mock download
        window.open(data.exportUrl, '_blank');
      } else {
        toast.error("Export failed", data.message || "Could not generate export.");
      }
    } catch {
      toast.error("Export failed", "Network error.");
    }
  };

  const revokeSession = async (sessionId) => {
    setConfirmModal({ open: false, sessionId: null, device: "" });
    setRevokingIds(prev => [...prev, sessionId]);
    setErrorIds(prev => prev.filter(id => id !== sessionId));
    try {
      const token = localStorage.getItem("token");
      const res = await fetch(`${API}/revoke-session`, {
        method:  "POST",
        headers: { "Content-Type": "application/json", Authorization: `Bearer ${token}` },
        body: JSON.stringify({ sessionId }),
      });
      const data = await res.json();

      if (res.ok && data.success) {
        setSuccessIds(prev => [...prev, sessionId]);
        toast.success("Session revoked", data.message || "The device has been signed out.");
        const mySessionId = localStorage.getItem("sessionId") || "";
        const myMasked = mySessionId ? `cg_sess_****${mySessionId.slice(-4)}` : null;
        
        setTimeout(() => {
          if (sessionId === mySessionId || sessionId === myMasked) {
            localStorage.clear();
            window.location.href = "/";
          } else {
            loadData(false);
          }
        }, 1500);
      } else {
        setErrorIds(prev => [...prev, sessionId]);
        toast.error("Revoke failed", data.message || "Could not revoke this session.");
      }
    } catch {
      setErrorIds(prev => [...prev, sessionId]);
      toast.error("Revoke failed", "Network error. Please try again.");
    } finally {
      setRevokingIds(prev => prev.filter(id => id !== sessionId));
    }
  };

  const revokeAllSessions = async () => {
    setConfirmAllModal(false);
    setRevokingAll(true);
    try {
      const token = localStorage.getItem("token");
      const res = await fetch(`${API}/revoke-all-sessions`, {
        method:  "POST",
        headers: { "Content-Type": "application/json", Authorization: `Bearer ${token}` }
      });
      const data = await res.json();

      if (res.ok) {
        toast.success("All sessions revoked", data.message || "All devices have been signed out.");
        setTimeout(() => {
          localStorage.clear();
          window.location.href = "/";
        }, 1500);
      } else {
        toast.error("Revoke failed", data.message || "Could not revoke sessions.");
        setRevokingAll(false);
      }
    } catch {
      toast.error("Revoke failed", "Network error. Please try again.");
      setRevokingAll(false);
    }
  };

  const SessionCard = ({ session, title, isSuspicious = false }) => {
    const isRevoking = revokingIds.includes(session.sessionId);
    const isSuccess = successIds.includes(session.sessionId);
    const isError = errorIds.includes(session.sessionId);
    
    return (
      <div className={`session-card ${isSuspicious ? 'suspicious-card' : ''}`} style={isSuspicious ? {borderColor: 'var(--red)'} : {}}>
        <div className="session-badge">
          {isSuspicious ? <span className="badge badge-red">Suspicious</span> : <span className="badge badge-green">Active</span>}
        </div>

        <div style={{ display: "flex", alignItems: "center", gap: 14, marginTop: 8 }}>
          <div style={{
            width: 48, height: 48, borderRadius: "var(--radius)",
            background: "var(--surface-2)", border: "1px solid var(--border)",
            display: "flex", alignItems: "center", justifyContent: "center", flexShrink: 0,
          }}>
            {getDeviceIcon(session.device)}
          </div>
          <div>
            <p style={{ fontWeight: 700, fontSize: 15, color: "var(--text)" }}>
              {session.device || "Unknown Device"}
            </p>
            <p style={{ fontSize: 11, color: "var(--muted)", fontWeight: 600, textTransform: "uppercase", letterSpacing: "0.04em", marginTop: 2 }}>
              {title}
            </p>
          </div>
        </div>

        <div style={{
          background: "var(--surface-2)", border: "1px solid var(--border)",
          borderRadius: "var(--radius)", padding: "14px 16px",
          display: "flex", flexDirection: "column", gap: 10, marginTop: 14, flex: 1
        }}>
          <div className="data-row">
            <span className="row-label">IP Address</span>
            <span className="row-value mono">{session.ip || "—"}</span>
          </div>
          <div className="data-row">
            <span className="row-label">Location</span>
            <span className="row-value">{session.location || "—"}</span>
          </div>
          <div className="data-row">
            <span className="row-label">Browser</span>
            <span className="row-value">{session.browser || "—"}</span>
          </div>
          <div className="data-row">
            <span className="row-label">Signed In</span>
            <span className="row-value">{session.loginTime || "—"}</span>
          </div>
          {isSuspicious && (
            <div className="data-row">
              <span className="row-label" style={{color: 'var(--red)'}}>Risk Score</span>
              <span className="row-value" style={{color: 'var(--red)', fontWeight: 700}}>{session.riskScore}/100</span>
            </div>
          )}
          <div style={{ display: "flex", flexDirection: "column", gap: 6 }}>
            <span className="row-label">Session Token</span>
            <span className="code-block">{session.displaySessionId || session.sessionId || "—"}</span>
          </div>
        </div>

        <button
          className="danger-btn"
          style={{ 
            width: "100%", 
            marginTop: "14px",
            background: isSuccess ? "var(--green)" : isError ? "var(--red)" : undefined,
            color: (isSuccess || isError) ? "#fff" : undefined,
            borderColor: isSuccess ? "var(--green)" : isError ? "var(--red)" : undefined
          }}
          onClick={() => setConfirmModal({ open: true, sessionId: session.sessionId, device: session.device || "this device" })}
          disabled={isRevoking || isSuccess}
        >
          {isRevoking ? <><Loader2 size={14} className="spin" /> Revoking…</> : 
           isSuccess ? "Revoked!" : 
           isError ? "Failed" : "Revoke Session"}
        </button>
      </div>
    );
  };

  return (
    <MainLayout>
      <div className="page-header" style={{ marginBottom: 20 }}>
        <div>
          <h1 className="page-title">Session Management</h1>
          <p className="page-subtitle">Monitor and control active device sessions.</p>
        </div>
        <button
          className="danger-btn"
          onClick={() => setConfirmAllModal(true)}
          disabled={loading || revokingAll || (activeTab === "overview" && !overviewData.currentDevice && overviewData.recentActivity.length === 0)}
        >
          {revokingAll ? <><Loader2 size={16} className="spin" /> Revoking All…</> : <><ShieldAlert size={16} /> Revoke All Sessions</>}
        </button>
      </div>

      <div className="tabs" style={{ display: "flex", gap: "10px", marginBottom: "20px", borderBottom: "1px solid var(--border)", paddingBottom: "10px" }}>
        <button 
          className={`ghost-btn ${activeTab === "overview" ? "active" : ""}`}
          style={activeTab === "overview" ? { background: "var(--surface-2)", color: "var(--text)" } : {}}
          onClick={() => setActiveTab("overview")}
        >
          Overview
        </button>
        <button 
          className={`ghost-btn ${activeTab === "history" ? "active" : ""}`}
          style={activeTab === "history" ? { background: "var(--surface-2)", color: "var(--text)" } : {}}
          onClick={() => setActiveTab("history")}
        >
          History
        </button>
      </div>

      {error && (
        <div className="alert alert-error" style={{ marginBottom: 24 }}>
          <AlertTriangle size={18} />
          {error}
        </div>
      )}

      {loading ? (
        <SessionsGridSkeleton count={3} />
      ) : activeTab === "overview" ? (
        <div style={{ display: "flex", flexDirection: "column", gap: 32 }}>
          
          {overviewData.suspiciousSessions.length > 0 && (
            <section>
              <h2 style={{ fontSize: 18, color: "var(--red)", marginBottom: 16, display: "flex", alignItems: "center", gap: 8 }}>
                <ShieldAlert size={20} /> Suspicious Sessions
              </h2>
              <div className="panel-grid" style={{ gridTemplateColumns: "repeat(auto-fill, minmax(300px, 1fr))" }}>
                {overviewData.suspiciousSessions.map((s, i) => (
                  <SessionCard key={`suspicious-${i}`} session={s} title={`Suspicious Device #${i + 1}`} isSuspicious={true} />
                ))}
              </div>
            </section>
          )}

          {overviewData.currentDevice && (
            <section>
              <h2 style={{ fontSize: 18, color: "var(--text)", marginBottom: 16 }}>Current Device</h2>
              <div className="panel-grid" style={{ gridTemplateColumns: "repeat(auto-fill, minmax(300px, 1fr))" }}>
                <SessionCard session={overviewData.currentDevice} title="This Device" />
              </div>
            </section>
          )}

          <section>
            <h2 style={{ fontSize: 18, color: "var(--text)", marginBottom: 16 }}>Recent Activity (Last 48h)</h2>
            {overviewData.recentActivity.length === 0 ? (
              <div className="empty-state" style={{ padding: "40px 20px" }}>
                <Server size={32} className="muted" />
                <p className="metric-note">No recent activity.</p>
              </div>
            ) : (
              <div className="panel-grid" style={{ gridTemplateColumns: "repeat(auto-fill, minmax(300px, 1fr))" }}>
                {overviewData.recentActivity.map((s, i) => (
                  <SessionCard key={`recent-${i}`} session={s} title={`Device #${i + 1}`} />
                ))}
              </div>
            )}
          </section>

        </div>
      ) : (
        <div>
          <div style={{ display: "flex", gap: "10px", marginBottom: "20px", alignItems: "center", flexWrap: "wrap" }}>
            <input 
              className="input-field" 
              placeholder="Filter by IP..." 
              value={filters.ip} 
              onChange={e => setFilters({...filters, ip: e.target.value})} 
              style={{ width: "200px" }}
            />
            <input 
              className="input-field" 
              placeholder="Filter by Browser..." 
              value={filters.browser} 
              onChange={e => setFilters({...filters, browser: e.target.value})} 
              style={{ width: "200px" }}
            />
            <button className="primary-btn" onClick={() => { setHistoryPage(1); loadData(true); }}>Apply Filters</button>
            <div style={{ flex: 1 }}></div>
            <button className="ghost-btn" onClick={handleExport}>
              <Download size={16} style={{marginRight: 6}} /> Export CSV
            </button>
          </div>
          
          {historyData.length === 0 ? (
             <div className="empty-state" style={{ padding: "40px 20px" }}>
               <Server size={32} className="muted" />
               <p className="metric-note">No history found for these filters.</p>
             </div>
          ) : (
            <>
              <div className="panel-grid" style={{ gridTemplateColumns: "repeat(auto-fill, minmax(300px, 1fr))" }}>
                {historyData.map((s, i) => (
                  <SessionCard key={`hist-${i}`} session={s} title={`Device`} />
                ))}
              </div>
              <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginTop: "20px", padding: "10px", background: "var(--surface-2)", borderRadius: "var(--radius)" }}>
                <span className="muted">Showing page {historyPage} (Total: {historyTotal})</span>
                <div style={{ display: "flex", gap: "10px" }}>
                  <button className="ghost-btn" disabled={historyPage === 1} onClick={() => setHistoryPage(p => p - 1)}>Previous</button>
                  <button className="ghost-btn" disabled={historyPage * historyLimit >= historyTotal} onClick={() => setHistoryPage(p => p + 1)}>Next</button>
                </div>
              </div>
            </>
          )}
        </div>
      )}

      {/* Revoke Single Modal */}
      {confirmModal.open && (
        <div className="modal-overlay">
          <div className="modal-content">
            <div className="modal-header">
              <div style={{ display: "flex", alignItems: "center", gap: 10 }}>
                <AlertTriangle size={20} style={{ color: "var(--amber)", flexShrink: 0 }} />
                <h3 className="modal-title">Revoke Session</h3>
              </div>
              <button
                className="icon-btn"
                style={{ width: 28, height: 28, flexShrink: 0 }}
                onClick={() => setConfirmModal({ open: false, sessionId: null, device: "" })}
              >
                <X size={14} />
              </button>
            </div>
            <p className="modal-body">
              Are you sure you want to revoke the session for <strong style={{ color: "var(--text)" }}>{confirmModal.device}</strong>?
              That device will be signed out immediately and will need to re-authenticate.
            </p>
            <div className="modal-footer">
              <button className="ghost-btn" onClick={() => setConfirmModal({ open: false, sessionId: null, device: "" })}>Cancel</button>
              <button className="danger-btn" style={{ background: "var(--red)", color: "#fff", borderColor: "var(--red)" }} onClick={() => revokeSession(confirmModal.sessionId)}>Revoke Session</button>
            </div>
          </div>
        </div>
      )}

      {/* Revoke All Modal */}
      {confirmAllModal && (
        <div className="modal-overlay">
          <div className="modal-content">
            <div className="modal-header">
              <div style={{ display: "flex", alignItems: "center", gap: 10 }}>
                <ShieldAlert size={20} style={{ color: "var(--red)", flexShrink: 0 }} />
                <h3 className="modal-title" style={{ color: "var(--red)" }}>Revoke All Sessions</h3>
              </div>
              <button
                className="icon-btn"
                style={{ width: 28, height: 28, flexShrink: 0 }}
                onClick={() => setConfirmAllModal(false)}
              >
                <X size={14} />
              </button>
            </div>
            <p className="modal-body">
              You are about to instantly sign out <strong>all devices</strong> connected to this account, including the one you are currently using.
              <br /><br />
              This action cannot be undone. You will be redirected to the login screen immediately.
            </p>
            <div className="modal-footer">
              <button className="ghost-btn" onClick={() => setConfirmAllModal(false)}>Cancel</button>
              <button className="danger-btn" style={{ background: "var(--red)", color: "#fff", borderColor: "var(--red)" }} onClick={revokeAllSessions}>Yes, Revoke All Devices</button>
            </div>
          </div>
        </div>
      )}
    </MainLayout>
  );
}
