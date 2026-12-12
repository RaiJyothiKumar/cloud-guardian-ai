import React, { useState, useEffect } from "react";
import { Link, useNavigate } from "react-router-dom";
import {
  LayoutDashboard, Bell, Server, Shield, ShieldCheck,
  Settings, Users, GraduationCap, Sun, Moon, LogOut,
  Megaphone, AlertTriangle, X, Eye
} from "lucide-react";
import { API_BASE, isDemoModeActive } from "../config/api";

// ── Nav structure with section grouping ───────────────────────
const NAV_SECTIONS = [
  {
    label: "Monitoring",
    links: [
      { to: "/dashboard", id: "dashboard", label: "Dashboard",       icon: <LayoutDashboard size={16} /> },
      { to: "/alerts",    id: "alerts",    label: "Alerts",          icon: <Bell size={16} />,    badge: true },
      { to: "/sessions",  id: "sessions",  label: "Active Sessions", icon: <Server size={16} /> },
    ],
  },
  {
    label: "Management",
    links: [
      { to: "/settings", id: "settings", label: "Settings",    icon: <Settings size={16} /> },
      { to: "/approvals", id: "approvals", label: "Approvals", icon: <ShieldCheck size={16} /> },
      { to: "/profile",  id: "profile",  label: "Skills Intel", icon: <GraduationCap size={16} /> },
    ],
  },
  {
    label: "Security",
    links: [
      { to: "/security", id: "security", label: "Command Center", icon: <Shield size={16} /> },
      { to: "/audit", id: "audit", label: "Audit Trail", icon: <ShieldCheck size={16} /> },
      { to: "/admin", id: "admin", label: "Admin Panel", icon: <Users size={16} /> },
      { to: "/api-keys", id: "api-keys", label: "API Keys", icon: <Server size={16} /> },
    ],
  },
];

