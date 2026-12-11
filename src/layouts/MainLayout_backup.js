import React from "react";
import { Link } from "react-router-dom";

const links = [
  { to: "/dashboard", id: "dashboard", label: "Dashboard", icon: "DB" },
  { to: "/settings", id: "settings", label: "Settings", icon: "ST" },
  { to: "/alerts", id: "alerts", label: "Alerts", icon: "AL" },
  { to: "/admin", id: "admin", label: "Admin", icon: "AD" }
];

function MainLayout({ children, active }) {
  const logout = () => {
  localStorage.removeItem("token");
  localStorage.removeItem("cg_user");
  localStorage.removeItem("email");

  window.location.replace("/");
};

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <div className="brand">
          <div className="brand-mark">CG</div>
          <div>
            <h2 className="brand-title">Cloud Guardian</h2>
            <p className="brand-subtitle">AI protection console</p>
          </div>
        </div>

        <nav className="nav-list" aria-label="Primary navigation">
          {links.map((link) => (
            <Link
              key={link.id}
              to={link.to}
              className={`nav-link ${active === link.id ? "active" : ""}`}
            >
              <span className="nav-icon">{link.icon}</span>
              <span>{link.label}</span>
            </Link>
          ))}
        </nav>

        <button onClick={logout} className="logout-btn">
          Logout
        </button>
      </aside>

      <main className="main-content">{children}</main>
    </div>
  );
}

export default MainLayout;
