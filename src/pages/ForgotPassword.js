import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { Eye, EyeOff, Shield, Loader2, AlertCircle, CheckCircle, KeyRound } from "lucide-react";

function ForgotPassword() {
  const navigate = useNavigate();
  const [email, setEmail]           = useState("");
  const [otp, setOtp]               = useState("");
  const [newPassword, setNewPw]     = useState("");
  const [showPw, setShowPw]         = useState(false);
  const [otpSent, setOtpSent]       = useState(false);
  const [loading, setLoading]       = useState(false);
  const [msg, setMsg]               = useState({ text: "", type: "" });

  const showMsg = (text, type = "error") => setMsg({ text, type });

  // ── Step 1: Request OTP ───────────────────────────────────
  const sendOtp = async (e) => {
    e.preventDefault();
    if (!email) { showMsg("Please enter your email address."); return; }
    setMsg({ text: "", type: "" });
    setLoading(true);
    try {
      const res = await fetch(
        "https://zbh7jvxzl8.execute-api.us-east-1.amazonaws.com/prod/forgot-password",
        { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ email }) }
      );
      const data = await res.json();
      if (res.status === 200) {
        setOtpSent(true);
        showMsg("Reset code sent — check your inbox.", "success");
      } else {
        showMsg(data.message || "Could not send reset code. Please try again.");
      }
    } catch {
      showMsg("Unable to connect. Please check your internet connection.");
    } finally {
      setLoading(false);
    }
  };

  // ── Step 2: Reset password ───────────────────────────────
  const resetPassword = async (e) => {
    e.preventDefault();
    if (!otp || !newPassword) { showMsg("Please enter both the code and your new password."); return; }
    setMsg({ text: "", type: "" });
    setLoading(true);
    try {
      const res = await fetch(
        "https://zbh7jvxzl8.execute-api.us-east-1.amazonaws.com/prod/reset-password",
        { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ email, otp, newPassword }) }
      );
      const data = await res.json();
      if (res.status === 200) {
        showMsg("Password reset successfully. Redirecting to sign in...", "success");
        setTimeout(() => navigate("/"), 1800);
      } else {
        showMsg(data.message || "Reset failed. Please check your code and try again.");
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
              Secure account<br />recovery.
            </h1>
            <p className="auth-visual-copy">
              We'll send a one-time code to your registered email address.
              Your account credentials are never stored in plain text.
            </p>
          </div>

          <div className="auth-stats">
            <div className="auth-stat">
              <strong>OTP</strong>
              <span>One-Time Code</span>
            </div>
            <div className="auth-stat">
              <strong>Secure</strong>
              <span>Reset Flow</span>
            </div>
            <div className="auth-stat">
              <strong>Fast</strong>
              <span>Verification</span>
            </div>
          </div>
        </section>

        {/* ── Right: Form ─────────────────────────── */}
        <section className="auth-card">
          <p className="eyebrow">{otpSent ? "Step 2 of 2" : "Step 1 of 2"}</p>
          <h2>{otpSent ? "Enter your reset code" : "Reset your password"}</h2>
          <p style={{ marginTop: 4, marginBottom: 4, color: "var(--text-2)", fontSize: 14 }}>
            {otpSent
              ? `We sent a reset code to ${email}`
              : "Enter your account email and we'll send a reset code."}
          </p>

          {!otpSent ? (
            <form onSubmit={sendOtp} style={{ display: "flex", flexDirection: "column" }}>
              <div className="field">
                <label htmlFor="recovery-email">Email address</label>
                <input
                  id="recovery-email"
                  type="email"
                  placeholder="you@company.com"
                  value={email}
                  autoComplete="email"
                  onChange={e => setEmail(e.target.value)}
                  disabled={loading}
                  required
                />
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
                {loading ? <><Loader2 size={15} className="spin" /> Sending code...</> : "Send Reset Code"}
              </button>
            </form>
          ) : (
            <form onSubmit={resetPassword} style={{ display: "flex", flexDirection: "column" }}>
              <div className="field">
                <label htmlFor="recovery-otp" style={{ display: "flex", alignItems: "center", gap: 6 }}>
                  <KeyRound size={13} className="blue" /> Verification Code
                </label>
                <input
                  id="recovery-otp"
                  type="text"
                  placeholder="6-digit code"
                  value={otp}
                  onChange={e => setOtp(e.target.value)}
                  disabled={loading}
                  maxLength={6}
                  required
                  style={{ letterSpacing: "0.2em", fontWeight: 600, fontSize: 16 }}
                />
              </div>

              <div className="field">
                <label htmlFor="new-password">New Password</label>
                <div className="password-wrap">
                  <input
                    id="new-password"
                    type={showPw ? "text" : "password"}
                    placeholder="Create a new password"
                    value={newPassword}
                    autoComplete="new-password"
                    onChange={e => setNewPw(e.target.value)}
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
                {loading ? <><Loader2 size={15} className="spin" /> Resetting...</> : "Reset Password"}
              </button>

              <button
                type="button"
                className="ghost-btn"
                style={{ marginTop: 10, fontSize: 13, width: "100%" }}
                onClick={() => { setOtpSent(false); setMsg({ text: "", type: "" }); }}
                disabled={loading}
              >
                Change email
              </button>
            </form>
          )}

          <div className="auth-footer-links" style={{ marginTop: 18 }}>
            <Link to="/" className="auth-link">Back to sign in</Link>
          </div>
        </section>

      </div>
    </main>
  );
}

export default ForgotPassword;
