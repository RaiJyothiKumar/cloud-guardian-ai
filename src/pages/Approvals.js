import React, { useState, useEffect } from "react";
import { Check, X, ShieldAlert, Clock, User, FileText, ChevronRight, ShieldCheck } from "lucide-react";
import { toast } from "../components/Toast";
import MainLayout from "../layouts/MainLayout";

const API = "https://zbh7jvxzl8.execute-api.us-east-1.amazonaws.com/prod";

function Approvals() {
  const [approvals, setApprovals] = useState([]);
  const [loading, setLoading] = useState(true);
  const [userRole, setUserRole] = useState("SUPEROWNER");
  const [userEmail, setUserEmail] = useState("");

  const fetchData = async () => {
    try {
      const token = localStorage.getItem("token");
      if (!token) return;
      const res = await fetch(`${API}/approvals`, {
        headers: { Authorization: `Bearer ${token}` }
      });
      if (res.ok) {
        const data = await res.json();
        setApprovals(data);
      }
    } catch (e) {
      console.error(e);
      toast.error("Network Error", "Could not load approvals.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    // decode jwt
    const token = localStorage.getItem("token");
    if (token) {
      try {
        const payload = JSON.parse(atob(token.split('.')[1]));
        setUserRole(payload.role || "SUPEROWNER");
        setUserEmail(payload.email || "");
      } catch (e) {}
    }
    fetchData();
  }, []);

  const handleAction = async (id, action) => {
    try {
      const token = localStorage.getItem("token");
      const res = await fetch(`${API}/approvals/${id}/${action}`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          Authorization: `Bearer ${token}`
        },
        body: JSON.stringify({ comment: `Action ${action} by UI` })
      });
      if (res.ok) {
        toast.success(`Approval ${action}d`);
        fetchData();
      } else {
        const data = await res.json();
        toast.error(`Failed to ${action}`, data.error || "Unknown error");
      }
    } catch (e) {
      toast.error("Network Error", `Could not complete action.`);
    }
  };

  const getStatusBadge = (status) => {
    switch (status) {
      case "PENDING": return <span style={{ background: "rgba(245,158,11,0.15)", color: "var(--yellow)", padding: "4px 8px", borderRadius: 4, fontSize: 11, fontWeight: 700 }}>PENDING</span>;
      case "EXECUTED": return <span style={{ background: "rgba(16,185,129,0.15)", color: "var(--green)", padding: "4px 8px", borderRadius: 4, fontSize: 11, fontWeight: 700 }}>EXECUTED</span>;
      case "REJECTED": return <span style={{ background: "rgba(239,68,68,0.15)", color: "var(--red)", padding: "4px 8px", borderRadius: 4, fontSize: 11, fontWeight: 700 }}>REJECTED</span>;
      default: return <span style={{ background: "var(--surface-3)", color: "var(--text-1)", padding: "4px 8px", borderRadius: 4, fontSize: 11, fontWeight: 700 }}>{status}</span>;
    }
  };

  const canApprove = ["ADMIN", "TEAMOWNER", "SUPEROWNER"].includes(userRole);

  return (
    <MainLayout active="approvals">
      <div className="page-container">
        <div className="page-header">
          <div>
            <h1>Universal Change Approvals</h1>
            <p>Review and authorize high-risk structural modifications across tenant boundaries.</p>
          </div>
        </div>

        {loading ? (
          <div style={{ textAlign: "center", padding: 40, color: "var(--text-2)" }}>Loading approvals...</div>
        ) : approvals.length === 0 ? (
          <div className="card" style={{ padding: 40, textAlign: "center", background: "var(--surface-1)" }}>
            <ShieldAlert size={32} style={{ color: "var(--text-2)", marginBottom: 16 }} />
            <h3 style={{ color: "var(--text-1)", margin: "0 0 8px 0" }}>No Pending Approvals</h3>
            <p style={{ color: "var(--text-2)", margin: 0, fontSize: 14 }}>All clear! There are no high-risk change requests awaiting your authorization.</p>
          </div>
        ) : (
          <div style={{ display: "flex", flexDirection: "column", gap: 16 }}>
            {approvals.map((req) => (
              <div key={req.requestId} className="card" style={{ padding: 20, background: "var(--surface-1)", borderLeft: req.status === "PENDING" ? "4px solid var(--yellow)" : "1px solid var(--border)" }}>
                <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start", flexWrap: "wrap", gap: 16 }}>
                  
                  <div style={{ flex: 1, minWidth: 280 }}>
                    <div style={{ display: "flex", alignItems: "center", gap: 12, marginBottom: 12 }}>
                      <h3 style={{ fontSize: 16, fontWeight: 600, margin: 0, color: "var(--text-1)", display: "flex", alignItems: "center", gap: 8 }}>
                        {req.action.replace(/_/g, " ")}
                      </h3>
                      {getStatusBadge(req.status)}
                    </div>
                    
                    <div style={{ display: "flex", flexDirection: "column", gap: 8, fontSize: 13, color: "var(--text-2)" }}>
                      <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
                        <User size={14} /> <span>Requested by: <strong style={{ color: "var(--text-1)" }}>{req.requestedBy}</strong> ({req.requestedByRole})</span>
                      </div>
                      <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
                        <Clock size={14} /> <span>Created: {new Date(req.createdAt).toLocaleString()}</span>
                      </div>
                      <div style={{ display: "flex", alignItems: "flex-start", gap: 8 }}>
                        <FileText size={14} style={{ marginTop: 2 }} /> 
                        <div style={{ background: "var(--surface-2)", padding: "8px 12px", borderRadius: 4, fontFamily: "monospace", fontSize: 12, color: "var(--blue)" }}>
                          {JSON.stringify(req.actionPayload)}
                        </div>
                      </div>
                    </div>
                  </div>

                  {req.status === "PENDING" && canApprove && req.requestedBy !== userEmail && (
                    <div style={{ display: "flex", gap: 8 }}>
                      <button 
                        className="primary-btn"
                        style={{ background: "transparent", color: "var(--red)", border: "1px solid var(--red)" }}
                        onClick={() => handleAction(req.requestId, "reject")}
                      >
                        <X size={16} /> Reject
                      </button>
                      <button 
                        className="primary-btn"
                        style={{ background: "var(--green)" }}
                        onClick={() => handleAction(req.requestId, "approve")}
                      >
                        <Check size={16} /> Approve
                      </button>
                    </div>
                  )}
                  
                  {req.status === "PENDING" && canApprove && req.requestedBy === userEmail && (
                    <div style={{ fontSize: 12, color: "var(--text-2)", fontStyle: "italic", alignSelf: "center", padding: "0 10px" }}>
                      Waiting for another admin's approval...
                    </div>
                  )}

                  {req.status !== "PENDING" && (
                    <div style={{ fontSize: 12, color: "var(--text-2)" }}>
                      {req.approvals && req.approvals.length > 0 && (
                        <div>Actioned by: {req.approvals[0].approvedBy}</div>
                      )}
                    </div>
                  )}

                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </MainLayout>
  );
}

export default Approvals;
