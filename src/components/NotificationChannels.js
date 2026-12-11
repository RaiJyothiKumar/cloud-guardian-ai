import React, { useState, useEffect } from "react";
import { toast } from "./Toast";
import { Loader2, Bell, Plus, Trash2, Webhook, MessageSquare, Mail } from "lucide-react";

const API = "https://zbh7jvxzl8.execute-api.us-east-1.amazonaws.com/prod";

function NotificationChannels() {
  const [channels, setChannels] = useState([]);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  
  const [showAdd, setShowAdd] = useState(false);
  const [newType, setNewType] = useState("WEBHOOK");
  const [newUrl, setNewUrl] = useState("");
  const [newFilter, setNewFilter] = useState(["CRITICAL", "HIGH"]);

  // M.6 Notification Preferences via Governance Policy
  const [globalPrefs, setGlobalPrefs] = useState({
    digestMode: "IMMEDIATE",
    includeLowRisk: false
  });
  const [savingPrefs, setSavingPrefs] = useState(false);

  useEffect(() => {
    loadChannels();
    loadGlobalPrefs();
  }, []);

  const loadGlobalPrefs = async () => {
    try {
      const token = localStorage.getItem("token");
      const res = await fetch(`${API}/governance/history?service=_notifications`, {
        headers: { Authorization: `Bearer ${token}` }
      });
      // Wait, we should just fetch the policy from /governance! 
      // /governance returns an array of all policies.
      const resGov = await fetch(`${API}/governance`, {
        headers: { Authorization: `Bearer ${token}` }
      });
      if (resGov.ok) {
        const data = await resGov.json();
        const notifPolicy = data.policies.find(p => p.service === "_notifications");
        if (notifPolicy && notifPolicy.preferences) {
          setGlobalPrefs(notifPolicy.preferences);
        }
      }
    } catch (e) {
      console.error("Error loading notification preferences", e);
    }
  };

  const saveGlobalPrefs = async (newPrefs) => {
    setSavingPrefs(true);
    try {
      const token = localStorage.getItem("token");
      const res = await fetch(`${API}/governance`, {
        method: "POST",
        headers: { "Content-Type": "application/json", Authorization: `Bearer ${token}` },
        body: JSON.stringify({
          service: "_notifications",
          preferences: newPrefs,
          reason: "Updated global notification preferences"
        })
      });
      if (res.ok) {
        setGlobalPrefs(newPrefs);
        toast.success("Preferences Saved", "Global notification settings updated.");
      } else {
        toast.error("Failed to save", "Could not update preferences.");
      }
    } catch (e) {
      toast.error("Network Error", "Could not save preferences.");
    } finally {
      setSavingPrefs(false);
    }
  };

  const loadChannels = async () => {
    setLoading(true);
    try {
      const token = localStorage.getItem("token");
      const res = await fetch(`${API}/notifications`, {
        headers: { Authorization: `Bearer ${token}` }
      });
      if (res.ok) {
        const data = await res.json();
        const parsed = typeof data.body === "string" ? JSON.parse(data.body) : data.body || data;
        setChannels(Array.isArray(parsed) ? parsed : []);
      }
    } catch (e) {
      console.error(e);
    } finally {
      setLoading(false);
    }
  };

  const handleAdd = async () => {
    if (!newUrl) {
      toast.warning("Missing input", "Please provide a valid URL or Email.");
      return;
    }
    setSaving(true);
    try {
      const token = localStorage.getItem("token");
      const configObj = newType === "EMAIL" ? { email: newUrl } : { webhookUrl: newUrl };
      
      const payload = {
        type: newType,
        config: configObj,
        severityFilter: newFilter,
        digestMode: "IMMEDIATE",
        enabled: true
      };

      const res = await fetch(`${API}/notifications`, {
        method: "POST",
        headers: { "Content-Type": "application/json", Authorization: `Bearer ${token}` },
        body: JSON.stringify(payload)
      });
      
      if (res.ok) {
        toast.success("Channel Added", "Notification channel successfully created.");
        setShowAdd(false);
        setNewUrl("");
        loadChannels();
      } else {
        const data = await res.json();
        toast.error("Failed to add", data.message || "Error adding channel");
      }
    } catch (e) {
      toast.error("Network Error", "Could not add channel");
    } finally {
      setSaving(false);
    }
  };

  const handleDelete = async (channelId) => {
    if (!window.confirm("Are you sure you want to delete this channel?")) return;
    try {
      const token = localStorage.getItem("token");
      const res = await fetch(`${API}/notifications?channelId=${channelId}`, {
        method: "DELETE",
        headers: { Authorization: `Bearer ${token}` }
      });
      if (res.ok) {
        toast.success("Channel Deleted", "Notification channel removed.");
        setChannels(prev => prev.filter(c => c.channelId !== channelId));
      } else {
        toast.error("Delete Failed", "Could not delete channel");
      }
    } catch (e) {
      toast.error("Network Error", "Could not delete channel");
    }
  };

  const getIcon = (type) => {
    if (type === "SLACK") return <MessageSquare size={16} />;
    if (type === "EMAIL") return <Mail size={16} />;
    return <Webhook size={16} />;
  };

  return (
    <div style={{ maxWidth: 620, marginTop: 40 }}>
      <header className="page-header" style={{ marginBottom: 20 }}>
        <div>
          <h2 style={{ fontSize: 16, fontWeight: 600, margin: 0, color: "var(--text-1)", display: "flex", alignItems: "center", gap: 8 }}>
            <Bell size={18} style={{ color: "var(--blue)" }} /> Notification Channels
          </h2>
          <p style={{ color: "var(--text-2)", fontSize: 13, marginTop: 4, lineHeight: 1.5 }}>
            Configure webhooks, Slack, or email notifications for critical security alerts.
          </p>
        </div>
      </header>

      <section className="panel" style={{ padding: "24px 28px", marginBottom: 24 }}>
        <h3 style={{ fontSize: 16, margin: "0 0 16px 0", color: "var(--text-1)" }}>Global Preferences (M.6)</h3>
        <div style={{ display: "flex", gap: 16, alignItems: "center", background: "var(--bg-1)", padding: 16, borderRadius: 8, border: "1px solid var(--border)" }}>
          <div>
            <label style={{ display: "block", fontSize: 12, color: "var(--text-2)", marginBottom: 4 }}>Digest Mode</label>
            <select 
              className="input-base" 
              value={globalPrefs.digestMode} 
              onChange={e => saveGlobalPrefs({ ...globalPrefs, digestMode: e.target.value })}
              disabled={savingPrefs}
            >
              <option value="IMMEDIATE">Immediate</option>
              <option value="HOURLY">Hourly Digest</option>
              <option value="DAILY">Daily Digest</option>
            </select>
          </div>
          <div style={{ display: "flex", alignItems: "center", gap: 8, marginTop: 18 }}>
            <input 
              type="checkbox" 
              id="includeLowRisk" 
              checked={globalPrefs.includeLowRisk} 
              onChange={e => saveGlobalPrefs({ ...globalPrefs, includeLowRisk: e.target.checked })}
              disabled={savingPrefs}
            />
            <label htmlFor="includeLowRisk" style={{ fontSize: 13, color: "var(--text-1)" }}>Include Low Risk Events</label>
          </div>
          {savingPrefs && <Loader2 size={16} className="spin" style={{ color: "var(--blue)", marginTop: 18 }} />}
        </div>
      </section>

      <section className="panel" style={{ padding: "24px 28px" }}>
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 20 }}>
          <h3 style={{ fontSize: 16, margin: 0, color: "var(--text-1)" }}>Configured Channels</h3>
          {!showAdd && channels.length > 0 && (
            <button className="btn btn-secondary" onClick={() => setShowAdd(true)} style={{ padding: "6px 12px", fontSize: 13 }}>
              <Plus size={14} /> Add Channel
            </button>
          )}
        </div>

        {loading ? (
          <div style={{ display: "flex", justifyContent: "center", padding: 20 }}>
            <Loader2 size={20} className="spin" style={{ color: "var(--text-2)" }} />
          </div>
        ) : channels.length === 0 && !showAdd ? (
          <div style={{ textAlign: "center", padding: "20px 0" }}>
            <Bell size={24} style={{ color: "var(--text-2)", marginBottom: 8, opacity: 0.5 }} />
            <p style={{ color: "var(--text-1)", fontSize: 14, fontWeight: 500, marginBottom: 4 }}>No Channels Configured</p>
            <p style={{ color: "var(--text-2)", fontSize: 13, marginBottom: 16 }}>Get instantly notified when incidents are detected.</p>
            <button className="primary-btn" onClick={() => setShowAdd(true)} style={{ padding: "8px 16px", fontSize: 13 }}>
              Add Channel
            </button>
          </div>
        ) : (
          <div style={{ display: "flex", flexDirection: "column", gap: 12 }}>
            {channels.map((ch) => (
              <div key={ch.channelId} style={{
                display: "flex", alignItems: "center", gap: 12, padding: "12px 16px", 
                borderRadius: 8, background: "var(--surface-2)", border: "1px solid var(--border)"
              }}>
                <div style={{ width: 32, height: 32, borderRadius: "50%", background: "var(--surface-3)",
                  display: "flex", alignItems: "center", justifyContent: "center", color: "var(--text-1)" }}>
                  {getIcon(ch.type)}
                </div>
                <div style={{ flex: 1, display: "flex", flexDirection: "column", gap: 2 }}>
                  <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
                    <span style={{ color: "var(--text-1)", fontWeight: 600, fontSize: 14 }}>{ch.type}</span>
                    <span style={{ padding: "2px 6px", borderRadius: 4, fontSize: 10, fontWeight: 700, background: "rgba(239,68,68,0.15)", color: "var(--red)" }}>
                      {ch.severityFilter.join(", ")}
                    </span>
                  </div>
                  <span style={{ color: "var(--text-2)", fontSize: 12, fontFamily: "monospace", overflow: "hidden", textOverflow: "ellipsis" }}>
                    {ch.config.webhookUrl || ch.config.email || "No Config"}
                  </span>
                </div>
                <button
                  onClick={() => handleDelete(ch.channelId)}
                  style={{ background: "none", border: "none", cursor: "pointer", padding: 6, color: "var(--red)", borderRadius: 4 }}
                  title="Remove Channel"
                >
                  <Trash2 size={16} />
                </button>
              </div>
            ))}

            {showAdd ? (
              <div style={{ marginTop: 12, padding: 16, borderRadius: 8, border: "1px solid var(--border)", background: "var(--surface-2)" }}>
                <h4 style={{ margin: "0 0 12px 0", fontSize: 14, color: "var(--text-1)" }}>Add New Channel</h4>
                <div style={{ display: "flex", flexDirection: "column", gap: 12 }}>
                  <select 
                    className="form-input" 
                    value={newType} 
                    onChange={e => setNewType(e.target.value)}
                  >
                    <option value="WEBHOOK">Generic Webhook</option>
                    <option value="SLACK">Slack</option>
                    <option value="EMAIL">Email</option>
                  </select>
                  <input 
                    className="form-input" 
                    type={newType === "EMAIL" ? "email" : "url"}
                    placeholder={newType === "EMAIL" ? "admin@company.com" : "https://webhook.site/..."}
                    value={newUrl}
                    onChange={e => setNewUrl(e.target.value)}
                  />
                  <div style={{ display: "flex", gap: 8, marginTop: 4 }}>
                    <button className="primary-btn" onClick={handleAdd} disabled={saving} style={{ flex: 1, justifyContent: "center" }}>
                      {saving ? <Loader2 size={14} className="spin" /> : "Save Channel"}
                    </button>
                    <button className="icon-btn" onClick={() => setShowAdd(false)} style={{ padding: "0 16px" }}>
                      Cancel
                    </button>
                  </div>
                </div>
              </div>
            ) : (
              <button 
                onClick={() => setShowAdd(true)}
                style={{ display: "flex", alignItems: "center", gap: 6, color: "var(--blue)", background: "none", border: "none", cursor: "pointer", fontSize: 13, fontWeight: 600, padding: 0, marginTop: 8 }}
              >
                <Plus size={14} /> Add Another Channel
              </button>
            )}
          </div>
        )}
      </section>
    </div>
  );
}

export default NotificationChannels;
