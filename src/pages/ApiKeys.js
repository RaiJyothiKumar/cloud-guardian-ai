import React, { useState, useEffect } from "react";
import MainLayout from "../layouts/MainLayout";
import { toast } from "../components/Toast";
import { Key, Plus, Copy, AlertTriangle, Loader2 } from "lucide-react";
import { motion, AnimatePresence } from "framer-motion";

const API = "https://zbh7jvxzl8.execute-api.us-east-1.amazonaws.com/prod";

function ApiKeys() {
  const [keys, setKeys] = useState([]);
  const [loading, setLoading] = useState(true);
  const [showCreateModal, setShowCreateModal] = useState(false);
  const [newKeyName, setNewKeyName] = useState("");
  const [isCreating, setIsCreating] = useState(false);
  const [newlyCreatedKey, setNewlyCreatedKey] = useState(null);

  useEffect(() => {
    loadKeys();
  }, []);

  const loadKeys = async () => {
    const token = localStorage.getItem("token");
    if (!token) return;
    
    setLoading(true);
    try {
      const res = await fetch(`${API}/api-keys`, {
        headers: { Authorization: `Bearer ${token}` }
      });
      const data = await res.json();
      if (res.ok) {
        setKeys(data.apiKeys || []);
      } else {
        toast.error("Failed to load API keys", data.message);
      }
    } catch (e) {
      toast.error("Network Error", "Could not load API keys.");
    } finally {
      setLoading(false);
    }
  };

  const handleCreate = async () => {
    if (!newKeyName.trim()) {
      toast.warning("Name required", "Please enter a name for the API Key.");
      return;
    }
    
    setIsCreating(true);
    try {
      const token = localStorage.getItem("token");
      const res = await fetch(`${API}/api-keys`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          Authorization: `Bearer ${token}`
        },
        body: JSON.stringify({ name: newKeyName })
      });
      const data = await res.json();
      
      if (res.ok) {
        toast.success("API Key Created", "Your new API key is ready.");
        setNewlyCreatedKey(data.rawKey);
        setNewKeyName("");
        loadKeys();
      } else {
        toast.error("Failed to create", data.message);
      }
    } catch (e) {
      toast.error("Network Error", "Could not create API key.");
    } finally {
      setIsCreating(false);
    }
  };

  const handleRevoke = async (keyId) => {
    if (!window.confirm("Are you sure you want to revoke this API key? This cannot be undone.")) return;
    
    try {
      const token = localStorage.getItem("token");
      const res = await fetch(`${API}/api-keys?keyId=${keyId}`, {
        method: "DELETE",
        headers: { Authorization: `Bearer ${token}` }
      });
      const data = await res.json();
      
      if (res.ok) {
        toast.success("API Key Revoked", "The key has been revoked successfully.");
        loadKeys();
      } else {
        toast.error("Failed to revoke", data.message);
      }
    } catch (e) {
      toast.error("Network Error", "Could not revoke API key.");
    }
  };

  const copyToClipboard = (text) => {
    navigator.clipboard.writeText(text);
    toast.success("Copied to clipboard", "API key copied to clipboard.");
  };

  return (
    <MainLayout active="api-keys">
      <div className="page-header">
        <div>
          <h1>API Keys</h1>
          <p className="page-subtitle">Manage programmatic access for your tenant.</p>
        </div>
        <button className="cg-btn-primary" onClick={() => setShowCreateModal(true)}>
          <Plus size={16} /> Generate API Key
        </button>
      </div>

      {loading ? (
        <div className="card">
          <div className="skeleton" style={{ height: "60px", marginBottom: "1rem", borderRadius: "6px" }} />
          <div className="skeleton" style={{ height: "60px", marginBottom: "1rem", borderRadius: "6px" }} />
          <div className="skeleton" style={{ height: "60px", borderRadius: "6px" }} />
        </div>
      ) : keys.length === 0 ? (
        <div className="empty-state">
          <Key size={48} className="empty-icon" />
          <h3>No API Keys Found</h3>
          <p>Generate an API key to securely interact with the Cloud Guardian AI API.</p>
        </div>
      ) : (
        <div className="card">
          <div className="card-body" style={{ padding: 0 }}>
            <table className="cg-table">
              <thead>
                <tr>
                  <th>Name</th>
                  <th>Key ID</th>
                  <th>Created</th>
                  <th>Last Used</th>
                  <th>Status</th>
                  <th>Actions</th>
                </tr>
              </thead>
              <tbody>
                {keys.map(k => (
                  <tr key={k.keyId}>
                    <td><strong>{k.name}</strong></td>
                    <td><code style={{ fontSize: "0.85em", color: "var(--text-secondary)" }}>{k.keyId}</code></td>
                    <td className="text-secondary">{new Date(k.createdAt).toLocaleDateString()}</td>
                    <td className="text-secondary">
                      {k.lastUsedAt ? new Date(k.lastUsedAt).toLocaleString() : "Never"}
                    </td>
                    <td>
                      {k.status === "ACTIVE" ? (
                        <span className="badge badge-green">ACTIVE</span>
                      ) : (
                        <span className="badge badge-red">REVOKED</span>
                      )}
                    </td>
                    <td>
                      {k.status === "ACTIVE" && (
                        <button
                          className="cg-btn-outline"
                          style={{ padding: "0.4rem 0.6rem", borderColor: "var(--red)", color: "var(--red)" }}
                          onClick={() => handleRevoke(k.keyId)}
                        >
                          Revoke
                        </button>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* CREATE MODAL */}
      <AnimatePresence>
        {showCreateModal && (
          <div className="modal-backdrop">
            <motion.div 
              className="modal-content"
              initial={{ scale: 0.95, opacity: 0 }}
              animate={{ scale: 1, opacity: 1 }}
              exit={{ scale: 0.95, opacity: 0 }}
            >
              {!newlyCreatedKey ? (
                <>
                  <div className="modal-header">
                    <h2>Generate New API Key</h2>
                    <p className="text-secondary">This key will have ADMIN-level access to your tenant resources.</p>
                  </div>
                  <div className="modal-body" style={{ paddingTop: "1rem" }}>
                    <div className="cg-form-group">
                      <label>Key Name</label>
                      <input 
                        type="text" 
                        placeholder="e.g. CI/CD Pipeline"
                        value={newKeyName}
                        onChange={(e) => setNewKeyName(e.target.value)}
                        className="cg-input"
                      />
                    </div>
                  </div>
                  <div className="modal-actions" style={{ justifyContent: "flex-end", gap: "1rem" }}>
                    <button className="cg-btn-outline" onClick={() => setShowCreateModal(false)}>Cancel</button>
                    <button className="cg-btn-primary" onClick={handleCreate} disabled={isCreating}>
                      {isCreating ? <Loader2 size={16} className="spin" /> : "Generate"}
                    </button>
                  </div>
                </>
              ) : (
                <>
                  <div className="modal-header">
                    <h2 style={{ color: "var(--green)" }}>API Key Generated</h2>
                  </div>
                  <div className="modal-body" style={{ paddingTop: "1rem" }}>
                    <div className="alert alert-warning" style={{ display: "flex", gap: "0.75rem", marginBottom: "1.5rem" }}>
                      <AlertTriangle size={20} style={{ flexShrink: 0 }} />
                      <div>
                        <strong>Please copy this key immediately.</strong>
                        <p style={{ marginTop: "0.25rem", fontSize: "0.9em" }}>For your security, it will not be shown again. If you lose it, you will need to generate a new one.</p>
                      </div>
                    </div>
                    
                    <div style={{ display: "flex", gap: "0.5rem" }}>
                      <input 
                        type="text" 
                        readOnly 
                        value={newlyCreatedKey} 
                        className="cg-input" 
                        style={{ fontFamily: "monospace", fontSize: "1.1em" }}
                      />
                      <button className="cg-btn-outline" onClick={() => copyToClipboard(newlyCreatedKey)}>
                        <Copy size={18} />
                      </button>
                    </div>
                  </div>
                  <div className="modal-actions" style={{ justifyContent: "flex-end" }}>
                    <button className="cg-btn-primary" onClick={() => {
                      setNewlyCreatedKey(null);
                      setShowCreateModal(false);
                      loadKeys();
                    }}>Done</button>
                  </div>
                </>
              )}
            </motion.div>
          </div>
        )}
      </AnimatePresence>
    </MainLayout>
  );
}

export default ApiKeys;
