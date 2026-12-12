import React, { useState } from "react";
import {
  FileText, GitBranch, Network, Briefcase, MessageSquare, BarChart3,
  HelpCircle, Zap, GraduationCap, Upload, CheckCircle2,
  ExternalLink, Award, BookOpen, Plus
} from "lucide-react";

const ROLE_OPTIONS = [
  { id: "cloud-security-architect", label: "Cloud Security Architect" },
  { id: "senior-devops", label: "Senior DevOps Engineer" },
  { id: "platform-engineer", label: "Platform Engineer" },
  { id: "sre-lead", label: "SRE Lead" },
];

const PERSONAS = [
  "Cloud Architect",
  "Security Engineer",
  "DevOps Engineer",
  "Recruiter",
];

function StatusPill({ status }) {
  const isVerified = status === "VERIFIED";
  return (
    <span
      className="badge"
      style={{
        background: isVerified ? "rgba(16, 185, 129, 0.16)" : "rgba(245, 158, 11, 0.16)",
        color: isVerified ? "#34d399" : "#fbbf24",
        border: `1px solid ${isVerified ? "rgba(16, 185, 129, 0.35)" : "rgba(245, 158, 11, 0.35)"}`,
        fontSize: 10,
        fontWeight: 700,
        padding: "2px 8px",
        borderRadius: 12,
      }}
    >
      {status}
    </span>
  );
}

export function ResumeLinkedInTab({ resumeData, linkedinData, onUploadResume, onSaveLinkedin, busy }) {
  const [fileName, setFileName] = useState("resume.txt");
  const [resumeText, setResumeText] = useState(
    resumeData?.textPreview ||
      "Senior Cloud Security Engineer with 5 years experience in AWS, IAM, Terraform, Kubernetes, Docker, and Python."
  );
  const [headline, setHeadline] = useState(linkedinData?.headline || "Senior Cloud Security Engineer");
  const [linkedinText, setLinkedinText] = useState(
    "Cloud architecture, AWS IAM security, Terraform IaC, Python automation, CI/CD pipelines."
  );

  const handleFileChange = (e) => {
    const file = e.target.files?.[0];
    if (!file) return;
    setFileName(file.name);
    const reader = new FileReader();
    reader.onload = () => {
      const result = String(reader.result || "");
      onUploadResume({ fileName: file.name, contentBase64: result });
    };
    reader.readAsDataURL(file);
  };

  return (
    <div className="panel-grid">
      <section className="panel">
        <p className="eyebrow">Module P.1</p>
        <h2 className="panel-title">
          <FileText size={18} className="blue" /> Resume Parser (PDF / Textract / Local NLP)
        </h2>
        <div style={{ marginBottom: 12 }}>
          <label
            style={{
              display: "inline-flex", alignItems: "center", gap: 8, padding: "8px 14px",
              borderRadius: 8, background: "var(--surface-2)", border: "1px solid var(--border)",
              color: "var(--text)", fontSize: 12, fontWeight: 600, cursor: "pointer",
            }}
          >
            <Upload size={14} /> Upload Resume File (.txt / .pdf / .docx)
            <input type="file" accept=".txt,.md,.pdf,.docx" onChange={handleFileChange} style={{ display: "none" }} />
          </label>
        </div>
        <textarea
          rows={5}
          value={resumeText}
          onChange={(e) => setResumeText(e.target.value)}
          placeholder="Paste resume summary or experience bullets..."
          style={{
            width: "100%", padding: 12, borderRadius: 8, background: "var(--surface)",
            border: "1px solid var(--border)", color: "var(--text)", fontSize: 13, marginBottom: 12,
          }}
        />
        <button
          type="button"
          disabled={busy}
          className="primary-btn"
          onClick={() => onUploadResume({ fileName, resumeText })}
        >
          {busy ? "Parsing..." : "Parse & Save Resume"}
        </button>

        {resumeData && (
          <div style={{ marginTop: 18, padding: 14, background: "var(--surface-2)", borderRadius: 8, border: "1px solid var(--border)" }}>
            <p style={{ margin: "0 0 8px", fontSize: 12, fontWeight: 700, color: "var(--text)" }}>
              Extracted Signals ({resumeData.parsedSource}) — {resumeData.experienceYears || 0}+ yrs
            </p>
            <div style={{ display: "flex", gap: 6, flexWrap: "wrap" }}>
              {(resumeData.skills || []).map((sk, idx) => (
                <span key={idx} className="badge badge-muted">{sk}</span>
              ))}
            </div>
          </div>
        )}
      </section>

      <section className="panel">
        <p className="eyebrow">Module P.3</p>
        <h2 className="panel-title">
          <Briefcase size={18} className="indigo" /> LinkedIn Profile Paste Ingestion
        </h2>
        <input
          type="text"
          value={headline}
          onChange={(e) => setHeadline(e.target.value)}
          placeholder="LinkedIn Headline"
          style={{
            width: "100%", padding: "9px 12px", borderRadius: 8, background: "var(--surface)",
            border: "1px solid var(--border)", color: "var(--text)", fontSize: 13, marginBottom: 10,
          }}
        />
        <textarea
          rows={4}
          value={linkedinText}
          onChange={(e) => setLinkedinText(e.target.value)}
          placeholder="Paste LinkedIn About/Skills section..."
          style={{
            width: "100%", padding: 12, borderRadius: 8, background: "var(--surface)",
            border: "1px solid var(--border)", color: "var(--text)", fontSize: 13, marginBottom: 12,
          }}
        />
        <button
          type="button"
          disabled={busy}
          className="primary-btn"
          onClick={() => onSaveLinkedin({ headline, linkedinText })}
        >
          Analyze LinkedIn Profile
        </button>

        {linkedinData && (
          <div style={{ marginTop: 18, padding: 14, background: "var(--surface-2)", borderRadius: 8, border: "1px solid var(--border)" }}>
            <div style={{ fontSize: 12, color: "var(--muted)", marginBottom: 6 }}>
              Detected Seniority: <strong style={{ color: "var(--text)" }}>{linkedinData.seniority}</strong>
            </div>
            <div style={{ display: "flex", gap: 6, flexWrap: "wrap" }}>
              {(linkedinData.skills || []).map((sk, idx) => (
                <span key={idx} className="badge badge-amber">{sk}</span>
              ))}
            </div>
          </div>
        )}
      </section>
    </div>
  );
}

