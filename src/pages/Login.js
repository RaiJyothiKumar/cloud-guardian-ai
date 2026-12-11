import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { Eye, EyeOff, Shield, Loader2, AlertCircle, Sparkles } from "lucide-react";
import { API_BASE } from "../config/api";
import { getDemoAuthSession } from "../mocks/demoInterceptor";

function Login() {
  const navigate = useNavigate();
  const [email, setEmail]       = useState("");
  const [password, setPassword] = useState("");
  const [showPw, setShowPw]     = useState(false);
  const [msg, setMsg]           = useState("");
  const [loading, setLoading]   = useState(false);
  const [mfaRequired, setMfaRequired] = useState(false);
  const [mfaToken, setMfaToken]       = useState("");
  const [mfaCode, setMfaCode]         = useState("");

  const handleLogin = async (e) => {
    e.preventDefault();
    if (!email || !password) {
      setMsg("Please enter your email and password.");
      return;
    }
    setMsg("");
    setLoading(true);
    localStorage.removeItem("cg_demo_mode");

    try {
      const res = await fetch(
        `${API_BASE}/login`,
        {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ email, password }),
        }
      );
      const data = await res.json();

      if (res.status === 200) {
        if (data.mfaToken) {
          setMfaRequired(true);
          setMfaToken(data.mfaToken);
          setMsg("");
        } else {
          localStorage.setItem("token",     data.token);
          localStorage.setItem("refreshToken", data.refreshToken);
          localStorage.setItem("sessionId", data.sessionId);
          localStorage.setItem("email",     data.email);
          localStorage.setItem("role",      data.role);
          localStorage.setItem("tenantId",  data.tenantId);
          localStorage.setItem("cg_user",   JSON.stringify(data));
          navigate("/dashboard");
        }
      } else {
        setMsg(data.message || "Invalid email or password. Please try again.");
      }
    } catch {
      setMsg("Unable to connect. Please check your internet connection.");
    } finally {
      setLoading(false);
    }
  };

  const handleMfaSubmit = async (e) => {
    e.preventDefault();
    if (!mfaCode || mfaCode.length < 6) {
      setMsg("Please enter the 6-digit code.");
      return;
    }
    setMsg("");
    setLoading(true);
    localStorage.removeItem("cg_demo_mode");

    try {
      const res = await fetch(
        `${API_BASE}/login-mfa`,
        {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ mfaToken, code: mfaCode }),
        }
      );
      const data = await res.json();

      if (res.status === 200) {
        localStorage.setItem("token",     data.token);
        localStorage.setItem("refreshToken", data.refreshToken);
        localStorage.setItem("sessionId", data.sessionId);
        localStorage.setItem("email",     data.email);
        localStorage.setItem("role",      data.role);
        localStorage.setItem("tenantId",  data.tenantId);
        localStorage.setItem("cg_user",   JSON.stringify(data));
        navigate("/dashboard");
      } else {
        setMsg(data.message || "Invalid MFA code. Please try again.");
      }
    } catch {
      setMsg("Unable to connect. Please check your internet connection.");
    } finally {
      setLoading(false);
    }
  };

  const handleDemoLogin = () => {
    const demoSession = getDemoAuthSession();
    localStorage.setItem("cg_demo_mode", "true");
    localStorage.setItem("token", demoSession.token);
    localStorage.setItem("refreshToken", demoSession.refreshToken);
    localStorage.setItem("sessionId", demoSession.sessionId);
    localStorage.setItem("email", demoSession.email);
    localStorage.setItem("role", demoSession.role);
    localStorage.setItem("tenantId", demoSession.tenantId);
    localStorage.setItem("cg_user", JSON.stringify(demoSession));
    navigate("/dashboard");
  };

  return (
    <main className="auth-page">
      <div className="auth-wrap">

        {/* ── Left: Visual Panel ──────────────────── */}
        <section className="auth-visual">
          <div className="auth-visual-brand">
            <div className="brand-mark" style={{ width: 34, height: 34, borderRadius: 8 }}>
              <Shield size={16} />
            </div>
            <span className="auth-visual-brand-text">Cloud Guardian AI</span>
          </div>

          <div>
            <h1 className="auth-visual-headline">
              Intelligent cloud<br />security, automated.
            </h1>
            <p className="auth-visual-copy">
              Real-time AWS EC2 monitoring with ML-driven threat detection,
              automated incident response, and immutable audit trails.
            </p>
          </div>

          <div className="auth-stats">
            <div className="auth-stat">
              <strong>24/7</strong>
              <span>Live Monitoring</span>
            </div>
            <div className="auth-stat">
              <strong>ML</strong>
              <span>Risk Scoring</span>
            </div>
            <div className="auth-stat">
              <strong>Auto</strong>
              <span>Incident Response</span>
            </div>
          </div>
        </section>

        {/* ── Right: Form ─────────────────────────── */}
        <section className="auth-card">
          <p className="eyebrow">Welcome back</p>
          <h2>Sign in to your account</h2>
          <p style={{ marginTop: 4, marginBottom: 4, color: "var(--text-2)", fontSize: 14 }}>
            {mfaRequired ? "Enter the 6-digit code from your authenticator app." : "Enter your credentials to access the security console."}
          </p>

          {!mfaRequired ? (
          <form onSubmit={handleLogin} style={{ display: "flex", flexDirection: "column" }}>
            <div className="field">
              <label htmlFor="email">Email address</label>
              <input
                id="email"
                type="email"
                placeholder="you@company.com"
                value={email}
                autoComplete="email"
                onChange={e => setEmail(e.target.value)}
                disabled={loading}
                required
              />
            </div>

            <div className="field">
              <label htmlFor="password">Password</label>
              <div className="password-wrap">
                <input
                  id="password"
                  type={showPw ? "text" : "password"}
                  placeholder="Enter your password"
                  value={password}
                  autoComplete="current-password"
                  onChange={e => setPassword(e.target.value)}
                  disabled={loading}
                  required
                />
                <button
                  type="button"
                  className="eye-btn"
                  onClick={() => setShowPw(s => !s)}
                  aria-label={showPw ? "Hide password" : "Show password"}
                >
                  {showPw ? <EyeOff size={15} /> : <Eye size={15} />}
                </button>
              </div>
            </div>

            {msg && (
              <div className="message error" style={{ display: "flex", alignItems: "center", gap: 8 }}>
                <AlertCircle size={14} style={{ flexShrink: 0 }} />
                {msg}
              </div>
            )}

            <button
              type="submit"
              className="primary-btn"
              style={{ marginTop: 24, padding: "11px 20px", fontSize: 14, width: "100%" }}
              disabled={loading}
            >
              {loading ? <><Loader2 size={15} className="spin" /> Signing in...</> : "Sign In"}
            </button>

            <button
              type="button"
              onClick={handleDemoLogin}
              disabled={loading}
              style={{
                marginTop: 10,
                padding: "10px 20px",
                fontSize: 13,
                fontWeight: 600,
                width: "100%",
                display: "flex",
                alignItems: "center",
                justifyContent: "center",
                gap: 8,
                borderRadius: 8,
                cursor: "pointer",
                background: "rgba(59, 130, 246, 0.12)",
                color: "#60a5fa",
                border: "1px solid rgba(59, 130, 246, 0.35)"
              }}
            >
              <Sparkles size={14} /> One-Click Demo Login
            </button>
          </form>
          ) : (
          <form onSubmit={handleMfaSubmit} style={{ display: "flex", flexDirection: "column" }}>
            <div className="field">
              <label htmlFor="mfaCode">Authenticator Code</label>
              <input
                id="mfaCode"
                type="text"
                placeholder="000000"
                value={mfaCode}
                onChange={e => setMfaCode(e.target.value)}
                disabled={loading}
                required
                autoComplete="one-time-code"
                maxLength={6}
                style={{ letterSpacing: "4px", fontSize: "1.2rem", textAlign: "center" }}
              />
            </div>

            {msg && (
              <div className="message error" style={{ display: "flex", alignItems: "center", gap: 8 }}>
                <AlertCircle size={14} style={{ flexShrink: 0 }} />
                {msg}
              </div>
            )}

            <button
              type="submit"
              className="primary-btn"
              style={{ marginTop: 24, padding: "11px 20px", fontSize: 14, width: "100%" }}
              disabled={loading}
            >
              {loading ? <><Loader2 size={15} className="spin" /> Verifying...</> : "Verify MFA"}
            </button>
            
            <button
              type="button"
              className="outline-btn"
              style={{ marginTop: 12, padding: "11px 20px", fontSize: 14, width: "100%", background: "transparent", border: "1px solid var(--border)", color: "var(--text-2)" }}
              onClick={() => { setMfaRequired(false); setMfaToken(""); setMfaCode(""); setMsg(""); }}
              disabled={loading}
            >
              Back to Login
            </button>
          </form>
          )}

          <div className="auth-footer-links">
            <Link to="/forgot-password" className="auth-link">Forgot password?</Link>
            <Link to="/signup"          className="auth-link">Create an account</Link>
          </div>
        </section>

      </div>
    </main>
  );
}

export default Login;
