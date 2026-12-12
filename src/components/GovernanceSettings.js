import React, { useState, useEffect } from "react";
import { toast } from "./Toast";
import { Save, Plus, Trash2, Cpu, Database, HardDrive, Clock, History, RotateCcw } from "lucide-react";
import { API_BASE as API } from "../config/api";

const SERVICES = [
  { id: "ec2", name: "Elastic Compute Cloud (EC2)", icon: Cpu },
  { id: "rds", name: "Relational Database Service (RDS)", icon: Database },
  { id: "s3", name: "Simple Storage Service (S3)", icon: HardDrive }
];

const METRICS = ["CPU_PERCENT", "NETWORK_IN_BYTES", "ACTIVE_CONNECTIONS", "DURATION_HOURS", "FREE_STORAGE_PERCENT", "READ_IOPS"];
const OPERATORS = ["LESS_THAN", "GREATER_THAN", "EQUALS", "NOT_EQUALS"];
const ACTIONS = ["SUGGEST_STOP", "AUTO_STOP", "SUGGEST_RESIZE", "CREATE_SNAPSHOT"];

export default function GovernanceSettings() {
  const [policies, setPolicies] = useState({});
  const [activeService, setActiveService] = useState("ec2");
  const [isLoading, setIsLoading] = useState(true);
  const [isSaving, setIsSaving] = useState(false);
  
  // M.4 History State
  const [history, setHistory] = useState([]);
  const [showHistory, setShowHistory] = useState(false);
  const [isRollingBack, setIsRollingBack] = useState(false);

  useEffect(() => {
    fetchPolicies();
  }, []);

  const fetchPolicies = async () => {
    setIsLoading(true);
    try {
      const token = localStorage.getItem("token");
      const res = await fetch(`${API}/governance`, {
        headers: { Authorization: `Bearer ${token}` }
      });
      if (res.ok) {
        const data = await res.json();
        const polMap = {};
        data.policies.forEach(p => polMap[p.service] = p);
        setPolicies(polMap);
      }
    } catch (e) {
      console.error(e);
    } finally {
      setIsLoading(false);
    }
  };

  const currentPolicy = policies[activeService] || {
    service: activeService,
    securityRiskThreshold: 80,
    costRiskThreshold: 80,
    performanceRiskThreshold: 80,
    availabilityRiskThreshold: 80,
    automationRules: [],
    workingHoursPolicy: { timezone: "UTC", peakStart: "09:00", peakEnd: "17:00", weekdaysOnly: true }
  };

  const loadHistory = async () => {
    try {
      const token = localStorage.getItem("token");
      const res = await fetch(`${API}/governance/history?service=${activeService}`, {
        headers: { Authorization: `Bearer ${token}` }
      });
      if (res.ok) {
        const data = await res.json();
        setHistory(data.history || []);
        setShowHistory(true);
      }
    } catch (e) {
      toast.error("Error fetching history");
    }
  };

  const doRollback = async (timestampService) => {
    setIsRollingBack(true);
    try {
      const ts = timestampService.split("#")[0];
      const token = localStorage.getItem("token");
      const res = await fetch(`${API}/governance/rollback?service=${activeService}&to=${ts}`, {
        method: "POST",
        headers: { Authorization: `Bearer ${token}` }
      });
      if (res.ok) {
        toast.success("Rollback Successful", "Policy reverted to selected timestamp.");
        setShowHistory(false);
        await fetchPolicies();
      } else {
        toast.error("Rollback Failed");
      }
    } catch (e) {
      toast.error("Error", "Network error during rollback.");
    } finally {
      setIsRollingBack(false);
    }
  };

  const handleSliderChange = (field, value) => {
    setPolicies(prev => ({
      ...prev,
      [activeService]: { ...currentPolicy, [field]: parseInt(value) }
    }));
  };

  const handleWorkingHoursChange = (field, value) => {
    const wh = currentPolicy.workingHoursPolicy || { timezone: "UTC", peakStart: "09:00", peakEnd: "17:00", weekdaysOnly: true };
    setPolicies(prev => ({
      ...prev,
      [activeService]: { ...currentPolicy, workingHoursPolicy: { ...wh, [field]: value } }
    }));
  };

  const addRule = () => {
    const rules = [...(currentPolicy.automationRules || [])];
    rules.push({
      conditions: [{ metric: "CPU_PERCENT", operator: "LESS_THAN", value: 5 }],
      conditionLogic: "ALL",
      action: "SUGGEST_STOP",
      automationLevel: 2
    });
    setPolicies(prev => ({
      ...prev,
      [activeService]: { ...currentPolicy, automationRules: rules }
    }));
  };

  const updateRule = (ruleIndex, field, value) => {
    const rules = [...(currentPolicy.automationRules || [])];
    rules[ruleIndex][field] = value;
    setPolicies(prev => ({
      ...prev,
      [activeService]: { ...currentPolicy, automationRules: rules }
    }));
  };

  const updateCondition = (ruleIndex, condIndex, field, value) => {
    const rules = [...(currentPolicy.automationRules || [])];
    rules[ruleIndex].conditions[condIndex][field] = field === "value" ? parseInt(value) || 0 : value;
    setPolicies(prev => ({
      ...prev,
      [activeService]: { ...currentPolicy, automationRules: rules }
    }));
  };

  const addCondition = (ruleIndex) => {
    const rules = [...(currentPolicy.automationRules || [])];
    rules[ruleIndex].conditions.push({ metric: "CPU_PERCENT", operator: "GREATER_THAN", value: 80 });
    setPolicies(prev => ({
      ...prev,
      [activeService]: { ...currentPolicy, automationRules: rules }
    }));
  };

  const removeRule = (ruleIndex) => {
    const rules = [...(currentPolicy.automationRules || [])].filter((_, i) => i !== ruleIndex);
    setPolicies(prev => ({
      ...prev,
      [activeService]: { ...currentPolicy, automationRules: rules }
    }));
  };

  const savePolicy = async () => {
    setIsSaving(true);
    try {
      const token = localStorage.getItem("token");
      const res = await fetch(`${API}/governance`, {
        method: "POST",
        headers: { 
          "Content-Type": "application/json",
          Authorization: `Bearer ${token}` 
        },
        body: JSON.stringify(currentPolicy)
      });
      
      if (res.ok) {
        toast.success("Policy Saved", `Governance policy for ${activeService.toUpperCase()} updated successfully.`);
        await fetchPolicies();
        if (showHistory) await loadHistory();
      } else {
        const errData = await res.json().catch(() => ({}));
        toast.error("Save Failed", errData.message || "Failed to update governance policy.");
      }
    } catch (e) {
      toast.error("Error", "Network error while saving policy.");
    } finally {
      setIsSaving(false);
    }
  };

  if (isLoading) return <div style={{ padding: 24 }}>Loading governance policies...</div>;

  return (
    <div style={{ maxWidth: 720, marginTop: 40 }}>
      <h2 style={{ fontSize: 18, fontWeight: 600, margin: "0 0 16px 0", color: "var(--text-1)" }}>
        Governance Engine V2
      </h2>
      
      {/* Service Selector Tabs */}
      <div style={{ display: "flex", gap: 12, marginBottom: 24, flexWrap: "wrap" }}>
        {SERVICES.map(svc => (
          <button
            key={svc.id}
            onClick={() => setActiveService(svc.id)}
            style={{
              padding: "8px 16px",
              borderRadius: "8px",
              background: activeService === svc.id ? "var(--blue)" : "var(--bg-2)",
              color: activeService === svc.id ? "#fff" : "var(--text-2)",
              border: `1px solid ${activeService === svc.id ? "var(--blue)" : "var(--border)"}`,
              display: "flex",
              alignItems: "center",
              gap: 8,
              cursor: "pointer",
              fontWeight: 500,
              transition: "all 0.2s"
            }}
          >
            <svc.icon size={16} />
            {svc.name}
          </button>
        ))}
      </div>

      <div className="card" style={{ padding: 28 }}>
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 20 }}>
          <h3 style={{ fontSize: 16, margin: 0, color: "var(--text-1)" }}>
            {SERVICES.find(s => s.id === activeService)?.name} Risk Thresholds
          </h3>
          <button className="btn btn-secondary" onClick={loadHistory} style={{ padding: "6px 12px", fontSize: 13 }}>
            <History size={14} /> View History
          </button>
        </div>

        {/* History Modal */}
        {showHistory && (
          <div style={{ background: "var(--bg-1)", padding: 16, borderRadius: 8, border: "1px solid var(--border)", marginBottom: 24 }}>
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 16 }}>
              <h4 style={{ margin: 0, fontSize: 14 }}>Policy History ({activeService.toUpperCase()})</h4>
              <button className="icon-btn" onClick={() => setShowHistory(false)}>Close</button>
            </div>
            {history.length === 0 ? <p style={{ fontSize: 13, color: "var(--text-2)" }}>No changes found.</p> : (
              <div style={{ display: "flex", flexDirection: "column", gap: 12, maxHeight: 300, overflowY: "auto" }}>
                {history.map((h, i) => (
                  <div key={i} style={{ display: "flex", justifyContent: "space-between", alignItems: "center", padding: "12px", border: "1px solid var(--border)", borderRadius: 6 }}>
                    <div>
                      <div style={{ fontSize: 13, fontWeight: 500 }}>{new Date(h.timestampService.split("#")[0]).toLocaleString()}</div>
                      <div style={{ fontSize: 12, color: "var(--text-2)" }}>By: {h.changedBy} | Reason: {h.reason}</div>
                    </div>
                    <button 
                      className="btn" 
                      style={{ fontSize: 12, padding: "4px 8px", background: "rgba(239,68,68,0.1)", color: "var(--red)" }}
                      onClick={() => doRollback(h.timestampService)}
                      disabled={isRollingBack}
                    >
                      <RotateCcw size={12} style={{ marginRight: 4 }} />
                      Rollback
                    </button>
                  </div>
                ))}
              </div>
            )}
          </div>
        )}
        
        {/* Sliders */}
        <div style={{ display: "flex", flexDirection: "column", gap: 24 }}>
          {[
            { id: "securityRiskThreshold", label: "Security Risk Tolerance", color: "var(--red)", val: currentPolicy.securityRiskThreshold },
            { id: "costRiskThreshold", label: "Cost Risk Tolerance", color: "var(--orange)", val: currentPolicy.costRiskThreshold },
            { id: "performanceRiskThreshold", label: "Performance Risk Tolerance", color: "var(--blue)", val: currentPolicy.performanceRiskThreshold },
            { id: "availabilityRiskThreshold", label: "Availability Risk Tolerance", color: "var(--green)", val: currentPolicy.availabilityRiskThreshold },
          ].map(slider => (
            <div key={slider.id}>
              <div style={{ display: "flex", justifyContent: "space-between", marginBottom: 8 }}>
                <span style={{ fontSize: 14, fontWeight: 500, color: "var(--text-1)" }}>{slider.label}</span>
                <span style={{ fontSize: 14, fontWeight: 600, color: slider.color }}>{slider.val}</span>
              </div>
              <input
                className="range-input"
                type="range"
                min={1}
                max={100}
                value={slider.val}
                onChange={e => handleSliderChange(slider.id, e.target.value)}
              />
            </div>
          ))}
        </div>

        <hr style={{ borderTop: "1px solid var(--border)", margin: "32px 0" }} />

        {/* Working Hours (M.5) */}
        <div style={{ marginBottom: 32 }}>
          <div style={{ display: "flex", alignItems: "center", gap: 8, marginBottom: 16 }}>
            <Clock size={18} style={{ color: "var(--blue)" }} />
            <h3 style={{ fontSize: 16, margin: 0, color: "var(--text-1)" }}>
              Working Hours (Peak Time)
            </h3>
          </div>
          <p style={{ color: "var(--text-2)", fontSize: 13, marginBottom: 16 }}>
            Automation Levels 2 and 3 will be restricted outside of these working hours to avoid disrupting critical operations.
          </p>
          
          <div style={{ display: "flex", gap: 16, alignItems: "center", flexWrap: "wrap", background: "var(--bg-1)", padding: 16, borderRadius: 8, border: "1px solid var(--border)" }}>
            <div>
              <label style={{ display: "block", fontSize: 12, color: "var(--text-2)", marginBottom: 4 }}>Timezone</label>
              <select className="input-base" value={currentPolicy.workingHoursPolicy?.timezone || "UTC"} onChange={e => handleWorkingHoursChange("timezone", e.target.value)}>
                <option value="UTC">UTC</option>
                <option value="America/New_York">EST (New York)</option>
                <option value="America/Los_Angeles">PST (Los Angeles)</option>
                <option value="Europe/London">GMT (London)</option>
              </select>
            </div>
            <div>
              <label style={{ display: "block", fontSize: 12, color: "var(--text-2)", marginBottom: 4 }}>Peak Start</label>
              <input type="time" className="input-base" value={currentPolicy.workingHoursPolicy?.peakStart || "09:00"} onChange={e => handleWorkingHoursChange("peakStart", e.target.value)} />
            </div>
            <div>
              <label style={{ display: "block", fontSize: 12, color: "var(--text-2)", marginBottom: 4 }}>Peak End</label>
              <input type="time" className="input-base" value={currentPolicy.workingHoursPolicy?.peakEnd || "17:00"} onChange={e => handleWorkingHoursChange("peakEnd", e.target.value)} />
            </div>
            <div style={{ display: "flex", alignItems: "center", gap: 8, marginTop: 18 }}>
              <input type="checkbox" id="weekdays" checked={currentPolicy.workingHoursPolicy?.weekdaysOnly ?? true} onChange={e => handleWorkingHoursChange("weekdaysOnly", e.target.checked)} />
              <label htmlFor="weekdays" style={{ fontSize: 13, color: "var(--text-1)" }}>Weekdays Only</label>
            </div>
          </div>
        </div>

        <hr style={{ borderTop: "1px solid var(--border)", margin: "32px 0" }} />

        {/* Automation Rules (M.3) */}
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 20 }}>
          <h3 style={{ fontSize: 16, margin: 0, color: "var(--text-1)" }}>
            Automation Rules
          </h3>
          <button className="btn btn-secondary" onClick={addRule} style={{ padding: "6px 12px", fontSize: 13 }}>
            <Plus size={14} /> Add Rule
          </button>
        </div>

        {(currentPolicy.automationRules || []).map((rule, ruleIdx) => (
          <div key={ruleIdx} style={{ background: "var(--bg-1)", padding: 16, borderRadius: 8, border: "1px solid var(--border)", marginBottom: 16 }}>
            <div style={{ display: "flex", justifyContent: "space-between", marginBottom: 16 }}>
              <div style={{ display: "flex", gap: 12, alignItems: "center" }}>
                <select 
                  className="input-base" 
                  value={rule.conditionLogic} 
                  onChange={e => updateRule(ruleIdx, "conditionLogic", e.target.value)}
                  style={{ width: "auto", padding: "4px 8px" }}
                >
                  <option value="ALL">MATCH ALL</option>
                  <option value="ANY">MATCH ANY</option>
                </select>
                <span style={{ fontSize: 13, color: "var(--text-2)" }}>of the following conditions:</span>
              </div>
              <button className="icon-btn" onClick={() => removeRule(ruleIdx)}>
                <Trash2 size={16} className="muted" />
              </button>
            </div>

            {rule.conditions.map((cond, condIdx) => (
              <div key={condIdx} style={{ display: "flex", gap: 8, marginBottom: 8 }}>
                <select className="input-base" value={cond.metric} onChange={e => updateCondition(ruleIdx, condIdx, "metric", e.target.value)}>
                  {METRICS.map(m => <option key={m} value={m}>{m}</option>)}
                </select>
                <select className="input-base" value={cond.operator} onChange={e => updateCondition(ruleIdx, condIdx, "operator", e.target.value)}>
                  {OPERATORS.map(m => <option key={m} value={m}>{m}</option>)}
                </select>
                <input 
                  type="number" 
                  className="input-base" 
                  value={cond.value} 
                  onChange={e => updateCondition(ruleIdx, condIdx, "value", e.target.value)}
                  style={{ width: 80 }}
                />
              </div>
            ))}
            <button className="btn" style={{ background: "transparent", color: "var(--blue)", fontSize: 13, padding: 0, marginTop: 4 }} onClick={() => addCondition(ruleIdx)}>
              + Add Condition
            </button>

            <div style={{ display: "flex", gap: 12, alignItems: "center", marginTop: 20, borderTop: "1px dashed var(--border)", paddingTop: 16 }}>
              <span style={{ fontSize: 13, color: "var(--text-2)" }}>Then perform action:</span>
              <select className="input-base" value={rule.action} onChange={e => updateRule(ruleIdx, "action", e.target.value)} style={{ width: 160 }}>
                {ACTIONS.map(a => <option key={a} value={a}>{a}</option>)}
              </select>
              <select className="input-base" value={rule.automationLevel} onChange={e => updateRule(ruleIdx, "automationLevel", parseInt(e.target.value))} style={{ width: 140 }}>
                <option value={1}>Level 1 (Log)</option>
                <option value={2}>Level 2 (Suggest)</option>
                <option value={3}>Level 3 (Auto)</option>
              </select>
            </div>
          </div>
        ))}
        {!(currentPolicy.automationRules?.length) && (
          <div style={{ textAlign: "center", padding: 24, border: "1px dashed var(--border)", borderRadius: 8, color: "var(--text-2)", fontSize: 13 }}>
            No automation rules defined for {activeService.toUpperCase()}.
          </div>
        )}

        <div style={{ display: "flex", justifyContent: "flex-end", marginTop: 24 }}>
          <button className="btn btn-primary" onClick={savePolicy} disabled={isSaving}>
            {isSaving ? "Saving..." : <><Save size={16} /> Save {activeService.toUpperCase()} Policy</>}
          </button>
        </div>
      </div>
    </div>
  );
}