export function GithubTab({ githubData, onAnalyzeGithub, busy }) {
  const [username, setUsername] = useState(githubData?.username || "cloudguardian-builder");
  return (
    <section className="panel">
      <p className="eyebrow">Module P.2</p>
      <h2 className="panel-title">
        <GitBranch size={18} className="blue" /> GitHub Engineering &amp; IaC Signal Analyzer
      </h2>
      <div style={{ display: "flex", gap: 10, flexWrap: "wrap", marginBottom: 18 }}>
        <input
          type="text"
          value={username}
          onChange={(e) => setUsername(e.target.value)}
          placeholder="GitHub username"
          style={{
            flex: 1, minWidth: 220, padding: "9px 12px", borderRadius: 8, background: "var(--surface)",
            border: "1px solid var(--border)", color: "var(--text)",
          }}
        />
        <button
          type="button"
          disabled={busy || !username.trim()}
          className="primary-btn"
          onClick={() => onAnalyzeGithub(username.trim())}
        >
          {busy ? "Analyzing..." : "Analyze GitHub Repos"}
        </button>
      </div>

      {githubData ? (
        <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(180px, 1fr))", gap: 12 }}>
          <div style={{ padding: 14, background: "var(--surface-2)", borderRadius: 8 }}>
            <span className="metric-note">DevOps Maturity</span>
            <div style={{ fontSize: 20, fontWeight: 700, color: "var(--green)" }}>{githubData.devopsMaturity}</div>
          </div>
          <div style={{ padding: 14, background: "var(--surface-2)", borderRadius: 8 }}>
            <span className="metric-note">Repositories / Stars</span>
            <div style={{ fontSize: 20, fontWeight: 700 }}>{githubData.repoCount} / {githubData.totalStars}★</div>
          </div>
          <div style={{ padding: 14, background: "var(--surface-2)", borderRadius: 8 }}>
            <span className="metric-note">Commit Consistency</span>
            <div style={{ fontSize: 20, fontWeight: 700, color: "var(--blue)" }}>{githubData.commitConsistencyScore}%</div>
          </div>
          <div style={{ padding: 14, background: "var(--surface-2)", borderRadius: 8 }}>
            <span className="metric-note">Signals Detected</span>
            <div style={{ display: "flex", gap: 6, flexWrap: "wrap", marginTop: 6 }}>
              {githubData.hasIaC && <span className="badge badge-green">IaC</span>}
              {githubData.hasCicd && <span className="badge badge-green">CI/CD</span>}
              {githubData.hasDocker && <span className="badge badge-green">Docker</span>}
            </div>
          </div>
        </div>
      ) : (
        <p className="metric-note">Enter your GitHub username to verify hands-on engineering &amp; DevOps artifacts.</p>
      )}
    </section>
  );
}

