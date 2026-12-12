import { useEffect, useState } from "react";
import MainLayout from "../layouts/MainLayout";
import { toast } from "../components/Toast";
import NotificationChannels from "../components/NotificationChannels";
import GovernanceSettings from "../components/GovernanceSettings";
import { QRCodeSVG } from "qrcode.react";
import { ShieldAlert, Save, Loader2, AlertTriangle, Users, UserPlus, X, ShieldCheck, Eye, Wrench, ArrowLeftRight, Lock, Key, Crown, Cloud, Plug, Trash2, Plus } from "lucide-react";
import { API_BASE as API, DEFAULT_ACCOUNT_ID } from "../config/api";

function Settings() {
  const [threshold, setThreshold]   = useState(80);
  const [autoStop, setAutoStop]     = useState(true);
  const [safeMode, setSafeMode]     = useState(true);
  const [isSaving, setIsSaving]     = useState(false);

  // Panic modal state
  const [showPanic, setShowPanic]   = useState(false);
  const [panicReason, setPanicReason] = useState("Manual emergency stop from Settings");
  const [isPanicking, setIsPanicking] = useState(false);

  // ── Load settings ────────────────────────────────────────
  useEffect(() => {
    const load = async () => {
      try {
        const user  = JSON.parse(localStorage.getItem("cg_user") || "{}");
        const token = localStorage.getItem("token");
        if (!user.email || !token) return;

        const res = await fetch(`${API}/settings?email=${user.email}`, {
          headers: { "Content-Type": "application/json", Authorization: `Bearer ${token}` },
        });
        if (!res.ok) return;

        const raw  = await res.json();
        const data = typeof raw.body === "string" ? JSON.parse(raw.body) : raw.body || raw;
        setThreshold(data.threshold ?? 80);
        setAutoStop(data.autoStop  !== false);
        setSafeMode(data.safeMode  !== false);
      } catch { /* silently ignore on load */ }
    };
    load();
  }, []);

  // ── Save settings ────────────────────────────────────────
  const saveSettings = async () => {
    setIsSaving(true);
    try {
      const user  = JSON.parse(localStorage.getItem("cg_user") || "{}");
      const token = localStorage.getItem("token");

      const res = await fetch(`${API}/settings`, {
        method:  "POST",
        headers: { "Content-Type": "application/json", Authorization: `Bearer ${token}` },
        body: JSON.stringify({ email: user.email, threshold, autoStop, safeMode }),
      });
      const data = await res.json();

      if (res.ok) {
        toast.success("Settings saved", "Your security policy has been updated.");
      } else {
        toast.error("Save failed", data.message || "Could not save settings. Please try again.");
      }
    } catch {
      toast.error("Save failed", "Network error. Please check your connection.");
    } finally {
      setIsSaving(false);
    }
  };

  // ── Panic stop ───────────────────────────────────────────
  const executePanic = async () => {
    if (!panicReason.trim()) {
      toast.warning("Reason required", "Please enter a reason before triggering an emergency stop.");
      return;
    }
    setIsPanicking(true);
    try {
      const user  = JSON.parse(localStorage.getItem("cg_user") || "{}");
      const token = localStorage.getItem("token");

      const res = await fetch(`${API}/stop`, {
        method:  "POST",
        headers: { "Content-Type": "application/json", Authorization: `Bearer ${token}` },
        body: JSON.stringify({ email: user.email, reason: panicReason }),
      });
      const data = await res.json();

      if (res.ok) {
        toast.success("Instance stopped", data.message || "Emergency stop signal transmitted successfully.");
        setShowPanic(false);
      } else {
        toast.error("Stop failed", data.message || "Could not execute emergency stop.");
      }
    } catch {
      toast.error("Stop failed", "Network error. Please try again.");
    } finally {
      setIsPanicking(false);
    }
  };

  const thresholdColor = threshold >= 80 ? "var(--red)" : threshold >= 50 ? "var(--amber)" : "var(--green)";

  // ── Team Members State ───────────────────────────────────
  const [members, setMembers]           = useState([]);
  const [pendingInvites, setPending]    = useState([]);
  const [inviteEmail, setInviteEmail]   = useState("");
  const [inviteRole, setInviteRole]     = useState("VIEWER");
  const [inviting, setInviting]         = useState(false);
  const [teamLoading, setTeamLoading]   = useState(false);

  const ROLE_ICONS = {
    SUPEROWNER:   <Crown        size={13} style={{ color: "#ef4444" }} />,
    TEAMOWNER:    <ShieldCheck size={13} style={{ color: "#f59e0b" }} />,
    ADMIN:    <ShieldAlert  size={13} style={{ color: "#3b82f6" }} />,
    ENGINEER: <Wrench       size={13} style={{ color: "#8b5cf6" }} />,
    VIEWER:   <Eye          size={13} style={{ color: "#6b7280" }} />,
  };

  useEffect(() => {
    const loadTeam = async () => {
      const token    = localStorage.getItem("token");
      const tenantId = localStorage.getItem("tenantId");
      if (!token || !tenantId) return;
      setTeamLoading(true);
      try {
        const res  = await fetch(`${API}/team`, {
          headers: { Authorization: `Bearer ${token}` },
        });
        const data = await res.json();
        if (res.ok) {
          const all = data.members || [];
          setMembers(all.filter(m => m.role !== undefined));
        }
      } catch { /* ignore */ } finally {
        setTeamLoading(false);
      }
    };
    loadTeam();
  }, []);

  const sendInvite = async () => {
    if (!inviteEmail) { toast.warning("Email required", "Enter the invitee email."); return; }
    setInviting(true);
    try {
      const token = localStorage.getItem("token");
      const res = await fetch(`${API}/invite`, {
        method: "POST",
        headers: { "Content-Type": "application/json", Authorization: `Bearer ${token}` },
        body: JSON.stringify({ inviteeEmail: inviteEmail, role: inviteRole }),
      });
      const data = await res.json();
      if (res.ok) {
        if (data.emailSent) {
          toast.success("Invite sent!", `${inviteEmail} has been invited as ${inviteRole}.`);
        } else if (data.sesVerificationDispatched) {
          toast.success(
            "Invite created — verification pending",
            `SES sandbox: a verification email was sent to ${inviteEmail}. Once they verify, the invite link will work.`
          );
          // Copy invite link to clipboard for manual sharing
          if (data.inviteLink) {
            try { await navigator.clipboard.writeText(data.inviteLink); } catch {}
          }
        } else {
          toast.success(
            "Invite created",
            `Email could not be delivered (SES sandbox). Invite link copied to clipboard — share manually.`
          );
          if (data.inviteLink) {
            try { await navigator.clipboard.writeText(data.inviteLink); } catch {}
          }
        }
        setInviteEmail("");
        setPending(prev => [...prev, {
          inviteeEmail: inviteEmail,
          role: inviteRole,
          status: "PENDING",
          inviteToken: data.inviteToken,
          inviteLink: data.inviteLink,
          emailSent: data.emailSent
        }]);
      } else {
        toast.error("Invite failed", data.message || "Could not send invite.");
      }
    } catch {
      toast.error("Invite failed", "Network error.");
    } finally {
      setInviting(false);
    }
  };

  const revokeInvite = async (token_val) => {
    try {
      const token = localStorage.getItem("token");
      const res = await fetch(`${API}/invite?token=${token_val}`, {
        method: "DELETE",
        headers: { Authorization: `Bearer ${token}` },
      });
      if (res.ok) {
        toast.success("Invite revoked", "The invitation has been cancelled.");
        setPending(prev => prev.filter(i => i.inviteToken !== token_val));
      } else {
        const data = await res.json();
        toast.error("Revoke failed", data.message);
      }
    } catch {
      toast.error("Revoke failed", "Network error.");
    }
  };

  return (
    <MainLayout active="settings">

      {/* ── Header ──────────────────────────────── */}
      <header className="page-header">
        <div>
          <p className="eyebrow">Automation Policy</p>
          <h1 className="page-title">Settings</h1>
          <p className="page-copy">
            Configure automated threat response, CPU risk thresholds, and instance protection rules.
          </p>
        </div>
        <div className="status-pill">
          <span className="status-dot" style={{ background: "var(--blue)" }} />
          Threshold: {threshold}%
        </div>
      </header>

      {/* ── Settings Card ────────────────────────── */}
      <div style={{ maxWidth: 620 }}>
        <section className="panel">

          {/* Auto-Stop */}
          <div className="setting-row">
            <div className="setting-info">
              <h3 className="setting-title">Auto-Stop on Threshold Breach</h3>
              <p className="setting-copy">
                Automatically stop the EC2 instance when CPU usage exceeds the configured risk threshold.
              </p>
            </div>
            <div
              className={`ios-switch ${autoStop ? "active" : ""}`}
              role="switch"
              aria-checked={autoStop}
              tabIndex={0}
              onClick={() => setAutoStop(s => !s)}
              onKeyDown={e => (e.key === " " || e.key === "Enter") && setAutoStop(s => !s)}
            />
          </div>

          {/* Deep Scan */}
          <div className="setting-row">
            <div className="setting-info">
              <h3 className="setting-title">Deep Integrity Scan</h3>
              <p className="setting-copy">
                Run additional ML verification steps before clearing incident logs from the audit trail.
              </p>
            </div>
            <div
              className={`ios-switch ${safeMode ? "active" : ""}`}
              role="switch"
              aria-checked={safeMode}
              tabIndex={0}
              onClick={() => setSafeMode(s => !s)}
              onKeyDown={e => (e.key === " " || e.key === "Enter") && setSafeMode(s => !s)}
            />
          </div>

          {/* Risk Threshold */}
          <div className="setting-row col">
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start" }}>
              <div className="setting-info">
                <h3 className="setting-title">Risk Threshold</h3>
                <p className="setting-copy">
                  Automated mitigation triggers when CPU usage exceeds this value.
                </p>
              </div>
              <span style={{
                fontFamily: "Outfit, sans-serif",
                fontSize: 22,
                fontWeight: 700,
                color: thresholdColor,
                marginLeft: 16,
                flexShrink: 0,
              }}>
                {threshold}%
              </span>
            </div>
            <input
              className="range-input"
              type="range"
              min={1}
              max={100}
              value={threshold}
              onChange={e => setThreshold(Number(e.target.value))}
              aria-label="Risk threshold percentage"
              style={{
                background: `linear-gradient(to right, ${thresholdColor} 0%, ${thresholdColor} ${threshold}%, var(--surface-3) ${threshold}%, var(--surface-3) 100%)`,
              }}
            />
            <div style={{ display: "flex", justifyContent: "space-between", fontSize: 11, color: "var(--muted)", fontWeight: 600 }}>
              <span>1% — Sensitive</span>
              <span>100% — Permissive</span>
            </div>
          </div>

          {/* Save */}
          <button
            className="primary-btn"
            style={{ width: "100%", marginTop: 24, padding: "11px 20px" }}
            onClick={saveSettings}
            disabled={isSaving}
          >
            {isSaving ? <><Loader2 size={15} className="spin" /> Saving…</> : <><Save size={15} /> Save Settings</>}
          </button>
        </section>

        {/* ── Danger Zone ──────────────────────────── */}
        <div className="danger-zone">
          <p className="danger-zone-title">
            <AlertTriangle size={14} /> Danger Zone
          </p>
          <p className="danger-zone-copy">
            The emergency stop immediately terminates your monitored EC2 instance.
            This action will disrupt active workloads and requires a restart to recover.
            It is logged permanently in the audit trail.
          </p>
          <button
            className="danger-btn"
            style={{ padding: "10px 20px" }}
            onClick={() => setShowPanic(true)}
          >
            <ShieldAlert size={15} /> Emergency Instance Stop
          </button>
        </div>
      </div>

      {/* ── Panic Confirm Modal ──────────────────── */}
      {showPanic && (
        <div className="confirm-modal-overlay">
          <div className="confirm-modal-card">
            <div className="modal-header">
              <ShieldAlert size={22} style={{ color: "var(--red-soft)", flexShrink: 0 }} />
              <h3 className="modal-title" style={{ color: "var(--red-soft)" }}>
                Emergency Instance Stop
              </h3>
            </div>

            <p className="modal-body">
              You are about to transmit an emergency stop signal to your EC2 instance.
              This will immediately terminate all running processes and active connections.
            </p>

            <div className="field" style={{ marginTop: 0, marginBottom: 24 }}>
              <label>Reason for emergency stop (required for audit log)</label>
              <input
                type="text"
                value={panicReason}
                onChange={e => setPanicReason(e.target.value)}
                placeholder="Describe the reason…"
                disabled={isPanicking}
              />
            </div>

            <div className="modal-footer">
              <button
                className="ghost-btn"
                onClick={() => setShowPanic(false)}
                disabled={isPanicking}
              >
                Cancel
              </button>
              <button
                className="danger-btn"
                style={{ background: "var(--red)", color: "#fff", borderColor: "var(--red)" }}
                onClick={executePanic}
                disabled={isPanicking}
              >
                {isPanicking
                  ? <><Loader2 size={14} className="spin" /> Stopping Instance…</>
                  : <><ShieldAlert size={14} /> Confirm Emergency Stop</>}
              </button>
            </div>
          </div>
        </div>
      )}

      {/* ── AWS Connections ────────────────────────── */}
      <AwsConnectionsPanel API={API} />

      {/* ── Team Members ────────────────────────── */}
      <div style={{ maxWidth: 720, marginTop: 32 }}>
        <div className="card" style={{ padding: 28 }}>
          <div style={{ display: "flex", alignItems: "center", gap: 10, marginBottom: 20 }}>
            <Users size={18} style={{ color: "var(--blue)" }} />
            <h2 style={{ fontSize: 16, fontWeight: 600, margin: 0 }}>Team Members</h2>
            <span style={{ marginLeft: "auto", fontSize: 12, color: "var(--text-2)" }}>
              {members.length} member{members.length !== 1 ? "s" : ""}
            </span>
          </div>

          {/* Member list */}
          {teamLoading ? (
            <div style={{ display: "flex", justifyContent: "center", padding: 20 }}>
              <Loader2 size={20} className="spin" style={{ color: "var(--text-2)" }} />
            </div>
          ) : members.length === 0 ? (
            <p style={{ color: "var(--text-2)", fontSize: 13, marginBottom: 16 }}>No team members yet.</p>
          ) : (
            <div style={{ display: "flex", flexDirection: "column", gap: 8, marginBottom: 20 }}>
              {members.map((m, i) => (
                <div key={i} style={{
                  display: "flex", alignItems: "center", gap: 12,
                  padding: "10px 14px", borderRadius: 8,
                  background: "var(--surface-2)", fontSize: 13
                }}>
                  <div style={{ width: 30, height: 30, borderRadius: "50%", background: "var(--surface-3)",
                    display: "flex", alignItems: "center", justifyContent: "center",
                    fontSize: 12, fontWeight: 700, color: "var(--text-1)" }}>
                    {(m.userId || "")[0]?.toUpperCase()}
                  </div>
                  <span style={{ flex: 1, color: "var(--text-1)" }}>{m.userId}</span>
                  <span style={{ display: "flex", alignItems: "center", gap: 4,
                    padding: "3px 8px", borderRadius: 4, fontSize: 11, fontWeight: 600,
                    background: "var(--surface-3)", color: "var(--text-2)" }}>
                    {ROLE_ICONS[m.role]}{m.role}
                  </span>
                </div>
              ))}
            </div>
          )}

          {/* Pending invites */}
          {pendingInvites.length > 0 && (
            <div style={{ marginBottom: 20 }}>
              <p style={{ fontSize: 12, color: "var(--text-2)", marginBottom: 8, fontWeight: 600, letterSpacing: "0.05em", textTransform: "uppercase" }}>Pending Invites</p>
              {pendingInvites.map((inv, i) => (
                <div key={i} style={{
                  display: "flex", alignItems: "center", gap: 12,
                  padding: "9px 14px", borderRadius: 8, marginBottom: 6,
                  background: "rgba(245,158,11,0.07)", border: "1px solid rgba(245,158,11,0.2)",
                  fontSize: 13
                }}>
                  <span style={{ flex: 1, color: "var(--text-1)" }}>{inv.inviteeEmail}</span>
                  {!inv.emailSent && (
                    <span style={{ fontSize: 10, color: "var(--text-2)", fontStyle: "italic" }}>
                      ⚠ Email not sent
                    </span>
                  )}
                  <span style={{ fontSize: 11, color: "var(--amber)", fontWeight: 600 }}>{inv.role} · Pending</span>
                  {inv.inviteLink && !inv.emailSent && (
                    <button
                      onClick={async () => {
                        try { await navigator.clipboard.writeText(inv.inviteLink); } catch {}
                        toast.success("Copied!", "Invite link copied to clipboard.");
                      }}
                      style={{ background: "none", border: "none", cursor: "pointer", padding: 4,
                        color: "var(--blue)", display: "flex", alignItems: "center", fontSize: 11 }}
                      title="Copy invite link"
                    >
                      🔗
                    </button>
                  )}
                  <button
                    onClick={() => revokeInvite(inv.inviteToken)}
                    style={{ background: "none", border: "none", cursor: "pointer", padding: 4,
                      color: "var(--text-2)", display: "flex", alignItems: "center" }}
                    title="Revoke invite"
                  >
                    <X size={14} />
                  </button>
                </div>
              ))}
            </div>
          )}

          {/* Invite form */}
          <div style={{ borderTop: "1px solid var(--border)", paddingTop: 18 }}>
            <p style={{ fontSize: 12, color: "var(--text-2)", marginBottom: 10, fontWeight: 600, letterSpacing: "0.05em", textTransform: "uppercase" }}>Invite a New Member</p>
            <div style={{ display: "flex", gap: 10, alignItems: "center", flexWrap: "wrap" }}>
              <input
                id="team-invite-email"
                type="email"
                placeholder="colleague@company.com"
                value={inviteEmail}
                onChange={e => setInviteEmail(e.target.value)}
                style={{ flex: 1, minWidth: 200 }}
              />
              <select
                id="team-invite-role"
                value={inviteRole}
                onChange={e => setInviteRole(e.target.value)}
                style={{ padding: "9px 12px", borderRadius: 8, border: "1px solid var(--border)",
                  background: "var(--surface-2)", color: "var(--text-1)", fontSize: 13, cursor: "pointer" }}
              >
                <option value="VIEWER">Viewer</option>
                <option value="ENGINEER">Engineer</option>
                <option value="ADMIN">Admin</option>
              </select>
              <button
                id="team-invite-send"
                className="primary-btn"
                style={{ padding: "9px 18px", fontSize: 13, display: "flex", alignItems: "center", gap: 6 }}
                onClick={sendInvite}
                disabled={inviting}
              >
                {inviting ? <Loader2 size={13} className="spin" /> : <UserPlus size={13} />}
                {inviting ? "Sending…" : "Send Invite"}
              </button>
            </div>
          </div>
        </div>
      </div>
      {/* ── MFA Settings ─────────────────────────────── */}
      <MFASettingsPanel API={API} />

      {/* ── Support Access Consent (Module O.12) ────── */}
      <SupportConsentPanel API={API} />

      {/* ── Transfer Ownership ─────────────────────── */}
      <TransferOwnershipPanel API={API} members={members} />

      {/* ── Notification Channels ────────────────────── */}
      <NotificationChannels />

      {/* ── Governance Engine V2 (M.2 & M.3) ─────────── */}
      <GovernanceSettings />

      {/* ── Deep Integrity Scan (M.7) ─────────────── */}
      <DeepIntegrityScanPanel API={API} />

      {/* ── Emergency Response Center (M.9) ─────────── */}
      <EmergencyResponsePanel API={API} />

    </MainLayout>
  );
}

