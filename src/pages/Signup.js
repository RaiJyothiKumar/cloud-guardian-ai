import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { Eye, EyeOff, Shield, Loader2, AlertCircle, CheckCircle, KeyRound } from "lucide-react";

function Signup() {
  const navigate = useNavigate();
  const [email, setEmail]       = useState("");
  const [password, setPassword] = useState("");
  const [organizationName, setOrganizationName] = useState("");
  const [showPw, setShowPw]     = useState(false);
  const [otp, setOtp]           = useState("");
  const [otpSent, setOtpSent]   = useState(false);
  const [verified, setVerified] = useState(false);
  const [loading, setLoading]   = useState(false);
  const [msg, setMsg]           = useState({ text: "", type: "" });

  const showMsg = (text, type = "error") => setMsg({ text, type });

  // ── Step 1: Send OTP ──────────────────────────────────────
  const handleSendOtp = async (e) => {
    e.preventDefault();
    if (!email || !password) { showMsg("Please enter your email and password."); return; }
    setMsg({ text: "", type: "" });
    setLoading(true);
    try {
      const res = await fetch(
        "https://zbh7jvxzl8.execute-api.us-east-1.amazonaws.com/prod/send-otp",
        { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ email }) }
      );
      const data = await res.json();
      if (res.status === 200) {
        setOtpSent(true);
        showMsg("Verification code sent to your email.", "success");
      } else {
        showMsg(data.message || "Failed to send verification code.");
      }
    } catch {
      showMsg("Unable to connect. Please check your internet connection.");
    } finally {
      setLoading(false);
    }
  };

  // ── Step 2: Verify OTP ────────────────────────────────────
  const handleVerifyOtp = async (e) => {
    e.preventDefault();
    if (!otp) { showMsg("Please enter the verification code."); return; }
    setMsg({ text: "", type: "" });
    setLoading(true);
    try {
      const res = await fetch(
        "https://zbh7jvxzl8.execute-api.us-east-1.amazonaws.com/prod/verify-otp",
        { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ email, password, otp, organizationName }) }
      );
      const data = await res.json();
      if (res.status === 200) {
        setVerified(true);
        showMsg("Account created successfully! Redirecting to sign in...", "success");
        setTimeout(() => navigate("/"), 1800);
      } else {
        showMsg(data.message || "Invalid verification code. Please try again.");
      }
    } catch {
      showMsg("Connection error. Please try again.");
    } finally {
      setLoading(false);
    }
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
              Start monitoring<br />your cloud in minutes.
            </h1>
            <p className="auth-visual-copy">
              Connect your AWS account and get instant visibility into EC2 health,
              security posture, and threat activity — with zero manual configuration.
            </p>
          </div>

          <div className="auth-stats">
            <div className="auth-stat">
              <strong>TLS</strong>
              <span>Encrypted</span>
            </div>
            <div className="auth-stat">
              <strong>2FA</strong>
              <span>Email Verified</span>
            </div>
            <div className="auth-stat">
              <strong>Free</strong>
              <span>Get Started</span>
            </div>
          </div>
        </section>

        {/* ── Right: Form ─────────────────────────── */}
        <section className="auth-card">
          <p className="eyebrow">{otpSent ? "Step 2 of 2" : "Step 1 of 2"}</p>
          <h2>{otpSent ? "Verify your email" : "Create an account"}</h2>
          <p style={{ marginTop: 4, marginBottom: 4, color: "var(--text-2)", fontSize: 14 }}>
            {otpSent
              ? `We sent a 6-digit code to ${email}`
              : "Enter your details to get started."}
          </p>

          {!otpSent ? (
            <form onSubmit={handleSendOtp} style={{ display: "flex", flexDirection: "column" }}>
              <div className="field">
                <label htmlFor="signup-email">Email address</label>
                <input
                  id="signup-email"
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
                <label htmlFor="signup-organization">Organization Name</label>
                <input
                  id="signup-organization"
                  type="text"
                  placeholder="My Company (Optional)"
                  value={organizationName}
                  onChange={e => setOrganizationName(e.target.value)}
                  disabled={loading}
                />
              </div>

              <div className="field">
                <label htmlFor="signup-password">Password</label>
                <div className="password-wrap">
                  <input
                    id="signup-password"
                    type={showPw ? "text" : "password"}
                    placeholder="Create a strong password"
                    value={password}
                    autoComplete="new-password"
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
                {password.length > 0 && (
                  <div style={{ display: "flex", gap: 10, flexWrap: "wrap", marginTop: 8, background: "var(--surface-2)", padding: "6px 10px", borderRadius: 6, border: "1px solid var(--border)" }}>
                    <span style={{ fontSize: 11, fontWeight: 600, color: password.length >= 12 ? "#10b981" : "var(--text-2)" }}>
                      {password.length >= 12 ? "✓" : "○"} 12+ Chars
                    </span>
                    <span style={{ fontSize: 11, fontWeight: 600, color: /[A-Z]/.test(password) && /[a-z]/.test(password) ? "#10b981" : "var(--text-2)" }}>
                      {/[A-Z]/.test(password) && /[a-z]/.test(password) ? "✓" : "○"} Upper & Lower
                    </span>
                    <span style={{ fontSize: 11, fontWeight: 600, color: /[0-9]/.test(password) && /[^A-Za-z0-9]/.test(password) ? "#10b981" : "var(--text-2)" }}>
                      {/[0-9]/.test(password) && /[^A-Za-z0-9]/.test(password) ? "✓" : "○"} Number & Symbol
                    </span>
                  </div>
                )}
              </div>

              {msg.text && (
                <div className={`message ${msg.type}`} style={{ display: "flex", alignItems: "center", gap: 8 }}>
                  {msg.type === "success" ? <CheckCircle size={14} /> : <AlertCircle size={14} />}
                  {msg.text}
                </div>
              )}

              <button
                type="submit"
                className="primary-btn"
                style={{ marginTop: 24, padding: "11px 20px", fontSize: 14, width: "100%" }}
                disabled={loading}
              >
                {loading ? <><Loader2 size={15} className="spin" /> Sending code...</> : "Send Verification Code"}
              </button>
            </form>
          ) : (
            <form onSubmit={handleVerifyOtp} style={{ display: "flex", flexDirection: "column" }}>
              <div className="field">
                <label htmlFor="otp" style={{ display: "flex", alignItems: "center", gap: 6 }}>
                  <KeyRound size={13} className="blue" /> Verification Code
                </label>
                <input
                  id="otp"
                  type="text"
                  placeholder="Enter 6-digit code"
                  value={otp}
                  onChange={e => setOtp(e.target.value)}
                  disabled={loading || verified}
                  maxLength={6}
                  required
                  style={{ letterSpacing: "0.2em", fontWeight: 600, fontSize: 16 }}
                />
              </div>

              {msg.text && (
                <div className={`message ${msg.type}`} style={{ display: "flex", alignItems: "center", gap: 8 }}>
                  {msg.type === "success" ? <CheckCircle size={14} /> : <AlertCircle size={14} />}
                  {msg.text}
                </div>
              )}

              {!verified && (
                <button
                  type="submit"
                  className="primary-btn"
                  style={{ marginTop: 24, padding: "11px 20px", fontSize: 14, width: "100%" }}
                  disabled={loading}
                >
                  {loading ? <><Loader2 size={15} className="spin" /> Verifying...</> : "Verify & Create Account"}
                </button>
              )}

              <button
                type="button"
                className="ghost-btn"
                style={{ marginTop: 10, fontSize: 13, width: "100%" }}
                onClick={() => { setOtpSent(false); setMsg({ text: "", type: "" }); }}
                disabled={loading || verified}
              >
                Change email
              </button>
            </form>
          )}

          <div className="auth-footer-links" style={{ marginTop: 18 }}>
            <Link to="/" className="auth-link">Already have an account? Sign in</Link>
          </div>
        </section>

      </div>
    </main>
  );
}

export default Signup;