export function KnowledgeGraphTab({ knowledgeGraph }) {
  const nodes = knowledgeGraph?.nodes || [];
  const summary = knowledgeGraph?.summary || {};
  return (
    <section className="panel">
      <p className="eyebrow">Module P.4</p>
      <h2 className="panel-title">
        <Network size={18} className="blue" /> Unified Multi-Source Skill Knowledge Graph
      </h2>
      <p className="metric-note" style={{ marginBottom: 16 }}>
        Verified skills backed by AWS CloudTrail / GitHub / Certifications / Labs: <strong className="green">{summary.verifiedCount ?? 0}</strong> |{" "}
        Resume-only unverified claims: <strong className="amber">{summary.claimedUnverifiedCount ?? 0}</strong>
      </p>
      {nodes.length === 0 ? (
        <p className="metric-note">Ingest AWS CloudTrail, Resume, or GitHub signals to construct your skill graph.</p>
      ) : (
        <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fill, minmax(260px, 1fr))", gap: 12 }}>
          {nodes.map((node, idx) => (
            <div key={idx} style={{ padding: 14, background: "var(--surface-2)", borderRadius: 8, border: "1px solid var(--border)" }}>
              <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: 8, marginBottom: 8 }}>
                <strong style={{ fontSize: 14, color: "var(--text)" }}>{node.skill}</strong>
                <StatusPill status={node.status} />
              </div>
              <div style={{ fontSize: 12, color: "var(--muted)", marginBottom: 8 }}>
                Level: <strong style={{ color: "var(--text)" }}>{node.level}</strong> | Confidence: <strong style={{ color: "var(--blue)" }}>{node.confidence}%</strong>
              </div>
              <div style={{ display: "flex", gap: 4, flexWrap: "wrap", marginBottom: 6 }}>
                {(node.sources || []).map((src, sIdx) => (
                  <span key={sIdx} className="badge badge-muted" style={{ fontSize: 10 }}>{src}</span>
                ))}
              </div>
              {(node.evidence || []).slice(0, 2).map((ev, eIdx) => (
                <div key={eIdx} style={{ fontSize: 11, color: "var(--muted)" }}>• {ev}</div>
              ))}
            </div>
          ))}
        </div>
      )}
    </section>
  );
}

