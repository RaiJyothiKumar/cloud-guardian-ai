import { useState, useEffect } from "react";
import { useSearchParams, Link } from "react-router-dom";
import { CheckCircle, AlertCircle, Loader2, Shield } from "lucide-react";

const API = "https://zbh7jvxzl8.execute-api.us-east-1.amazonaws.com/prod";

function AcceptInvite() {
  const [searchParams] = useSearchParams();
  const token = searchParams.get("token");

  const [step, setStep]         = useState("loading"); // loading | valid | error | accepted
  const [invite, setInvite]     = useState(null);
  const [password, setPassword] = useState("");
  const [msg, setMsg]           = useState("");
  const [accepting, setAccepting] = useState(false);

  useEffect(() => {
    if (!token) { setStep("error"); setMsg("No invite token found in URL."); return; }

    const validate = async () => {
      try {
        const res  = await fetch(`${API}/invite?token=${token}`);
        const data = await res.json();
        if (res.ok && data.valid) {
          setInvite(data);
          setStep("valid");
        } else {
          setStep("error");
          setMsg(data.message || "Invite is invalid or has expired.");
        }
      } catch {
        setStep("error");
        setMsg("Network error. Please try again.");
      }
    };
    validate();
  }, [token]);

  const acceptInvite = async (e) => {
    e.preventDefault();
    setAccepting(true);
    try {
      const res  = await fetch(`${API}/accept-invite?token=${token}`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ token, password }),
      });
      const data = await res.json();
      if (res.ok) {
        setStep("accepted");
      } else {
        setMsg(data.message || "Could not accept invite.");
      }
    } catch {
      setMsg("Network error. Please try again.");
    } finally {
      setAccepting(false);
    }
  };

  return (
    <main className="auth-page">
      <div className="auth-wrap" style={{ maxWidth: 500, margin: "0 auto" }}>
        <section className="auth-card" style={{ width: "100%" }}>
          <div style={{ display: "flex", alignItems: "center", gap: 10, marginBottom: 20 }}>
            <div className="brand-mark" style={{ width: 34, height: 34, borderRadius: 8 }}>
              <Shield size={16} />
            </div>
            <span style={{ fontWeight: 700, fontSize: 15 }}>Cloud Guardian AI</span>
          </div>

          {step === "loading" && (
            <div style={{ display: "flex", flexDirection: "column", alignItems: "center", gap: 12, padding: "32px 0" }}>
              <Loader2 size={28} className="spin" style={{ color: "var(--blue)" }} />
              <p style={{ color: "var(--text-2)", fontSize: 14 }}>Validating invite…</p>
            </div>
          )}

          {step === "error" && (
            <div style={{ textAlign: "center", padding: "20px 0" }}>
              <AlertCircle size={36} style={{ color: "var(--red)", marginBottom: 12 }} />
              <h2 style={{ fontSize: 18, marginBottom: 8 }}>Invite Invalid</h2>
              <p style={{ color: "var(--text-2)", fontSize: 14, marginBottom: 20 }}>{msg}</p>
              <Link to="/" className="primary-btn" style={{ padding: "10px 24px", fontSize: 14 }}>Back to Sign In</Link>
            </div>
          )}

          {step === "valid" && invite && (
            <form onSubmit={acceptInvite} style={{ display: "flex", flexDirection: "column", gap: 16 }}>
              <div>
                <p className="eyebrow">You're invited</p>
                <h2 style={{ marginBottom: 6 }}>Join the team</h2>
                <p style={{ color: "var(--text-2)", fontSize: 13 }}>
                  <strong>{invite.invitedBy}</strong> has invited <strong>{invite.inviteeEmail}</strong> to join as <strong>{invite.role}</strong>.
                </p>
              </div>

              <div className="field">
                <label htmlFor="accept-password">
                  {invite.isNewUser !== false ? "Set a password for your account" : "Confirm your password to join"}
                </label>
                <input
                  id="accept-password"
                  type="password"
                  placeholder="Create a strong password"
                  value={password}
                  onChange={e => setPassword(e.target.value)}
                  required
                  autoComplete="new-password"
                />
              </div>

              {msg && (
                <div className="message error" style={{ display: "flex", alignItems: "center", gap: 8 }}>
                  <AlertCircle size={14} /> {msg}
                </div>
              )}

              <button type="submit" className="primary-btn" disabled={accepting}
                style={{ padding: "11px 20px", fontSize: 14, width: "100%" }}>
                {accepting ? <><Loader2 size={14} className="spin" /> Joining team…</> : "Accept Invite & Join"}
              </button>
            </form>
          )}

          {step === "accepted" && (
            <div style={{ textAlign: "center", padding: "20px 0" }}>
              <CheckCircle size={40} style={{ color: "var(--green)", marginBottom: 14 }} />
              <h2 style={{ fontSize: 18, marginBottom: 8 }}>Welcome to the team!</h2>
              <p style={{ color: "var(--text-2)", fontSize: 14, marginBottom: 20 }}>Your account has been set up. Sign in to get started.</p>
              <Link to="/" className="primary-btn" style={{ padding: "10px 24px", fontSize: 14 }}>Sign In Now</Link>
            </div>
          )}
        </section>
      </div>
    </main>
  );
}

export default AcceptInvite;
