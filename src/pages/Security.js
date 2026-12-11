import React, { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import MainLayout from '../layouts/MainLayout';
import { Shield, ShieldAlert, CheckCircle, Target, Activity, Lock, Search, Filter, RefreshCw, AlertTriangle, ChevronRight, XCircle } from 'lucide-react';
import { PieChart, Pie, Cell, ResponsiveContainer, Tooltip as RechartsTooltip, BarChart, Bar, XAxis, YAxis, CartesianGrid } from 'recharts';

export default function Security() {
    const [loading, setLoading] = useState(true);
    const [posture, setPosture] = useState(null);
    const [compliance, setCompliance] = useState(null);
    const [attackPaths, setAttackPaths] = useState(null);
    const [audit, setAudit] = useState(null);
    const navigate = useNavigate();

    const fetchSecurityData = async () => {
        const token = localStorage.getItem('token');
        if (!token) {
            navigate('/login');
            return;
        }

        const headers = {
            'Authorization': `Bearer ${token}`
        };

        const API_BASE = 'https://zbh7jvxzl8.execute-api.us-east-1.amazonaws.com/prod';

        try {
            setLoading(true);
            const [postureRes, complianceRes, attackPathsRes, auditRes] = await Promise.all([
                fetch(`${API_BASE}/security/posture`, { headers }).then(r => r.ok ? r.json() : null),
                fetch(`${API_BASE}/compliance`, { headers }).then(r => r.ok ? r.json() : null),
                fetch(`${API_BASE}/security/attack-paths`, { headers }).then(r => r.ok ? r.json() : null),
                fetch(`${API_BASE}/audit`, { headers }).then(r => r.ok ? r.json() : null)
            ]);

            setPosture(postureRes);
            setCompliance(complianceRes);
            setAttackPaths(attackPathsRes);
            setAudit(auditRes);
        } catch (error) {
            console.error("Error fetching security data:", error);
        } finally {
            setLoading(false);
        }
    };

    useEffect(() => {
        fetchSecurityData();
    }, []);

    if (loading) {
        return (
            <MainLayout>
                <div style={{ display: 'flex', justifyContent: 'center', alignItems: 'center', height: '100vh', color: '#8892b0' }}>
                    <RefreshCw className="spinner" style={{ animation: 'spin 1s linear infinite' }} />
                </div>
            </MainLayout>
        );
    }

    // Process data for UI
    const score = posture?.score || 0;
    const criticalFindings = posture?.findings?.filter(f => f.severity === 'CRITICAL' || f.severity === 'HIGH') || [];
    const complianceData = compliance ? Object.keys(compliance).map(k => ({ name: k, value: compliance[k].score || 0 })) : [];
    
    // Define Colors
    const COLORS = ['#10b981', '#3b82f6', '#f59e0b', '#ef4444'];
    
    const getRiskColor = (risk) => {
        switch (risk?.toUpperCase()) {
            case 'CRITICAL': return '#ef4444';
            case 'HIGH': return '#f97316';
            case 'MEDIUM': return '#eab308';
            case 'LOW': return '#10b981';
            default: return '#64748b';
        }
    };

    return (
        <MainLayout>
            <div style={{ padding: '30px', maxWidth: '1400px', margin: '0 auto', color: '#e2e8f0' }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '30px' }}>
                    <div>
                        <h1 style={{ fontSize: '28px', fontWeight: 'bold', margin: '0 0 8px 0', display: 'flex', alignItems: 'center', gap: '10px' }}>
                            <Shield style={{ color: '#3b82f6' }} /> Security Command Center
                        </h1>
                        <p style={{ color: '#8892b0', margin: 0 }}>Unified visibility into posture, threats, and audit trails.</p>
                    </div>
                    <button onClick={fetchSecurityData} style={{
                        background: 'rgba(59, 130, 246, 0.1)', color: '#3b82f6', border: '1px solid rgba(59, 130, 246, 0.3)',
                        padding: '8px 16px', borderRadius: '8px', display: 'flex', alignItems: 'center', gap: '8px', cursor: 'pointer'
                    }}>
                        <RefreshCw size={16} /> Refresh
                    </button>
                </div>

                {/* TOP ZONE: Score / Compliance / Threats */}
                <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr 1fr', gap: '20px', marginBottom: '20px' }}>
                    {/* Score Card */}
                    <div className="glass-card" style={{ padding: '24px', display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center' }}>
                        <h3 style={{ margin: '0 0 20px 0', fontSize: '16px', color: '#94a3b8', width: '100%', textAlign: 'left' }}>Security Score</h3>
                        <div style={{ position: 'relative', width: '160px', height: '160px' }}>
                            <ResponsiveContainer>
                                <PieChart>
                                    <Pie data={[{ value: score }, { value: 100 - score }]} innerRadius={60} outerRadius={80} dataKey="value" stroke="none">
                                        <Cell fill={score > 80 ? '#10b981' : score > 50 ? '#f59e0b' : '#ef4444'} />
                                        <Cell fill="rgba(255,255,255,0.05)" />
                                    </Pie>
                                </PieChart>
                            </ResponsiveContainer>
                            <div style={{ position: 'absolute', top: '50%', left: '50%', transform: 'translate(-50%, -50%)', textAlign: 'center' }}>
                                <div style={{ fontSize: '36px', fontWeight: 'bold', color: '#fff' }}>{score}</div>
                                <div style={{ fontSize: '12px', color: '#94a3b8' }}>/ 100</div>
                            </div>
                        </div>
                    </div>

                    {/* Compliance Overview */}
                    <div className="glass-card" style={{ padding: '24px' }}>
                        <h3 style={{ margin: '0 0 20px 0', fontSize: '16px', color: '#94a3b8' }}>Framework Compliance</h3>
                        <div style={{ height: '160px' }}>
                            <ResponsiveContainer width="100%" height="100%">
                                <BarChart data={complianceData} layout="vertical" margin={{ top: 0, right: 0, left: 0, bottom: 0 }}>
                                    <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.1)" horizontal={false} />
                                    <XAxis type="number" domain={[0, 100]} hide />
                                    <YAxis dataKey="name" type="category" axisLine={false} tickLine={false} tick={{ fill: '#94a3b8', fontSize: 12 }} width={80} />
                                    <RechartsTooltip cursor={{ fill: 'rgba(255,255,255,0.05)' }} contentStyle={{ background: '#1e293b', border: 'none', borderRadius: '8px' }} />
                                    <Bar dataKey="value" radius={[0, 4, 4, 0]}>
                                        {complianceData.map((entry, index) => (
                                            <Cell key={`cell-${index}`} fill={COLORS[index % COLORS.length]} />
                                        ))}
                                    </Bar>
                                </BarChart>
                            </ResponsiveContainer>
                        </div>
                    </div>

                    {/* Threat Counters */}
                    <div className="glass-card" style={{ padding: '24px', display: 'flex', flexDirection: 'column', gap: '15px' }}>
                        <h3 style={{ margin: '0', fontSize: '16px', color: '#94a3b8' }}>Active Threats</h3>
                        
                        <div style={{ background: 'rgba(239, 68, 68, 0.1)', border: '1px solid rgba(239, 68, 68, 0.2)', padding: '16px', borderRadius: '8px', display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
                            <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
                                <ShieldAlert color="#ef4444" size={24} />
                                <div>
                                    <div style={{ color: '#f87171', fontWeight: 'bold' }}>Critical Findings</div>
                                    <div style={{ fontSize: '12px', color: '#ef4444', opacity: 0.8 }}>Immediate action required</div>
                                </div>
                            </div>
                            <div style={{ fontSize: '24px', fontWeight: 'bold', color: '#ef4444' }}>{criticalFindings.filter(f => f.severity === 'CRITICAL').length}</div>
                        </div>

                        <div style={{ background: 'rgba(249, 115, 22, 0.1)', border: '1px solid rgba(249, 115, 22, 0.2)', padding: '16px', borderRadius: '8px', display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
                            <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
                                <Target color="#f97316" size={24} />
                                <div>
                                    <div style={{ color: '#fb923c', fontWeight: 'bold' }}>Exposed Attack Paths</div>
                                    <div style={{ fontSize: '12px', color: '#f97316', opacity: 0.8 }}>Potential exploit routes</div>
                                </div>
                            </div>
                            <div style={{ fontSize: '24px', fontWeight: 'bold', color: '#f97316' }}>{attackPaths?.attack_paths?.length || 0}</div>
                        </div>
                    </div>
                </div>

                {/* CENTER ZONE: Attack Paths & Critical Findings */}
                <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '20px', marginBottom: '20px' }}>
                    {/* Attack Paths */}
                    <div className="glass-card" style={{ padding: '24px', height: '400px', overflowY: 'auto' }}>
                        <h3 style={{ margin: '0 0 20px 0', fontSize: '16px', color: '#94a3b8', display: 'flex', alignItems: 'center', gap: '8px' }}>
                            <Target size={18} /> Attack Path Analysis
                        </h3>
                        {attackPaths?.attack_paths?.length > 0 ? attackPaths.attack_paths.map((path, idx) => (
                            <div key={idx} style={{ background: 'rgba(255,255,255,0.02)', border: '1px solid rgba(255,255,255,0.05)', borderRadius: '8px', padding: '16px', marginBottom: '12px' }}>
                                <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '12px' }}>
                                    <span style={{ color: '#fff', fontWeight: '500' }}>Path {idx + 1}</span>
                                    <span style={{ fontSize: '12px', background: 'rgba(239, 68, 68, 0.2)', color: '#ef4444', padding: '2px 8px', borderRadius: '12px' }}>High Risk</span>
                                </div>
                                <div style={{ display: 'flex', alignItems: 'center', flexWrap: 'wrap', gap: '8px', fontSize: '13px', color: '#cbd5e1' }}>
                                    {[path.entryPoint, path.pivot, path.target].filter(Boolean).map((node, nIdx, arr) => (
                                        <React.Fragment key={nIdx}>
                                            <span style={{ background: 'rgba(0,0,0,0.2)', padding: '4px 8px', borderRadius: '4px' }}>{node}</span>
                                            {nIdx < arr.length - 1 && <ChevronRight size={14} color="#64748b" />}
                                        </React.Fragment>
                                    ))}
                                </div>
                                {path.description && (
                                    <div style={{ marginTop: '12px', fontSize: '12px', color: '#94a3b8', background: 'rgba(0,0,0,0.15)', padding: '10px', borderRadius: '6px' }}>
                                        {path.description}
                                    </div>
                                )}
                            </div>
                        )) : (
                            <div style={{ textAlign: 'center', color: '#64748b', padding: '40px 0' }}>No active attack paths detected.</div>
                        )}
                    </div>

                    {/* Critical Findings & Remediation */}
                    <div className="glass-card" style={{ padding: '24px', height: '400px', overflowY: 'auto' }}>
                        <h3 style={{ margin: '0 0 20px 0', fontSize: '16px', color: '#94a3b8', display: 'flex', alignItems: 'center', gap: '8px' }}>
                            <AlertTriangle size={18} /> Actionable Findings
                        </h3>
                        {criticalFindings.length > 0 ? criticalFindings.map((finding, idx) => (
                            <div key={idx} style={{ background: 'rgba(255,255,255,0.02)', borderLeft: `3px solid ${getRiskColor(finding.severity)}`, borderRadius: '0 8px 8px 0', padding: '16px', marginBottom: '12px' }}>
                                <div style={{ color: '#fff', fontWeight: '500', marginBottom: '4px' }}>{finding.title || finding.findingId || finding.id}</div>
                                <div style={{ fontSize: '13px', color: '#94a3b8', marginBottom: '12px' }}>Resource: {finding.resource || finding.resourceId}</div>
                                
                                {finding.remediation && (
                                    <div style={{ background: '#0f172a', padding: '12px', borderRadius: '6px', fontSize: '12px', fontFamily: 'monospace', color: '#34d399', whiteSpace: 'pre-wrap' }}>
                                        <div style={{ color: '#64748b', marginBottom: '4px', display: 'flex', alignItems: 'center', gap: '6px' }}>
                                            <CheckCircle size={12} /> Playbook
                                        </div>
                                        {finding.remediation.cli || finding.remediation.description || JSON.stringify(finding.remediation)}
                                    </div>
                                )}
                            </div>
                        )) : (
                            <div style={{ textAlign: 'center', color: '#64748b', padding: '40px 0' }}>No critical findings to review.</div>
                        )}
                    </div>
                </div>

                {/* BOTTOM ZONE: Audit Timeline */}
                <div className="glass-card" style={{ padding: '24px' }}>
                    <h3 style={{ margin: '0 0 20px 0', fontSize: '16px', color: '#94a3b8', display: 'flex', alignItems: 'center', gap: '8px' }}>
                        <Activity size={18} /> Immutable Audit Trail
                    </h3>
                    <div style={{ overflowX: 'auto' }}>
                        <table style={{ width: '100%', borderCollapse: 'collapse', fontSize: '13px' }}>
                            <thead>
                                <tr style={{ borderBottom: '1px solid rgba(255,255,255,0.1)', color: '#94a3b8', textAlign: 'left' }}>
                                    <th style={{ padding: '12px 16px', fontWeight: '500' }}>Timestamp</th>
                                    <th style={{ padding: '12px 16px', fontWeight: '500' }}>Event Type</th>
                                    <th style={{ padding: '12px 16px', fontWeight: '500' }}>User</th>
                                    <th style={{ padding: '12px 16px', fontWeight: '500' }}>Resource</th>
                                    <th style={{ padding: '12px 16px', fontWeight: '500' }}>Result</th>
                                </tr>
                            </thead>
                            <tbody>
                                {audit?.events?.length > 0 ? audit.events.map((event, idx) => (
                                    <tr key={idx} style={{ borderBottom: '1px solid rgba(255,255,255,0.05)' }}>
                                        <td style={{ padding: '12px 16px', color: '#cbd5e1' }}>{new Date(event.timestamp).toLocaleString()}</td>
                                        <td style={{ padding: '12px 16px', color: '#fff' }}>{event.eventType}</td>
                                        <td style={{ padding: '12px 16px', color: '#94a3b8' }}>{event.user}</td>
                                        <td style={{ padding: '12px 16px', color: '#94a3b8' }}>{event.resourceType} : {event.resourceId}</td>
                                        <td style={{ padding: '12px 16px' }}>
                                            <span style={{ 
                                                background: event.result === 'SUCCESS' ? 'rgba(16, 185, 129, 0.1)' : 'rgba(239, 68, 68, 0.1)', 
                                                color: event.result === 'SUCCESS' ? '#10b981' : '#ef4444', 
                                                padding: '2px 8px', borderRadius: '12px', fontSize: '11px', fontWeight: 'bold' 
                                            }}>
                                                {event.result}
                                            </span>
                                        </td>
                                    </tr>
                                )) : (
                                    <tr>
                                        <td colSpan="5" style={{ textAlign: 'center', padding: '30px', color: '#64748b' }}>No audit events found.</td>
                                    </tr>
                                )}
                            </tbody>
                        </table>
                    </div>
                </div>

            </div>
        </MainLayout>
    );
}