export function CareerMatchTab({ careerData, selectedRole, onSelectRole }) {
  const paths = careerData?.career_paths || [];
  return (
    <section className="panel">
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: 12, marginBottom: 16 }}>
        <div>
          <p className="eyebrow">Module P.5 (Knowledge-Graph Backed)</p>
          <h2 className="panel-title no-margin">
            <Briefcase size={18} className="indigo" /> Career Match V2 &amp; Readiness Engine
          </h2>
        </div>
        <select
          value={selectedRole}
          onChange={(e) => onSelectRole(e.target.value)}
          style={{
            padding: "8px 12px", borderRadius: 8, background: "var(--surface)",
            border: "1px solid var(--border)", color: "var(--text)", fontSize: 13,
          }}
        >
          {ROLE_OPTIONS.map((r) => (
            <option key={r.id} value={r.id}>{r.label}</option>
          ))}
        </select>
      </div>

      <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(170px, 1fr))", gap: 12, marginBottom: 18 }}>
        <div style={{ padding: 14, background: "var(--surface-2)", borderRadius: 8 }}>
          <span className="metric-note">Match Score</span>
          <div className="green" style={{ fontSize: 24, fontWeight: 700 }}>{careerData?.matchPercent ?? 0}%</div>
        </div>
        <div style={{ padding: 14, background: "var(--surface-2)", borderRadius: 8 }}>
          <span className="metric-note">Target Salary Range</span>
          <div style={{ fontSize: 17, fontWeight: 700 }}>{careerData?.salaryRange || "—"}</div>
        </div>
        <div style={{ padding: 14, background: "var(--surface-2)", borderRadius: 8 }}>
          <span className="metric-note">Estimated Prep Time</span>
          <div className="amber" style={{ fontSize: 18, fontWeight: 700 }}>{careerData?.prepTimeEstimate || "—"}</div>
        </div>
      </div>

      <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(210px, 1fr))", gap: 12, marginBottom: 18 }}>
        <div style={{ padding: 14, background: "var(--surface-2)", borderRadius: 8 }}>
          <strong style={{ fontSize: 12, color: "#34d399" }}>Verified Strong Skills</strong>
          <div style={{ display: "flex", gap: 6, flexWrap: "wrap", marginTop: 8 }}>
            {(careerData?.strongSkills || []).length > 0
              ? careerData.strongSkills.map((s, idx) => <span key={idx} className="badge badge-green">{s}</span>)
              : <span className="metric-note">No verified matches yet</span>}
          </div>
        </div>
        <div style={{ padding: 14, background: "var(--surface-2)", borderRadius: 8 }}>
          <strong style={{ fontSize: 12, color: "#fbbf24" }}>Unverified / Weak Skills</strong>
          <div style={{ display: "flex", gap: 6, flexWrap: "wrap", marginTop: 8 }}>
            {(careerData?.weakSkills || []).length > 0
              ? careerData.weakSkills.map((s, idx) => <span key={idx} className="badge badge-amber">{s}</span>)
              : <span className="metric-note">None — all claims verified</span>}
          </div>
        </div>
        <div style={{ padding: 14, background: "var(--surface-2)", borderRadius: 8 }}>
          <strong style={{ fontSize: 12, color: "#f87171" }}>Missing Skills</strong>
          <div style={{ display: "flex", gap: 6, flexWrap: "wrap", marginTop: 8 }}>
            {(careerData?.missingSkills || []).length > 0
              ? careerData.missingSkills.map((s, idx) => <span key={idx} className="badge badge-red">{s}</span>)
              : <span className="metric-note">None — full role coverage</span>}
          </div>
        </div>
      </div>

      <div style={{ display: "flex", gap: 10, flexWrap: "wrap", marginBottom: 18 }}>
        {(careerData?.applyLinks || []).map((link, idx) => (
          <a
            key={idx}
            href={link.url}
            target="_blank"
            rel="noopener noreferrer"
            className="primary-btn"
            style={{ textDecoration: "none", display: "inline-flex", alignItems: "center", gap: 6, fontSize: 12, padding: "8px 14px" }}
          >
            <ExternalLink size={13} /> Apply on {link.platform}
          </a>
        ))}
      </div>

      <div style={{ display: "flex", flexDirection: "column", gap: 10 }}>
        {paths.map((p, idx) => (
          <div key={idx} style={{ padding: 12, background: "var(--surface-2)", borderRadius: 8, display: "flex", justifyContent: "space-between", alignItems: "center" }}>
            <div>
              <strong>{p.title}</strong>
              <span style={{ fontSize: 12, color: "var(--muted)", marginLeft: 10 }}>{p.salaryRange || p.salary_range}</span>
            </div>
            <span className="badge badge-green">{p.matchPercent ?? p.match}% match</span>
          </div>
        ))}
      </div>
    </section>
  );
}