function MainLayout({ children, active, alertCount = 0 }) {
  const navigate = useNavigate();
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [isLightMode, setIsLightMode] = useState(false);
  const [userEmail, setUserEmail] = useState("");
  const [userRole, setUserRole] = useState("SUPEROWNER");
  const [userTenant, setUserTenant] = useState("default-org");
  const [broadcast, setBroadcast] = useState(null);
  const [broadcastDismissed, setBroadcastDismissed] = useState(false);
  const [impersonatedBy, setImpersonatedBy] = useState("");

  useEffect(() => {
    const saved = localStorage.getItem("cg_theme");
    if (saved === "light") {
      setIsLightMode(true);
      document.body.classList.add("light-mode");
    }
    try {
      const user = JSON.parse(localStorage.getItem("cg_user") || "{}");
      setUserEmail(user.email || "");
      setUserRole(user.role || localStorage.getItem("role") || "SUPEROWNER");
      setUserTenant(user.tenantId || localStorage.getItem("tenantId") || "default-org");
      setImpersonatedBy(localStorage.getItem("cg_impersonated_by") || "");
    } catch (_) {
      setUserEmail("");
      setUserRole("SUPEROWNER");
      setUserTenant("default-org");
    }

    const loadBroadcast = async () => {
      try {
        const token = localStorage.getItem("token");
        if (!token) return;
        const res = await fetch(`${API_BASE}/admin/broadcast`, {
          headers: { "Content-Type": "application/json", Authorization: `Bearer ${token}` },
        });
        if (!res.ok) return;
        const raw = await res.json();
        const data = typeof raw.body === "string" ? JSON.parse(raw.body) : raw.body || raw;
        if (data?.active && data?.message) {
          const dismissKey = `cg_broadcast_dismissed_${data.updatedAt || data.message}`;
          if (sessionStorage.getItem(dismissKey) !== "1") {
            setBroadcast(data);
            setBroadcastDismissed(false);
          }
        } else {
          setBroadcast(null);
        }
      } catch (_) {
        // Non-blocking banner fetch
      }
    };
    loadBroadcast();
  }, []);

  const dismissBroadcast = () => {
    if (broadcast) {
      sessionStorage.setItem(`cg_broadcast_dismissed_${broadcast.updatedAt || broadcast.message}`, "1");
    }
    setBroadcastDismissed(true);
  };

  const exitImpersonation = () => {
    try {
      const raw = localStorage.getItem("cg_admin_restore");
      if (raw) {
        const saved = JSON.parse(raw);
        if (saved.token) localStorage.setItem("token", saved.token);
        if (saved.user) localStorage.setItem("cg_user", JSON.stringify(saved.user));
        if (saved.tenantId) localStorage.setItem("tenantId", saved.tenantId);
        if (saved.role) localStorage.setItem("role", saved.role);
      }
    } catch (_) {
      // ignore parse failure
    }
    localStorage.removeItem("cg_admin_restore");
    localStorage.removeItem("cg_impersonated_by");
    setImpersonatedBy("");
    navigate("/admin");
  };

  const toggleTheme = () => {
    if (isLightMode) {
      document.body.classList.remove("light-mode");
      localStorage.setItem("cg_theme", "dark");
      setIsLightMode(false);
    } else {
      document.body.classList.add("light-mode");
      localStorage.setItem("cg_theme", "light");
      setIsLightMode(true);
    }
  };

  const logout = async () => {
    try {
      const token = localStorage.getItem("token");
      const sessionId = localStorage.getItem("sessionId");
      if (token && sessionId) {
        await fetch(`${API_BASE}/revoke-session`, {
          method: "POST",
          headers: { "Content-Type": "application/json", "Authorization": `Bearer ${token}` },
          body: JSON.stringify({ sessionId })
        });
      }
    } catch (e) {
      console.error("Failed to revoke session on logout", e);
    }
    localStorage.clear();
    navigate("/");
  };

  const initials = userEmail
    ? userEmail.slice(0, 2).toUpperCase()
    : "CG";

  const displayEmail = userEmail || "Administrator";

  return (
    <div className="app-shell">

      {/* ── Mobile Topbar ──────────────────────────── */}
      <div className="mobile-topbar">
        <button
          className="menu-toggle"
          type="button"
          onClick={() => setSidebarOpen(s => !s)}
          aria-label="Toggle navigation"
        >
          <span /><span /><span />
        </button>
        <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
          <div className="brand-mark" style={{ width: 28, height: 28, borderRadius: 6 }}>
            <Shield size={14} />
          </div>
          <span style={{ fontFamily: "Outfit, sans-serif", fontSize: 15, fontWeight: 700, color: "var(--text)" }}>
            Cloud Guardian
          </span>
        </div>
        <div style={{ width: 36 }} />
      </div>

      {/* ── Sidebar ────────────────────────────────── */}
      <aside className={`sidebar ${sidebarOpen ? "open" : ""}`}>

        {/* Brand */}
        <div className="brand">
          <div className="brand-mark">
            <Shield size={18} />
          </div>
          <div>
            <h2 className="brand-title">Cloud Guardian</h2>
            <p className="brand-subtitle">AI Security Platform</p>
            {isDemoModeActive() && (
              <span
                style={{
                  display: "inline-block",
                  marginTop: 5,
                  fontSize: 10,
                  fontWeight: 700,
                  letterSpacing: "0.04em",
                  padding: "2px 8px",
                  borderRadius: 10,
                  background: "rgba(59, 130, 246, 0.16)",
                  color: "#60a5fa",
                  border: "1px solid rgba(59, 130, 246, 0.35)"
                }}
              >
                Demo Mode
              </span>
            )}
          </div>
        </div>

        {/* Navigation */}
        <nav className="nav-list" aria-label="Main navigation">
          {NAV_SECTIONS.map(section => (
            <div key={section.label} className="nav-section">
              <p className="nav-section-label">{section.label}</p>
              {section.links.map(link => (
                <Link
                  key={link.id}
                  to={link.to}
                  className={`nav-link ${active === link.id ? "active" : ""}`}
                  onClick={() => setSidebarOpen(false)}
                >
                  <span className="nav-icon">{link.icon}</span>
                  <span className="nav-link-label">{link.label}</span>
                  {link.badge && alertCount > 0 && (
                    <span className="nav-badge">{alertCount > 99 ? "99+" : alertCount}</span>
                  )}
                </Link>
              ))}
            </div>
          ))}
        </nav>

        {/* Footer */}
        <div className="sidebar-footer">
          <div className="sidebar-user">
            <div className="sidebar-avatar">{initials}</div>
            <div className="sidebar-user-info">
              <p className="sidebar-username" style={{ fontWeight: 700 }}>{displayEmail}</p>
              <div style={{ display: "flex", gap: 6, flexWrap: "wrap", marginTop: 4 }}>
                <span style={{
                  fontSize: 10, fontWeight: 700, padding: "1px 6px", borderRadius: 8,
                  background: userRole === "SUPEROWNER" ? "rgba(239, 68, 68, 0.18)" : "rgba(59, 130, 246, 0.18)",
                  color: userRole === "SUPEROWNER" ? "#ef4444" : "#3b82f6",
                  border: `1px solid ${userRole === "SUPEROWNER" ? "rgba(239, 68, 68, 0.35)" : "rgba(59, 130, 246, 0.35)"}`
                }}>
                  {userRole}
                </span>
                <span style={{
                  fontSize: 10, fontWeight: 700, padding: "1px 6px", borderRadius: 8,
                  background: "rgba(139, 92, 246, 0.18)", color: "#8b5cf6",
                  border: "1px solid rgba(139, 92, 246, 0.35)"
                }}>
                  🛡️ {userTenant.length > 15 ? userTenant.slice(0, 15) + "…" : userTenant}
                </span>
              </div>
            </div>
          </div>

          <div className="sidebar-actions">
            <button
              className="logout-btn"
              onClick={logout}
              title="Sign out"
            >
              <LogOut size={14} />
              Sign Out
            </button>

            <button
              className="theme-btn"
              onClick={toggleTheme}
              title={isLightMode ? "Switch to dark mode" : "Switch to light mode"}
              aria-label="Toggle theme"
            >
              {isLightMode ? <Moon size={15} /> : <Sun size={15} />}
            </button>
          </div>
        </div>
      </aside>

      {/* ── Mobile Overlay ─────────────────────────── */}
      <div
        className={`sidebar-overlay ${sidebarOpen ? "show" : ""}`}
        onClick={() => setSidebarOpen(false)}
      />

      {/* ── Main Content ───────────────────────────── */}
      <main className="main-content">
        {impersonatedBy && (
          <div
            style={{
              display: "flex",
              alignItems: "center",
              justifyContent: "space-between",
              gap: 12,
              padding: "10px 16px",
              marginBottom: 16,
              borderRadius: "var(--radius)",
              background: "rgba(245, 158, 11, 0.14)",
              border: "1px solid rgba(245, 158, 11, 0.35)",
              color: "#fbbf24",
              fontSize: 13,
              fontWeight: 600,
            }}
          >
            <span style={{ display: "flex", alignItems: "center", gap: 8 }}>
              <Eye size={15} />
              Masked Support Session — viewing <strong>{userTenant}</strong> (initiated by {impersonatedBy})
            </span>
            <button
              type="button"
              onClick={exitImpersonation}
              style={{
                padding: "5px 12px",
                borderRadius: 6,
                background: "rgba(245, 158, 11, 0.22)",
                border: "1px solid rgba(245, 158, 11, 0.45)",
                color: "#fef3c7",
                cursor: "pointer",
                fontSize: 12,
                fontWeight: 700,
              }}
            >
              Exit Impersonation
            </button>
          </div>
        )}

        {broadcast?.active && !broadcastDismissed && (() => {
          const sev = String(broadcast.severity || "INFO").toUpperCase();
          const styleMap = {
            CRITICAL: {
              bg: "rgba(239, 68, 68, 0.14)",
              border: "rgba(239, 68, 68, 0.4)",
              color: "#fca5a5",
            },
            WARNING: {
              bg: "rgba(245, 158, 11, 0.14)",
              border: "rgba(245, 158, 11, 0.4)",
              color: "#fcd34d",
            },
            INFO: {
              bg: "rgba(59, 130, 246, 0.14)",
              border: "rgba(59, 130, 246, 0.35)",
              color: "#93c5fd",
            },
          };
          const palette = styleMap[sev] || styleMap.INFO;
          return (
            <div
              role="status"
              style={{
                display: "flex",
                alignItems: "center",
                justifyContent: "space-between",
                gap: 12,
                padding: "10px 16px",
                marginBottom: 18,
                borderRadius: "var(--radius)",
                background: palette.bg,
                border: `1px solid ${palette.border}`,
                color: palette.color,
                fontSize: 13,
                fontWeight: 600,
              }}
            >
              <span style={{ display: "flex", alignItems: "center", gap: 10 }}>
                {sev === "INFO" ? <Megaphone size={15} /> : <AlertTriangle size={15} />}
                <span style={{ textTransform: "uppercase", fontSize: 11, fontWeight: 800, letterSpacing: "0.04em" }}>
                  [{sev}]
                </span>
                <span>{broadcast.message}</span>
              </span>
              <button
                type="button"
                onClick={dismissBroadcast}
                aria-label="Dismiss announcement"
                style={{
                  background: "transparent",
                  border: "none",
                  color: palette.color,
                  cursor: "pointer",
                  padding: 4,
                  display: "flex",
                  alignItems: "center",
                }}
              >
                <X size={15} />
              </button>
            </div>
          );
        })()}

        {children}
      </main>

    </div>
  );
}

export default MainLayout;