// ── Emergency Response Panel ──────────────────────────────────
function EmergencyResponsePanel({ API }) {
  const [triggering, setTriggering] = useState(false);
  const [selectedAction, setSelectedAction] = useState("");
  const [resourceId, setResourceId] = useState("");

  const triggerEmergencyAction = async () => {
    if (!selectedAction || !resourceId) {
      toast.error("Validation Error", "Please select an action and provide a resource ID.");
      return;
    }
    setTriggering(true);
    try {
      const token = localStorage.getItem("token");
      const res = await fetch(`${API}/emergency/action`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          Authorization: `Bearer ${token}`
        },
        body: JSON.stringify({ action: selectedAction, resourceId })
      });
      const data = await res.json();
      if (res.ok) {
        toast.success("Emergency Action Requested", "A formal approval request has been filed in the Approval Engine.");
        setSelectedAction("");
        setResourceId("");
      } else {
        toast.error("Action Failed", data.error || "Unknown error");
      }
    } catch (e) {
      toast.error("Network Error", "Could not trigger emergency action.");
    } finally {
      setTriggering(false);
    }
  };

  return (
    <div style={{ maxWidth: 720, marginTop: 24, paddingBottom: 60 }}>
      <div className="card" style={{ padding: 28, background: "rgba(239, 68, 68, 0.03)", border: "1px solid rgba(239, 68, 68, 0.3)" }}>
        <div style={{ display: "flex", alignItems: "center", gap: 10, marginBottom: 8 }}>
          <AlertTriangle size={18} style={{ color: "var(--red)" }} />
          <h2 style={{ fontSize: 16, fontWeight: 600, margin: 0, color: "var(--red)" }}>Danger Zone: Emergency Response</h2>
        </div>
        <p style={{ color: "var(--text-2)", fontSize: 13, marginBottom: 20, lineHeight: 1.6 }}>
          Trigger structural, high-impact emergency actions. All actions are strictly routed through the Universal Approval Engine and require multi-party sign-off.
        </p>

        <div style={{ display: "flex", flexDirection: "column", gap: 12 }}>
          <div style={{ display: "flex", gap: 12, flexWrap: "wrap" }}>
            <select 
              value={selectedAction} 
              onChange={e => setSelectedAction(e.target.value)}
              style={{ flex: 1, minWidth: 200, padding: "8px 12px", borderRadius: 6, border: "1px solid var(--border)", background: "var(--surface-2)", color: "var(--text-1)" }}
            >
              <option value="">-- Select Emergency Action --</option>
              <option value="DISABLE_IAM_KEY">Disable Exposed IAM Key</option>
              <option value="BLOCK_SECURITY_GROUP">Block Dangerous Security Group Rule</option>
              <option value="QUARANTINE_RESOURCE">Quarantine Resource</option>
              <option value="ROTATE_KMS_KEY">Rotate KMS Key</option>
            </select>
            
            <input 
              type="text" 
              placeholder="Target Resource ID (e.g. i-12345)"
              value={resourceId}
              onChange={e => setResourceId(e.target.value)}
              style={{ flex: 1, minWidth: 200, padding: "8px 12px", borderRadius: 6, border: "1px solid var(--border)", background: "var(--surface-2)", color: "var(--text-1)" }}
            />
          </div>
          
          <button 
            className="primary-btn"
            onClick={triggerEmergencyAction}
            disabled={triggering}
            style={{ alignSelf: "flex-start", background: "var(--red)", border: "1px solid var(--red)", padding: "8px 16px", fontSize: 13, display: "flex", alignItems: "center", gap: 6 }}
          >
            {triggering ? <Loader2 size={14} className="spin" /> : <AlertTriangle size={14} />}
            {triggering ? "Submitting..." : "Trigger Emergency Action"}
          </button>
        </div>
      </div>
    </div>
  );
}