export function MentorTab({ mentorSessions, selectedRole, onRunMentor, busy }) {
  const [persona, setPersona] = useState("Security Engineer");
  const [question, setQuestion] = useState("Which gaps should I close first for production cloud security roles?");
  return (
    <section className="panel">
      <p className="eyebrow">Module P.7</p>
      <h2 className="panel-title">
        <MessageSquare size={18} className="blue" /> AI Career Mentor (4 Specialist Personas)
      </h2>
      <div style={{ display: "flex", gap: 8, flexWrap: "wrap", marginBottom: 12 }}>
        {PERSONAS.map((p) => (
          <button
            key={p}
            type="button"
            onClick={() => setPersona(p)}
            style={{
              padding: "7px 14px", borderRadius: 8, cursor: "pointer", fontSize: 12, fontWeight: 600,
              background: persona === p ? "rgba(59, 130, 246, 0.16)" : "var(--surface-2)",
              border: `1px solid ${persona === p ? "rgba(59, 130, 246, 0.5)" : "var(--border)"}`,
              color: persona === p ? "#60a5fa" : "var(--text)",
            }}
          >
            {p}
          </button>
        ))}
      </div>
      <div style={{ display: "flex", gap: 10, marginBottom: 18 }}>
        <input
          type="text"
          value={question}
          onChange={(e) => setQuestion(e.target.value)}
          style={{
            flex: 1, padding: "9px 12px", borderRadius: 8, background: "var(--surface)",
            border: "1px solid var(--border)", color: "var(--text)",
          }}
        />
        <button
          type="button"
          disabled={busy}
          className="primary-btn"
          onClick={() => onRunMentor({ persona, targetRole: selectedRole, question })}
        >
          Ask {persona}
        </button>
      </div>

      <div style={{ display: "flex", flexDirection: "column", gap: 12 }}>
        {(mentorSessions || []).map((s, idx) => (
          <div key={idx} style={{ padding: 14, background: "var(--surface-2)", borderRadius: 8, border: "1px solid var(--border)" }}>
            <div style={{ display: "flex", justifyContent: "space-between", fontSize: 12, marginBottom: 6 }}>
              <span className="badge badge-amber">{s.persona}</span>
              <span style={{ color: "var(--muted)" }}>{s.createdAt}</span>
            </div>
            <p style={{ margin: "0 0 8px", fontSize: 13, lineHeight: 1.5 }}>{s.feedback}</p>
            <ul style={{ margin: 0, paddingLeft: 18, fontSize: 12, color: "var(--muted)" }}>
              {(s.actionItems || []).map((a, aIdx) => <li key={aIdx}>{a}</li>)}
            </ul>
          </div>
        ))}
      </div>
    </section>
  );
}

