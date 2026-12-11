import { useState } from "react";
import { useSearchParams, useNavigate } from "react-router-dom";
import { Shield, Loader2, CheckCircle } from "lucide-react";

function Recover() {
  const [searchParams] = useSearchParams();
  const navigate = useNavigate();
  const token = searchParams.get("token");

  const [newPassword, setNewPassword] = useState("");
  const [loading, setLoading] = useState(false);
  const [msg, setMsg] = useState({ text: "", type: "" });
  const [success, setSuccess] = useState(false);

  const showMsg = (text, type = "error") => setMsg({ text, type });

  const handleRecover = async (e) => {
    e.preventDefault();
    if (!token) {
      showMsg("Invalid or missing recovery token.");
      return;
    }
    if (!newPassword || newPassword.length < 8) {
      showMsg("Password must be at least 8 characters.");
      return;
    }

    setMsg({ text: "", type: "" });
    setLoading(true);

    try {
      const res = await fetch("https://zbh7jvxzl8.execute-api.us-east-1.amazonaws.com/prod/accept-recovery", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ token, newPassword })
      });
      const data = await res.json();
      if (res.status === 200) {
        setSuccess(true);
        showMsg("Account recovered successfully! Redirecting to login...", "success");
        setTimeout(() => navigate("/"), 2000);
      } else {
        showMsg(data.message || "Failed to recover account.");
      }
    } catch (err) {
      showMsg("Connection error. Please try again.");
    } finally {
      setLoading(false);
    }
  };

  if (!token) {
    return (
      <main className="auth-page">
        <div className="auth-wrap" style={{ textAlign: "center", padding: "40px" }}>
          <h2 style={{ color: "var(--red-soft)", marginBottom: "16px" }}>Invalid Link</h2>
          <p>The recovery link is missing or malformed. Please contact support.</p>
        </div>
      </main>
    );
  }

  return (
    <main className="auth-page">
      <div className="auth-wrap" style={{ maxWidth: 450, margin: "100px auto", padding: "40px", textAlign: "center" }}>
        
        <div className="brand-mark" style={{ width: 48, height: 48, borderRadius: 12, margin: "0 auto 24px", background: "var(--red)" }}>
          <Shield size={24} style={{ color: "white" }} />
        </div>
        
        <h1 style={{ fontSize: 24, marginBottom: 8 }}>Emergency Recovery</h1>
        <p style={{ color: "var(--muted)", marginBottom: 32 }}>Enter a new password to regain access to your account.</p>

        {msg.text && (
          <div className={`alert ${msg.type === "success" ? "alert-success" : "alert-error"}`} style={{ textAlign: "left", marginBottom: 20 }}>
            {msg.type === "success" ? <CheckCircle size={16} /> : null}
            <span>{msg.text}</span>
          </div>
        )}

        {!success && (
          <form onSubmit={handleRecover} style={{ display: "flex", flexDirection: "column", gap: 16 }}>
            <div className="form-group" style={{ textAlign: "left" }}>
              <label className="form-label">New Password</label>
              <input
                type="password"
                className="form-input"
                placeholder="••••••••"
                value={newPassword}
                onChange={(e) => setNewPassword(e.target.value)}
                required
              />
            </div>
            
            <button type="submit" className="btn btn-red" style={{ width: "100%" }} disabled={loading}>
              {loading ? <Loader2 size={18} className="spin" /> : "Reset & Recover"}
            </button>
          </form>
        )}
      </div>
    </main>
  );
}

export default Recover;