// ── Transfer Ownership Panel ──────────────────────────────────
function TransferOwnershipPanel({ API, members }) {
  const [newOwnerEmail, setNewOwnerEmail] = useState("");
  const [password, setPassword]           = useState("");
  const [showConfirm, setShowConfirm]     = useState(false);
  const [transferring, setTransferring]   = useState(false);

  // Only show to TEAMOWNERs and SUPEROWNERs - check localStorage role
  const myEmail = localStorage.getItem("email") || "";
  const myRole  = members.find(m => m.userId === myEmail)?.role || "";
  const isOwner = myRole === "TEAMOWNER" || myRole === "SUPEROWNER";

  // Eligible new owners = current team members who are NOT self
  const eligible = members.filter(m => m.userId !== myEmail);

  const handleTransfer = async () => {
    if (!newOwnerEmail || !password) {
      toast.warning("Fields required", "Select a new owner and enter your password.");
      return;
    }
    setTransferring(true);
    try {
      const token = localStorage.getItem("token");
      const res   = await fetch(`${API}/transfer-ownership`, {
        method:  "POST",
        headers: { "Content-Type": "application/json", Authorization: `Bearer ${token}` },
        body:    JSON.stringify({ newOwnerEmail, password }),
      });
      const data = await res.json();
      if (res.ok) {
        toast.success("Ownership transferred", data.message);
        setShowConfirm(false);
        setPassword("");
        setNewOwnerEmail("");
      } else {
        toast.error("Transfer failed", data.message || "Could not complete the transfer.");
      }
    } catch {
      toast.error("Transfer failed", "Network error. Please try again.");
    } finally {
      setTransferring(false);
    }
  };

  if (!isOwner) return null; // only visible to TEAMOWNER

  return (
    <div style={{ maxWidth: 720, marginTop: 24 }}>
      <div className="card" style={{
        padding: 28,
        border: "1px solid rgba(239,68,68,0.25)",
        background: "rgba(239,68,68,0.04)"
      }}>
        <div style={{ display: "flex", alignItems: "center", gap: 10, marginBottom: 8 }}>
          <ArrowLeftRight size={18} style={{ color: "var(--red)" }} />
          <h2 style={{ fontSize: 16, fontWeight: 600, margin: 0, color: "var(--red)" }}>
            Transfer Ownership
          </h2>
        </div>
        <p style={{ color: "var(--text-2)", fontSize: 13, marginBottom: 20, lineHeight: 1.6 }}>
          Transfer full ownership of this workspace to another team member. You will be demoted to <strong>ADMIN</strong> and cannot undo this without the new owner's consent. This action is logged to the immutable audit trail.
        </p>

        {!showConfirm ? (
          <div style={{ display: "flex", gap: 10, alignItems: "center", flexWrap: "wrap" }}>
            <select
              id="transfer-owner-select"
              value={newOwnerEmail}
              onChange={e => setNewOwnerEmail(e.target.value)}
              style={{ flex: 1, minWidth: 200, padding: "9px 12px", borderRadius: 8,
                border: "1px solid var(--border)", background: "var(--surface-2)",
                color: newOwnerEmail ? "var(--text-1)" : "var(--text-2)", fontSize: 13, cursor: "pointer" }}
            >
              <option value="">Select new owner…</option>
              {eligible.map((m, i) => (
                <option key={i} value={m.userId}>{m.userId} ({m.role})</option>
              ))}
            </select>
            <button
              id="transfer-owner-confirm-btn"
              onClick={() => { if (!newOwnerEmail) { toast.warning("Select a member", "Choose the new owner first."); return; } setShowConfirm(true); }}
              style={{ padding: "9px 18px", fontSize: 13, borderRadius: 8, border: "1px solid var(--red)",
                background: "transparent", color: "var(--red)", cursor: "pointer",
                display: "flex", alignItems: "center", gap: 6, fontWeight: 600 }}
            >
              <ArrowLeftRight size={13} /> Transfer…
            </button>
          </div>
        ) : (
          <div style={{ display: "flex", flexDirection: "column", gap: 12 }}>
            <div style={{ padding: "12px 16px", borderRadius: 8, background: "rgba(239,68,68,0.08)",
              border: "1px solid rgba(239,68,68,0.3)", fontSize: 13, color: "var(--text-1)" }}>
              You are about to transfer ownership to <strong>{newOwnerEmail}</strong>.<br />
              Enter your password to confirm.
            </div>
            <div style={{ display: "flex", gap: 10, alignItems: "center", flexWrap: "wrap" }}>
              <div style={{ position: "relative", flex: 1, minWidth: 200 }}>
                <Lock size={13} style={{ position: "absolute", left: 12, top: "50%",
                  transform: "translateY(-50%)", color: "var(--text-2)", pointerEvents: "none" }} />
                <input
                  id="transfer-owner-password"
                  type="password"
                  placeholder="Your current password"
                  value={password}
                  onChange={e => setPassword(e.target.value)}
                  style={{ paddingLeft: 34 }}
                />
              </div>
              <button
                id="transfer-owner-execute-btn"
                onClick={handleTransfer}
                disabled={transferring}
                style={{ padding: "9px 18px", fontSize: 13, borderRadius: 8,
                  background: "var(--red)", color: "#fff", border: "none", cursor: "pointer",
                  display: "flex", alignItems: "center", gap: 6, fontWeight: 600,
                  opacity: transferring ? 0.7 : 1 }}
              >
                {transferring ? <Loader2 size={13} className="spin" /> : <ArrowLeftRight size={13} />}
                {transferring ? "Transferring…" : "Confirm Transfer"}
              </button>
              <button
                onClick={() => { setShowConfirm(false); setPassword(""); }}
                style={{ padding: "9px 14px", fontSize: 13, borderRadius: 8,
                  background: "var(--surface-2)", color: "var(--text-2)", border: "1px solid var(--border)",
                  cursor: "pointer" }}
              >
                Cancel
              </button>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}

// ── MFA Settings Panel ────────────────────────────────────────
function MFASettingsPanel({ API }) {
  const [mfaEnabled, setMfaEnabled] = useState(false);
  const [showMfaModal, setShowMfaModal] = useState(false);
  const [mfaUri, setMfaUri] = useState("");
  const [mfaSecret, setMfaSecret] = useState("");
  const [mfaCode, setMfaCode] = useState("");
  const [loading, setLoading] = useState(false);

  // Load MFA status from local user data
  useEffect(() => {
    const user = JSON.parse(localStorage.getItem("cg_user") || "{}");
    setMfaEnabled(user.mfaEnabled === true);
  }, []);

  const handleSetupMFA = async () => {
    setLoading(true);
    try {
      const token = localStorage.getItem("token");
      const res = await fetch(`${API}/mfa-setup`, {
        method: "POST",
        headers: { "Content-Type": "application/json", Authorization: `Bearer ${token}` }
      });
      const data = await res.json();
      if (res.ok) {
        setMfaUri(data.uri);
        setMfaSecret(data.secret);
        setShowMfaModal(true);
      } else {
        toast.error("MFA Setup Failed", data.message);
      }
    } catch {
      toast.error("MFA Setup Failed", "Network error. Please try again.");
    } finally {
      setLoading(false);
    }
  };

  const handleDisableMFA = async () => {
    setLoading(true);
    try {
      const token = localStorage.getItem("token");
      const res = await fetch(`${API}/mfa-disable`, {
        method: "POST",
        headers: { "Content-Type": "application/json", Authorization: `Bearer ${token}` }
      });
      const data = await res.json();
      if (res.ok) {
        toast.success("MFA Disabled", "Two-factor authentication has been disabled.");
        setMfaEnabled(false);
        const user = JSON.parse(localStorage.getItem("cg_user") || "{}");
        user.mfaEnabled = false;
        localStorage.setItem("cg_user", JSON.stringify(user));
      } else {
        toast.error("Failed to disable MFA", data.message);
      }
    } catch {
      toast.error("Failed to disable MFA", "Network error. Please try again.");
    } finally {
      setLoading(false);
    }
  };

  const handleVerifyMFA = async () => {
    if (!mfaCode || mfaCode.length < 6) {
      toast.warning("Code required", "Enter the 6-digit code.");
      return;
    }
    setLoading(true);
    try {
      const token = localStorage.getItem("token");
      const res = await fetch(`${API}/mfa-verify`, {
        method: "POST",
        headers: { "Content-Type": "application/json", Authorization: `Bearer ${token}` },
        body: JSON.stringify({ code: mfaCode })
      });
      const data = await res.json();
      if (res.ok) {
        toast.success("MFA Enabled", "Two-factor authentication is now active.");
        setMfaEnabled(true);
        setShowMfaModal(false);
        
        // Update local storage so it remembers
        const user = JSON.parse(localStorage.getItem("cg_user") || "{}");
        user.mfaEnabled = true;
        localStorage.setItem("cg_user", JSON.stringify(user));
      } else {
        toast.error("Invalid Code", data.message || "Please check your authenticator app.");
      }
    } catch {
      toast.error("Verification Failed", "Network error. Please try again.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div style={{ maxWidth: 720, marginTop: 24 }}>
      <div className="card" style={{ padding: 28 }}>
        <div style={{ display: "flex", alignItems: "center", gap: 10, marginBottom: 8 }}>
          <Key size={18} style={{ color: "var(--blue)" }} />
          <h2 style={{ fontSize: 16, fontWeight: 600, margin: 0 }}>Two-Factor Authentication (MFA)</h2>
        </div>
        <p style={{ color: "var(--text-2)", fontSize: 13, marginBottom: 20, lineHeight: 1.6 }}>
          Add an extra layer of security to your account. Once enabled, you'll be required to enter a 6-digit code from your authenticator app (like Google Authenticator or Authy) when signing in.
        </p>

        <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", 
                      padding: "16px", borderRadius: 8, background: "var(--surface-2)", border: "1px solid var(--border)" }}>
          <div style={{ display: "flex", alignItems: "center", gap: 10 }}>
            <div style={{ width: 10, height: 10, borderRadius: "50%", background: mfaEnabled ? "var(--green)" : "var(--text-2)" }} />
            <span style={{ fontSize: 14, fontWeight: 600, color: "var(--text-1)" }}>
              {mfaEnabled ? "MFA is Active" : "MFA is Disabled"}
            </span>
          </div>
          
          {!mfaEnabled ? (
            <button
              className="primary-btn"
              style={{ padding: "8px 16px", fontSize: 13 }}
              onClick={handleSetupMFA}
              disabled={loading}
            >
              {loading ? <Loader2 size={14} className="spin" /> : "Enable MFA"}
            </button>
          ) : (
            <button
              className="ghost-btn"
              style={{ padding: "8px 16px", fontSize: 13, border: "1px solid var(--red)", color: "var(--red)" }}
              onClick={handleDisableMFA}
              disabled={loading}
            >
              {loading ? <Loader2 size={14} className="spin" /> : "Disable MFA"}
            </button>
          )}
        </div>
      </div>

      {/* MFA Setup Modal */}
      {showMfaModal && (
        <div className="confirm-modal-overlay">
          <div className="confirm-modal-card" style={{ maxWidth: 400 }}>
            <div className="modal-header">
              <Key size={22} style={{ color: "var(--blue)", flexShrink: 0 }} />
              <h3 className="modal-title">Setup Authenticator</h3>
            </div>
            
            <div className="modal-body" style={{ textAlign: "center" }}>
              <p style={{ marginBottom: 20 }}>
                Scan this QR code with your authenticator app.
              </p>
              
              <div style={{ background: "white", padding: 16, borderRadius: 8, display: "inline-block", marginBottom: 20 }}>
                {mfaUri && <QRCodeSVG value={mfaUri} size={180} />}
              </div>
              
              <p style={{ fontSize: 12, color: "var(--text-2)", marginBottom: 20 }}>
                Secret key (if you can't scan):<br/>
                <strong style={{ letterSpacing: "1px", color: "var(--text-1)" }}>{mfaSecret}</strong>
              </p>

              <div className="field" style={{ textAlign: "left", marginBottom: 0 }}>
                <label>Enter 6-digit code</label>
                <input
                  type="text"
                  placeholder="000000"
                  value={mfaCode}
                  onChange={e => setMfaCode(e.target.value)}
                  disabled={loading}
                  maxLength={6}
                  style={{ letterSpacing: "4px", fontSize: "1.2rem", textAlign: "center" }}
                />
              </div>
            </div>

            <div className="modal-footer">
              <button
                className="ghost-btn"
                onClick={() => { setShowMfaModal(false); setMfaCode(""); }}
                disabled={loading}
              >
                Cancel
              </button>
              <button
                className="primary-btn"
                onClick={handleVerifyMFA}
                disabled={loading || mfaCode.length < 6}
              >
                {loading ? <><Loader2 size={14} className="spin" /> Verifying…</> : "Verify & Enable"}
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

// ── AWS Connections Panel ────────────────────────────────────
function AwsConnectionsPanel({ API }) {
  const [connections, setConnections] = useState([]);
  const [loading, setLoading]         = useState(true);
  const [connecting, setConnecting]   = useState(false);
  const [newRoleArn, setNewRoleArn]   = useState("");
  const [showGuide, setShowGuide]     = useState(false);

  const user = JSON.parse(localStorage.getItem("cg_user") || "{}");
  const tenantId = user.tenantId || "8650a5b9-ff8b-4df4-b4a1-e664efbf3e4a";
  const externalId = `cg-ext-${tenantId.slice(0, 8)}`;

  const iamTrustPolicySnippet = JSON.stringify({
    Version: "2012-10-17",
    Statement: [
      {
        Effect: "Allow",
        Principal: { AWS: `arn:aws:iam::${DEFAULT_ACCOUNT_ID}:root` },
        Action: "sts:AssumeRole",
        Condition: {
          StringEquals: { "sts:ExternalId": externalId }
        }
      }
    ]
  }, null, 2);

  useEffect(() => {
    const fetchConnections = async () => {
      try {
        const token = localStorage.getItem("token");
        if (!token) return;
        const res = await fetch(`${API}/connections`, {
          headers: { Authorization: `Bearer ${token}` }
        });
        const data = await res.json();
        if (res.ok) {
          setConnections(data.connections || []);
        }
      } catch (err) {
        console.error("Failed to fetch AWS connections", err);
      } finally {
        setLoading(false);
      }
    };
    fetchConnections();
  }, [API]);

  const connectAccount = async () => {
    if (!newRoleArn.trim()) {
      toast.warning("ARN Required", "Please enter a valid IAM Role ARN.");
      return;
    }
    setConnecting(true);
    try {
      const token = localStorage.getItem("token");
      const res = await fetch(`${API}/connections`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          Authorization: `Bearer ${token}`
        },
        body: JSON.stringify({ roleArn: newRoleArn.trim(), externalId })
      });
      const data = await res.json();
      
      if (res.ok) {
        toast.success("Account Connected", data.message || "AWS account successfully verified and linked.");
        setConnections(prev => [...prev, data.connection]);
        setNewRoleArn("");
      } else {
        // Handle 400 STS errors and 429 Quota Exceeded gracefully
        if (res.status === 429) {
          toast.error("Quota Exceeded", data.message || "Connection limit reached for your plan.");
        } else {
          toast.error("Connection Failed", data.message || data.error || "Could not validate IAM Role.");
        }
      }
    } catch (err) {
      toast.error("Connection Error", "Network error. Please try again.");
    } finally {
      setConnecting(false);
    }
  };

  const removeConnection = async (accountId) => {
    try {
      const token = localStorage.getItem("token");
      const res = await fetch(`${API}/connections/${accountId}`, {
        method: "DELETE",
        headers: { Authorization: `Bearer ${token}` }
      });
      const data = await res.json();
      if (res.ok) {
        toast.success("Connection Removed", data.message || "AWS account unlinked.");
        setConnections(prev => prev.filter(c => c.accountId !== accountId));
      } else {
        toast.error("Remove Failed", data.message || "Could not remove connection.");
      }
    } catch (err) {
      toast.error("Remove Error", "Network error. Please try again.");
    }
  };

  return (
    <div style={{ maxWidth: 720, marginTop: 32 }}>
      <div className="card" style={{ padding: 28 }}>
        <div style={{ display: "flex", alignItems: "center", gap: 10, marginBottom: 20 }}>
          <Cloud size={18} style={{ color: "var(--blue)" }} />
          <h2 style={{ fontSize: 16, fontWeight: 600, margin: 0 }}>AWS Connections</h2>
          <span style={{ marginLeft: "auto", fontSize: 12, color: "var(--text-2)" }}>
            {connections.length} account{connections.length !== 1 ? "s" : ""}
          </span>
        </div>

        {/* ── External ID & IAM Trust Policy Setup Guide ─────────────── */}
        <div style={{ background: "var(--surface-2)", padding: 16, borderRadius: 8, marginBottom: 20, border: "1px solid var(--border)" }}>
          <div style={{ display: "flex", gap: 10, flexWrap: "wrap", marginBottom: 14 }}>
            <span style={{ fontSize: 11, fontWeight: 700, padding: "3px 10px", borderRadius: 12, background: "rgba(16, 185, 129, 0.15)", color: "#10b981", border: "1px solid rgba(16, 185, 129, 0.3)" }}>
              🔒 KMS ENVELOPE: MANAGED
            </span>
            <span style={{ fontSize: 11, fontWeight: 700, padding: "3px 10px", borderRadius: 12, background: "rgba(59, 130, 246, 0.15)", color: "#3b82f6", border: "1px solid rgba(59, 130, 246, 0.3)" }}>
              🛡️ TENANT ISOLATION: ACTIVE
            </span>
            <span style={{ fontSize: 11, fontWeight: 700, padding: "3px 10px", borderRadius: 12, background: "rgba(139, 92, 246, 0.15)", color: "#8b5cf6", border: "1px solid rgba(139, 92, 246, 0.3)" }}>
              🔑 ACCOUNT: {DEFAULT_ACCOUNT_ID}
            </span>
            <span style={{ fontSize: 11, fontWeight: 700, padding: "3px 10px", borderRadius: 12, background: "rgba(245, 158, 11, 0.15)", color: "#f59e0b", border: "1px solid rgba(245, 158, 11, 0.3)" }}>
              ⚡ QUOTA: SUPEROWNER BYPASS (ENTERPRISE)
            </span>
          </div>
          <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", marginBottom: showGuide ? 12 : 0 }}>
            <div>
              <span style={{ fontSize: 12, fontWeight: 700, color: "var(--text-1)", textTransform: "uppercase", letterSpacing: "0.05em" }}>Tenant External ID: </span>
              <code style={{ fontSize: 13, color: "var(--blue)", background: "var(--surface-3)", padding: "2px 8px", borderRadius: 4, marginLeft: 6 }}>{externalId}</code>
            </div>
            <button
              onClick={() => setShowGuide(!showGuide)}
              style={{ background: "none", border: "none", color: "var(--blue)", fontSize: 12, fontWeight: 600, cursor: "pointer", textDecoration: "underline" }}
            >
              {showGuide ? "Hide IAM Setup Guide" : "View IAM Setup Guide & CFN Template"}
            </button>
          </div>

          {showGuide && (
            <div style={{ borderTop: "1px solid var(--border)", paddingTop: 12, fontSize: 12, color: "var(--text-2)" }}>
              <p style={{ margin: "0 0 8px 0", color: "var(--text-1)", fontWeight: 600 }}>Step-by-step IAM Role Configuration:</p>
              <ol style={{ margin: "0 0 12px 18px", padding: 0, display: "flex", flexDirection: "column", gap: 4 }}>
                <li>Create an AWS IAM Role in your customer AWS account (e.g., <code>CloudGuardianCustomerRole</code>).</li>
                <li>Attach the required read-only monitoring policy (<code>cloudwatch:GetMetricData</code>, <code>ec2:Describe*</code>, <code>ce:GetCostAndUsage</code>).</li>
                <li>Set the Trust Relationship policy to require the exact <code>sts:ExternalId</code> above:</li>
              </ol>
              <pre style={{ background: "var(--surface-3)", padding: 12, borderRadius: 6, fontSize: 11, overflowX: "auto", color: "var(--text-1)", margin: 0 }}>
                {iamTrustPolicySnippet}
              </pre>
            </div>
          )}
        </div>

        {loading ? (
          <div style={{ display: "flex", justifyContent: "center", padding: 20 }}>
            <Loader2 size={20} className="spin" style={{ color: "var(--text-2)" }} />
          </div>
        ) : connections.length === 0 ? (
          <div style={{ background: "var(--surface-2)", padding: 24, borderRadius: 8, textAlign: "center", marginBottom: 20 }}>
            <Plug size={24} style={{ color: "var(--text-2)", marginBottom: 8, opacity: 0.5 }} />
            <p style={{ color: "var(--text-1)", fontSize: 14, fontWeight: 500, marginBottom: 4 }}>No AWS Accounts Connected</p>
            <p style={{ color: "var(--text-2)", fontSize: 13 }}>Connect an AWS account by providing an IAM Role ARN with the correct Trust Policy.</p>
          </div>
        ) : (
          <div style={{ display: "flex", flexDirection: "column", gap: 8, marginBottom: 20 }}>
            {connections.map((c, i) => (
              <div key={i} style={{
                display: "flex", alignItems: "center", gap: 12,
                padding: "10px 14px", borderRadius: 8,
                background: "var(--surface-2)", fontSize: 13
              }}>
                <div style={{ width: 30, height: 30, borderRadius: "50%", background: "var(--surface-3)",
                  display: "flex", alignItems: "center", justifyContent: "center",
                  fontSize: 14, fontWeight: 700, color: "var(--text-1)" }}>
                  <Cloud size={16} />
                </div>
                <div style={{ flex: 1, display: "flex", flexDirection: "column", gap: 2 }}>
                  <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
                    <span style={{ color: "var(--text-1)", fontWeight: 600 }}>{c.accountId}</span>
                    <span style={{
                      padding: "2px 8px", borderRadius: 10, fontSize: 10, fontWeight: 700, letterSpacing: "0.04em",
                      background: (c.status || "CONNECTED") === "CONNECTED" ? "rgba(34,197,94,0.15)" : "rgba(239,68,68,0.15)",
                      color: (c.status || "CONNECTED") === "CONNECTED" ? "var(--green)" : "var(--red)",
                      textTransform: "uppercase"
                    }}>
                      {c.status || "CONNECTED"}
                    </span>
                  </div>
                  <span style={{ color: "var(--text-2)", fontSize: 11, fontFamily: "monospace" }}>{c.roleArn}</span>
                </div>
                <button
                  onClick={() => removeConnection(c.accountId)}
                  style={{ background: "none", border: "none", cursor: "pointer", padding: 6,
                    color: "var(--red)", display: "flex", alignItems: "center", borderRadius: 4 }}
                  title="Remove Connection"
                  onMouseEnter={e => e.currentTarget.style.background = "rgba(239,68,68,0.1)"}
                  onMouseLeave={e => e.currentTarget.style.background = "none"}
                >
                  <Trash2 size={16} />
                </button>
              </div>
            ))}
          </div>
        )}

        {/* Add Connection Form */}
        <div style={{ borderTop: "1px solid var(--border)", paddingTop: 18 }}>
          <p style={{ fontSize: 12, color: "var(--text-2)", marginBottom: 10, fontWeight: 600, letterSpacing: "0.05em", textTransform: "uppercase" }}>
            Add New Connection
          </p>
          <div style={{ display: "flex", gap: 10, alignItems: "center", flexWrap: "wrap" }}>
            <input
              type="text"
              placeholder="arn:aws:iam::123456789012:role/nexus-lambda-role"
              value={newRoleArn}
              onChange={e => setNewRoleArn(e.target.value)}
              style={{ flex: 1, minWidth: 200, fontFamily: "monospace" }}
            />
            <button
              className="primary-btn"
              style={{ padding: "9px 18px", fontSize: 13, display: "flex", alignItems: "center", gap: 6 }}
              onClick={connectAccount}
              disabled={connecting}
            >
              {connecting ? <Loader2 size={13} className="spin" /> : <Plus size={13} />}
              {connecting ? "Connecting…" : "Connect"}
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}

// ── Deep Integrity Scan Panel ──────────────────────────────────
function DeepIntegrityScanPanel({ API }) {
  const [scanStatus, setScanStatus] = useState(null); // null, QUEUED, RUNNING, COMPLETE, FAILED
  const [progress, setProgress] = useState(0);
  const [findingsCount, setFindingsCount] = useState(0);
  const [jobId, setJobId] = useState(null);
  const [triggering, setTriggering] = useState(false);
  const [cooldownMinutes, setCooldownMinutes] = useState(0);

  useEffect(() => {
    let interval;
    if (jobId && (scanStatus === "QUEUED" || scanStatus === "RUNNING")) {
      interval = setInterval(async () => {
        try {
          const token = localStorage.getItem("token");
          const res = await fetch(`${API}/security/scan/${jobId}`, {
            headers: { Authorization: `Bearer ${token}` }
          });
          if (res.ok) {
            const data = await res.json();
            setScanStatus(data.status);
            setProgress(data.progress);
            setFindingsCount(data.findingsCount);
          }
        } catch (e) {
          console.error("Failed to poll scan status", e);
        }
      }, 3000);
    }
    return () => clearInterval(interval);
  }, [jobId, scanStatus, API]);

  const triggerScan = async () => {
    setTriggering(true);
    try {
      const token = localStorage.getItem("token");
      const res = await fetch(`${API}/security/scan`, {
        method: "POST",
        headers: { Authorization: `Bearer ${token}` }
      });
      const data = await res.json();
      if (res.ok) {
        setJobId(data.jobId);
        setScanStatus("QUEUED");
        setProgress(0);
        setCooldownMinutes(0);
        toast.success("Scan Queued", "Deep Integrity Scan has been initiated.");
      } else if (res.status === 429) {
        const mins = Math.max(1, Math.ceil((data.retryAfter || 3600) / 60));
        setCooldownMinutes(mins);
        toast.warning("Rate Limited", `Next scan available in ${mins} min.`);
      } else {
        toast.error("Failed to start scan", data.message || data.error || "Unknown error");
      }
    } catch (e) {
      toast.error("Network Error", "Could not trigger scan.");
    } finally {
      setTriggering(false);
    }
  };

  const isScanning = scanStatus === "QUEUED" || scanStatus === "RUNNING";

  return (
    <div style={{ maxWidth: 720, marginTop: 24 }}>
      <div className="card" style={{ padding: 28, background: "var(--surface-1)", border: "1px solid var(--border)" }}>
        <div style={{ display: "flex", alignItems: "center", gap: 10, marginBottom: 8 }}>
          <ShieldCheck size={18} style={{ color: "var(--blue)" }} />
          <h2 style={{ fontSize: 16, fontWeight: 600, margin: 0, color: "var(--text-1)" }}>Deep Integrity Scan</h2>
        </div>
        <p style={{ color: "var(--text-2)", fontSize: 13, marginBottom: 20, lineHeight: 1.6 }}>
          Run a comprehensive, on-demand ML-powered integrity check across IAM, network, storage, and secrets.
        </p>

        <div style={{ padding: 20, background: "var(--surface-2)", borderRadius: 8, border: "1px solid var(--border)" }}>
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: 16 }}>
            <div>
              <p style={{ fontSize: 13, color: "var(--text-1)", fontWeight: 600, margin: "0 0 4px 0" }}>
                Status: {scanStatus || "Idle"}
              </p>
              {scanStatus === "COMPLETE" && (
                <p style={{ fontSize: 12, color: findingsCount > 0 ? "var(--red)" : "var(--green)", margin: 0 }}>
                  Findings: {findingsCount}
                </p>
              )}
              {cooldownMinutes > 0 && (
                <p style={{ fontSize: 12, color: "var(--yellow)", margin: "4px 0 0 0" }}>
                  Next scan available in {cooldownMinutes} min
                </p>
              )}
            </div>
            
            <button 
              className="primary-btn"
              onClick={triggerScan}
              disabled={triggering || isScanning}
              style={{ padding: "8px 16px", fontSize: 13, display: "flex", alignItems: "center", gap: 6 }}
            >
              {(triggering || isScanning) ? <Loader2 size={14} className="spin" /> : <ShieldCheck size={14} />}
              {(triggering || isScanning) ? "Scanning..." : "Run Full Scan Now"}
            </button>
          </div>

          {isScanning && (
            <div style={{ marginTop: 20 }}>
              <div style={{ display: "flex", justifyContent: "space-between", fontSize: 12, color: "var(--text-2)", marginBottom: 6 }}>
                <span>Progress</span>
                <span>{progress}%</span>
              </div>
              <div style={{ width: "100%", height: 8, background: "var(--surface-3)", borderRadius: 4, overflow: "hidden" }}>
                <div style={{ width: `${progress}%`, height: "100%", background: "var(--blue)", transition: "width 0.5s ease" }} />
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}

// ── Support Access Consent (Module O.12) ─────────────────────────────────────
function SupportConsentPanel({ API }) {
  const [granted, setGranted] = useState(false);
  const [expiresAt, setExpiresAt] = useState("");
  const [grantedBy, setGrantedBy] = useState("");
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    const loadConsent = async () => {
      try {
        const token = localStorage.getItem("token");
        if (!token) return;
        const res = await fetch(`${API}/settings/support-access`, {
          headers: { "Content-Type": "application/json", Authorization: `Bearer ${token}` },
        });
        if (!res.ok) return;
        const raw = await res.json();
        const data = typeof raw.body === "string" ? JSON.parse(raw.body) : raw.body || raw;
        setGranted(Boolean(data?.supportAccessGranted));
        setExpiresAt(data?.supportAccessExpiresAt || "");
        setGrantedBy(data?.supportAccessGrantedBy || "");
      } catch (_) {
        // ignore
      } finally {
        setLoading(false);
      }
    };
    loadConsent();
  }, [API]);

  const toggleConsent = async (nextState) => {
    setSaving(true);
    try {
      const token = localStorage.getItem("token");
      const res = await fetch(`${API}/settings/support-access`, {
        method: "POST",
        headers: { "Content-Type": "application/json", Authorization: `Bearer ${token}` },
        body: JSON.stringify({ granted: nextState }),
      });
      const raw = await res.json();
      const data = typeof raw.body === "string" ? JSON.parse(raw.body) : raw.body || raw;
      if (!res.ok) {
        toast.error("Consent Update Failed", data.message || "Admin role required.");
        return;
      }
      setGranted(Boolean(data.supportAccessGranted));
      setExpiresAt(data.supportAccessExpiresAt || "");
      setGrantedBy(data.supportAccessGrantedBy || "");
      toast.success(
        nextState ? "Support Access Granted (24h)" : "Support Access Revoked",
        data.message || "Tenant consent updated."
      );
    } catch (_) {
      toast.error("Network Error", "Could not update support access consent.");
    } finally {
      setSaving(false);
    }
  };

  return (
    <div style={{ maxWidth: 720, marginTop: 24 }}>
      <div className="card" style={{ padding: 28, background: "var(--surface-1)", border: "1px solid var(--border)" }}>
        <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", gap: 12, marginBottom: 8 }}>
          <div style={{ display: "flex", alignItems: "center", gap: 10 }}>
            <Eye size={18} style={{ color: "var(--amber)" }} />
            <h2 style={{ fontSize: 16, fontWeight: 600, margin: 0, color: "var(--text-1)" }}>
              SaaS Support Access Consent (24h Zero-Knowledge Window)
            </h2>
          </div>
          <span
            className="badge"
            style={{
              background: granted ? "rgba(16, 185, 129, 0.16)" : "rgba(100, 116, 139, 0.18)",
              color: granted ? "#10b981" : "var(--muted)",
              fontSize: 11,
              fontWeight: 700,
              padding: "3px 10px",
              borderRadius: 12,
            }}
          >
            {loading ? "Checking..." : granted ? "GRANTED (24H)" : "LOCKED"}
          </span>
        </div>
        <p style={{ color: "var(--text-2)", fontSize: 13, marginBottom: 16, lineHeight: 1.6 }}>
          Grant time-bounded (24-hour) masked read-only troubleshooting access to SaaS Support engineers. All AWS Account IDs and IAM Role ARNs stay redacted during impersonation, and every action is audited.
        </p>

        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: 12, padding: 16, background: "var(--surface-2)", borderRadius: 8, border: "1px solid var(--border)" }}>
          <div style={{ fontSize: 12, color: "var(--muted)" }}>
            {granted ? (
              <>
                <div><strong style={{ color: "var(--text)" }}>Expires:</strong> {expiresAt ? new Date(expiresAt).toLocaleString() : "24h"}</div>
                {grantedBy && <div><strong style={{ color: "var(--text)" }}>Authorized by:</strong> {grantedBy}</div>}
              </>
            ) : (
              <span>Support engineers cannot impersonate your workspace while locked.</span>
            )}
          </div>
          <button
            type="button"
            disabled={saving || loading}
            onClick={() => toggleConsent(!granted)}
            style={{
              padding: "8px 16px",
              borderRadius: 8,
              border: `1px solid ${granted ? "rgba(239, 68, 68, 0.4)" : "rgba(16, 185, 129, 0.4)"}`,
              background: granted ? "rgba(239, 68, 68, 0.14)" : "rgba(16, 185, 129, 0.14)",
              color: granted ? "#f87171" : "#34d399",
              fontWeight: 700,
              fontSize: 13,
              cursor: "pointer",
            }}
          >
            {saving ? "Updating..." : granted ? "Revoke Support Access" : "Grant Support Access (24h)"}
          </button>
        </div>
      </div>
    </div>
  );
}

export default Settings;