export function MarketTab({ marketData, role, location, onChangeFilter }) {
  const m = marketData?.market || {};
  return (
    <section className="panel">
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: 12, marginBottom: 16 }}>
        <div>
          <p className="eyebrow">Module P.6 (`cg_market_data`)</p>
          <h2 className="panel-title no-margin">
            <BarChart3 size={18} className="green" /> Cloud Market Intelligence &amp; Compensation Benchmarks
          </h2>
        </div>
        <div style={{ display: "flex", gap: 8 }}>
          <select
            value={role}
            onChange={(e) => onChangeFilter(e.target.value, location)}
            style={{ padding: "8px 12px", borderRadius: 8, background: "var(--surface)", border: "1px solid var(--border)", color: "var(--text)" }}
          >
            {ROLE_OPTIONS.map((r) => <option key={r.id} value={r.id}>{r.label}</option>)}
          </select>
          <select
            value={location}
            onChange={(e) => onChangeFilter(role, e.target.value)}
            style={{ padding: "8px 12px", borderRadius: 8, background: "var(--surface)", border: "1px solid var(--border)", color: "var(--text)" }}
          >
            <option value="US">United States (US)</option>
            <option value="IN">India (IN)</option>
            <option value="EU">Europe (EU)</option>
          </select>
        </div>
      </div>

      <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(180px, 1fr))", gap: 12, marginBottom: 18 }}>
        <div style={{ padding: 14, background: "var(--surface-2)", borderRadius: 8 }}>
          <span className="metric-note">Compensation Band</span>
          <div style={{ fontSize: 17, fontWeight: 700, color: "var(--green)" }}>{m.salaryRange || "—"}</div>
        </div>
        <div style={{ padding: 14, background: "var(--surface-2)", borderRadius: 8 }}>
          <span className="metric-note">YoY Demand Growth</span>
          <div style={{ fontSize: 20, fontWeight: 700, color: "var(--blue)" }}>{m.demandTrendYoY || "—"}</div>
        </div>
        <div style={{ padding: 14, background: "var(--surface-2)", borderRadius: 8 }}>
          <span className="metric-note">Est. Open Roles</span>
          <div style={{ fontSize: 20, fontWeight: 700 }}>{m.openRolesEstimate ?? "—"}</div>
        </div>
      </div>

      <h3 style={{ fontSize: 13, fontWeight: 700, marginBottom: 10 }}>High-ROI Certifications</h3>
      <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(220px, 1fr))", gap: 10 }}>
        {(m.certificationROI || []).map((c, idx) => (
          <div key={idx} style={{ padding: 12, background: "var(--surface-2)", borderRadius: 8, fontSize: 12 }}>
            <div style={{ fontWeight: 700 }}>{c.cert}</div>
            <div style={{ color: "var(--muted)", marginTop: 4 }}>Avg Lift: <strong className="green">{c.avgLift}</strong> | Demand Index: {c.demandIndex}</div>
          </div>
        ))}
      </div>
    </section>
  );
}

export function InterviewPrepTab({ interviewSessions, selectedRole, onGenerateInterview, busy }) {
  const [focusSkill, setFocusSkill] = useState("IAM & Security");
  return (
    <section className="panel">
      <p className="eyebrow">Module P.8</p>
      <h2 className="panel-title">
        <HelpCircle size={18} className="amber" /> Tailored Interview Prep Simulator (STAR + Technical + System Design)
      </h2>
      <div style={{ display: "flex", gap: 10, flexWrap: "wrap", marginBottom: 18 }}>
        <input
          type="text"
          value={focusSkill}
          onChange={(e) => setFocusSkill(e.target.value)}
          placeholder="Focus skill (e.g. Terraform, IAM, Kubernetes)"
          style={{ flex: 1, minWidth: 200, padding: "9px 12px", borderRadius: 8, background: "var(--surface)", border: "1px solid var(--border)", color: "var(--text)" }}
        />
        <button
          type="button"
          disabled={busy}
          className="primary-btn"
          onClick={() => onGenerateInterview({ targetRole: selectedRole, focusSkill })}
        >
          {busy ? "Generating..." : "Generate Interview Set"}
        </button>
      </div>

      {(interviewSessions || []).length === 0 ? (
        <p className="metric-note">Generate a tailored interview pack to practice STAR, deep-dive technical, and system design questions.</p>
      ) : (
        <div style={{ display: "flex", flexDirection: "column", gap: 14 }}>
          {interviewSessions.map((sess, idx) => (
            <div key={idx} style={{ padding: 14, background: "var(--surface-2)", borderRadius: 8, border: "1px solid var(--border)" }}>
              <div style={{ fontSize: 12, color: "var(--muted)", marginBottom: 10 }}>
                Role: <strong style={{ color: "var(--text)" }}>{sess.targetRole}</strong> | Focus: {sess.focusSkill} | {sess.createdAt}
              </div>
              <div style={{ display: "flex", flexDirection: "column", gap: 10 }}>
                {(sess.questions || []).map((q, qIdx) => (
                  <div key={qIdx} style={{ padding: 10, background: "var(--surface)", borderRadius: 6 }}>
                    <span className="badge badge-amber" style={{ marginBottom: 6 }}>{q.category}</span>
                    <div style={{ fontSize: 13, fontWeight: 600, marginBottom: 4 }}>{q.question}</div>
                    <div style={{ fontSize: 11, color: "var(--muted)" }}>Rubric: {q.rubric}</div>
                  </div>
                ))}
              </div>
            </div>
          ))}
        </div>
      )}
    </section>
  );
}

export function GrowthLoopTab({ knowledgeGraph, careerData, onVerifyGrowth, busy }) {
  const unverifiedNodes = (knowledgeGraph?.nodes || []).filter((n) => n.status === "CLAIMED_UNVERIFIED");
  const missing = careerData?.missingSkills || [];
  const targets = Array.from(new Set([...unverifiedNodes.map((n) => n.skill), ...missing, "Terraform", "Docker"]));

  return (
    <section className="panel">
      <p className="eyebrow">Module P.9</p>
      <h2 className="panel-title">
        <Zap size={18} className="amber" /> Growth Verification Loop (Close Claimed &amp; Missing Skill Gaps)
      </h2>
      <p className="metric-note" style={{ marginBottom: 16 }}>
        Complete a verification check on unverified or missing skills to promote them to <strong>VERIFIED</strong> and raise your Career Match score immediately.
      </p>
      <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fill, minmax(240px, 1fr))", gap: 12 }}>
        {targets.map((skill, idx) => {
          const isClaimed = unverifiedNodes.some((n) => n.skill === skill);
          return (
            <div key={idx} style={{ padding: 14, background: "var(--surface-2)", borderRadius: 8, border: "1px solid var(--border)", display: "flex", flexDirection: "column", justifyContent: "space-between", gap: 10 }}>
              <div>
                <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
                  <strong style={{ fontSize: 14 }}>{skill}</strong>
                  {isClaimed && <span className="badge badge-amber">CLAIMED_UNVERIFIED</span>}
                </div>
                <p style={{ fontSize: 12, color: "var(--muted)", marginTop: 6 }}>
                  Hands-on validation lab + security posture verification.
                </p>
              </div>
              <button
                type="button"
                disabled={busy}
                className="primary-btn"
                style={{ fontSize: 12, padding: "8px 12px" }}
                onClick={() => onVerifyGrowth(skill)}
              >
                <CheckCircle2 size={13} /> Verify Growth
              </button>
            </div>
          );
        })}
      </div>
    </section>
  );
}

export function RoadmapCertsTab({ roadmapData, certs, onAddCert, busy }) {
  const [certName, setCertName] = useState("");
  const [provider, setProvider] = useState("AWS");
  const velocity = roadmapData?.basedOnVelocity || {};
  const courses = roadmapData?.recommendations || [];

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 20 }}>
      <section className="panel">
        <p className="eyebrow">Module P.10 (Pace: {velocity.paceStatus || "STEADY"})</p>
        <h2 className="panel-title">
          <GraduationCap size={18} className="blue" /> 3-Cadence Rolling Cloud Roadmap
        </h2>
        <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(240px, 1fr))", gap: 14 }}>
          <div style={{ padding: 14, background: "var(--surface-2)", borderRadius: 8 }}>
            <strong style={{ fontSize: 12, color: "#60a5fa" }}>DAILY DRILLS</strong>
            {(roadmapData?.daily || []).map((d, idx) => (
              <div key={idx} style={{ fontSize: 12, marginTop: 8, paddingTop: 8, borderTop: "1px solid var(--border)" }}>
                <div style={{ fontWeight: 600 }}>{d.title}</div>
                <div style={{ color: "var(--muted)" }}>{d.estimatedMinutes} min | {d.priority}</div>
              </div>
            ))}
          </div>
          <div style={{ padding: 14, background: "var(--surface-2)", borderRadius: 8 }}>
            <strong style={{ fontSize: 12, color: "#34d399" }}>WEEKLY FOCUS</strong>
            {(roadmapData?.weekly || []).map((w, idx) => (
              <div key={idx} style={{ fontSize: 12, marginTop: 8, paddingTop: 8, borderTop: "1px solid var(--border)" }}>
                <div style={{ fontWeight: 600 }}>{w.focus}</div>
                <div style={{ color: "var(--muted)" }}>{w.deliverable}</div>
              </div>
            ))}
          </div>
          <div style={{ padding: 14, background: "var(--surface-2)", borderRadius: 8 }}>
            <strong style={{ fontSize: 12, color: "#fbbf24" }}>MONTHLY MILESTONES</strong>
            {(roadmapData?.monthly || []).map((m, idx) => (
              <div key={idx} style={{ fontSize: 12, marginTop: 8, paddingTop: 8, borderTop: "1px solid var(--border)" }}>
                <div style={{ fontWeight: 600 }}>{m.theme}</div>
                <div style={{ color: "var(--muted)" }}>{m.milestone}</div>
              </div>
            ))}
          </div>
        </div>
      </section>

      <section className="panel">
        <p className="eyebrow">Module P.13</p>
        <h2 className="panel-title">
          <Award size={18} className="amber" /> Certifications Tracker &amp; Recommended Courses
        </h2>
        <div style={{ display: "flex", gap: 10, flexWrap: "wrap", marginBottom: 14 }}>
          <input
            type="text"
            value={certName}
            onChange={(e) => setCertName(e.target.value)}
            placeholder="e.g. AWS Certified Security - Specialty"
            style={{ flex: 1, minWidth: 220, padding: "8px 12px", borderRadius: 8, background: "var(--surface)", border: "1px solid var(--border)", color: "var(--text)" }}
          />
          <select
            value={provider}
            onChange={(e) => setProvider(e.target.value)}
            style={{ padding: "8px 12px", borderRadius: 8, background: "var(--surface)", border: "1px solid var(--border)", color: "var(--text)" }}
          >
            <option value="AWS">AWS</option>
            <option value="HashiCorp">HashiCorp</option>
            <option value="CNCF">CNCF</option>
          </select>
          <button
            type="button"
            disabled={busy || !certName.trim()}
            className="primary-btn"
            onClick={() => {
              onAddCert({ name: certName.trim(), provider, status: "EARNED" });
              setCertName("");
            }}
          >
            <Plus size={14} /> Add Certification
          </button>
        </div>

        {(certs || []).length > 0 && (
          <div style={{ display: "flex", gap: 8, flexWrap: "wrap", marginBottom: 16 }}>
            {certs.map((c, idx) => (
              <span key={idx} className="badge badge-green">✓ {c.name} ({c.provider})</span>
            ))}
          </div>
        )}

        <div className="roadmap-timeline">
          {courses.map((course, i) => (
            <div key={i} className="roadmap-step">
              <div className="roadmap-marker">{i + 1}</div>
              <div className="roadmap-card">
                <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start", gap: 10, marginBottom: 6 }}>
                  <h3 style={{ fontWeight: 700, fontSize: 15, color: "var(--text)", display: "flex", alignItems: "center", gap: 8 }}>
                    <BookOpen size={15} className="blue" /> {course.title}
                  </h3>
                  <span className="badge badge-muted">{course.provider}</span>
                </div>
                <p style={{ fontSize: 12, color: "var(--muted)", marginBottom: 10 }}>
                  Duration: {course.duration} | ROI: {course.metadata?.roi ?? "8"}/10 | Salary Impact: {course.metadata?.salary_impact ?? "High"}
                </p>
                <button
                  type="button"
                  className="primary-btn"
                  style={{ padding: "6px 14px", fontSize: 12 }}
                  onClick={() => window.open(course.url || "#", "_blank", "noopener,noreferrer")}
                >
                  <ExternalLink size={12} /> Enroll Now
                </button>
              </div>
            </div>
          ))}
        </div>
      </section>
    </div>
  );
}
