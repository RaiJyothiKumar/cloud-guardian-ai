import { useCallback, useEffect, useState } from "react";
import MainLayout from "../layouts/MainLayout";
import {
  TrendingUp, Award, Flame, ShieldCheck
} from "lucide-react";
import { Radar, RadarChart, PolarGrid, PolarAngleAxis, PolarRadiusAxis, ResponsiveContainer } from "recharts";
import { ProfileSkeleton } from "../components/Skeleton";
import { API_BASE as API } from "../config/api";
import { toast } from "../components/Toast";
import {
  ResumeLinkedInTab,
  GithubTab,
  KnowledgeGraphTab,
  CareerMatchTab,
  MentorTab,
  MarketTab,
  InterviewPrepTab,
  GrowthLoopTab,
  RoadmapCertsTab,
} from "../components/CareerCommandPanels";

const PROFILE_TABS = [
  { id: "overview", label: "Overview" },
  { id: "resume", label: "Resume" },
  { id: "github", label: "GitHub" },
  { id: "knowledge-graph", label: "Knowledge Graph" },
  { id: "career-match", label: "Career Match" },
  { id: "mentor", label: "Mentor" },
  { id: "market", label: "Market" },
  { id: "interview-prep", label: "Interview Prep" },
  { id: "growth-loop", label: "Growth Loop" },
  { id: "roadmap", label: "Roadmap" },
];

async function apiJson(path, options = {}) {
  const token = localStorage.getItem("token") || "";
  const res = await fetch(`${API}${path}`, {
    ...options,
    headers: {
      "Content-Type": "application/json",
      Authorization: `Bearer ${token}`,
      ...(options.headers || {}),
    },
  });
  const raw = await res.json().catch(() => ({}));
  const data = typeof raw.body === "string" ? JSON.parse(raw.body) : raw.body || raw;
  return { ok: res.ok, data };
}

function Profile() {
  const [activeTab, setActiveTab] = useState("overview");
  const [skills, setSkills] = useState([]);
  const [maturity, setMaturity] = useState("Novice");
  const [careerData, setCareerData] = useState(null);
  const [knowledgeGraph, setKnowledgeGraph] = useState(null);
  const [learningProgress, setLearningProgress] = useState(null);
  const [roadmapData, setRoadmapData] = useState(null);
  const [resumeData, setResumeData] = useState(null);
  const [githubData, setGithubData] = useState(null);
  const [linkedinData, setLinkedinData] = useState(null);
  const [mentorSessions, setMentorSessions] = useState([]);
  const [interviewSessions, setInterviewSessions] = useState([]);
  const [certs, setCerts] = useState([]);
  const [marketData, setMarketData] = useState(null);
  const [selectedRole, setSelectedRole] = useState("cloud-security-architect");
  const [marketLocation, setMarketLocation] = useState("US");
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState(false);

  const loadAll = useCallback(async (roleArg = selectedRole, locArg = marketLocation) => {
    try {
      setError(false);
      const user = JSON.parse(localStorage.getItem("cg_user") || "{}");
      const email = String(user.email || localStorage.getItem("email") || "").toLowerCase().trim();
      const token = localStorage.getItem("token");
      if (!email || !token) {
        setError(true);
        setLoading(false);
        return;
      }

      const [sk, car, kg, lp, rm, resInfo, mnt, intSess, certRes, mkt] = await Promise.all([
        apiJson(`/skills?userId=${encodeURIComponent(email)}`),
        apiJson(`/career?targetRole=${encodeURIComponent(roleArg)}&location=${encodeURIComponent(locArg)}`),
        apiJson("/profile/knowledge-graph"),
        apiJson("/profile/learning-progress"),
        apiJson(`/profile/roadmap?targetRole=${encodeURIComponent(roleArg)}`),
        apiJson("/profile/resume"),
        apiJson("/profile/mentor-session"),
        apiJson("/profile/interview-sessions"),
        apiJson("/profile/certifications"),
        apiJson(`/market/intelligence?targetRole=${encodeURIComponent(roleArg)}&location=${encodeURIComponent(locArg)}`),
      ]);

      if (!sk.ok && !car.ok && !kg.ok) {
        setError(true);
      }
      if (sk.ok) {
        setSkills(sk.data.skills || []);
        setMaturity(sk.data.maturity || "Novice");
      }
      if (car.ok) setCareerData(car.data);
      if (kg.ok) setKnowledgeGraph(kg.data);
      if (lp.ok) setLearningProgress(lp.data);
      if (rm.ok) setRoadmapData(rm.data);
      if (resInfo.ok) {
        setResumeData(resInfo.data.resumeData || null);
        if (resInfo.data.githubData) setGithubData(resInfo.data.githubData);
        if (resInfo.data.linkedinData) setLinkedinData(resInfo.data.linkedinData);
      }
      if (mnt.ok) setMentorSessions(mnt.data.sessions || []);
      if (intSess.ok) setInterviewSessions(intSess.data.sessions || []);
      if (certRes.ok) setCerts(certRes.data.certifications || []);
      if (mkt.ok) setMarketData(mkt.data);
    } catch (_) {
      setError(true);
    } finally {
      setLoading(false);
    }
  }, [selectedRole, marketLocation]);

  useEffect(() => {
    loadAll();
  }, [loadAll]);

  const handleUploadResume = async (payload) => {
    setBusy(true);
    const { ok, data } = await apiJson("/profile/resume", { method: "POST", body: JSON.stringify(payload) });
    if (ok) {
      setResumeData(data.resumeData);
      toast.success("Resume Parsed", `${(data.resumeData?.skills || []).length} skills indexed into Knowledge Graph.`);
      await loadAll();
    } else {
      toast.error("Resume Failed", data.message || "Could not parse resume.");
    }
    setBusy(false);
  };

  const handleSaveLinkedin = async (payload) => {
    setBusy(true);
    const { ok, data } = await apiJson("/profile/linkedin", { method: "POST", body: JSON.stringify(payload) });
    if (ok) {
      setLinkedinData(data.linkedinData);
      toast.success("LinkedIn Analyzed", `Detected seniority: ${data.linkedinData?.seniority || "Associate"}`);
      await loadAll();
    } else {
      toast.error("LinkedIn Failed", data.message || "Could not parse profile.");
    }
    setBusy(false);
  };

  const handleAnalyzeGithub = async (username) => {
    setBusy(true);
    const { ok, data } = await apiJson("/profile/github", { method: "POST", body: JSON.stringify({ githubUsername: username }) });
    if (ok) {
      setGithubData(data.githubData);
      toast.success("GitHub Synced", `${data.githubData?.repoCount ?? 0} repositories evaluated.`);
      await loadAll();
    } else {
      toast.error("GitHub Failed", data.message || "Unable to analyze GitHub.");
    }
    setBusy(false);
  };

  const handleRunMentor = async (payload) => {
    setBusy(true);
    const { ok, data } = await apiJson("/profile/mentor-session", { method: "POST", body: JSON.stringify(payload) });
    if (ok && data.session) {
      setMentorSessions((prev) => [data.session, ...prev]);
      toast.success(`${data.session.persona} Replied`, "Coaching guidance saved.");
    } else {
      toast.error("Mentor Error", data.message || "Unable to start mentor session.");
    }
    setBusy(false);
  };

  const handleGenerateInterview = async (payload) => {
    setBusy(true);
    const { ok, data } = await apiJson("/profile/interview-prep", { method: "POST", body: JSON.stringify(payload) });
    if (ok && data.session) {
      setInterviewSessions((prev) => [data.session, ...prev]);
      toast.success("Interview Pack Ready", "Generated STAR, Technical, and System Design questions.");
    } else {
      toast.error("Interview Error", data.message || "Unable to generate interview prep.");
    }
    setBusy(false);
  };

  const handleVerifyGrowth = async (skill) => {
    setBusy(true);
    const { ok, data } = await apiJson(`/profile/verify-growth?skill=${encodeURIComponent(skill)}`, {
      method: "POST",
      body: JSON.stringify({ skill }),
    });
    if (ok) {
      toast.success("Skill Verified", `${data.skill} promoted to VERIFIED. Career score: ${data.careerScore}%`);
      await loadAll();
    } else {
      toast.error("Verification Failed", data.message || "Unable to verify skill.");
    }
    setBusy(false);
  };

  const handleAddCert = async (payload) => {
    setBusy(true);
    const { ok, data } = await apiJson("/profile/certifications", { method: "POST", body: JSON.stringify(payload) });
    if (ok) {
      setCerts(data.certifications || []);
      toast.success("Certification Added", payload.name);
      await loadAll();
    } else {
      toast.error("Certification Failed", data.message || "Unable to add certification.");
    }
    setBusy(false);
  };

  const handleSelectRole = async (role) => {
    setSelectedRole(role);
    await loadAll(role, marketLocation);
  };

  const handleMarketFilter = async (role, loc) => {
    setSelectedRole(role);
    setMarketLocation(loc);
    const { ok, data } = await apiJson(`/market/intelligence?targetRole=${encodeURIComponent(role)}&location=${encodeURIComponent(loc)}`);
    if (ok) setMarketData(data);
  };

  if (loading) {
    return (
      <MainLayout active="profile">
        <ProfileSkeleton />
      </MainLayout>
    );
  }

  if (error) {
    return (
      <MainLayout active="profile">
        <div className="page-loader">
          <div className="panel loader-card" style={{ borderColor: "var(--red-border)" }}>
            <Award size={34} className="red" style={{ margin: "0 auto 4px" }} />
            <h2 style={{ color: "var(--red-soft)" }}>Profile Unavailable</h2>
            <p className="metric-note">Unable to load skills intelligence data. Please sign in and retry.</p>
          </div>
        </div>
      </MainLayout>
    );
  }

  const achievements = learningProgress?.achievements || [];
  const careerScore = learningProgress?.careerScore ?? careerData?.matchPercent ?? 0;

  return (
    <MainLayout active="profile">
      {/* ── Header ──────────────────────────────── */}
      <header className="page-header" style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-end", flexWrap: "wrap", gap: 16 }}>
        <div>
          <p className="eyebrow">Career Command Center (Module P.1–P.13)</p>
          <h1 className="page-title">Skills Intel</h1>
          <p className="page-copy">
            Multi-source Knowledge Graph combining AWS CloudTrail, GitHub engineering telemetry, resume signals, market benchmarks, and verified growth labs.
          </p>
        </div>
        <div style={{ display: "flex", gap: 12, flexWrap: "wrap" }}>
          <div style={{ display: "flex", alignItems: "center", gap: 10, padding: "10px 14px", background: "var(--surface-2)", borderRadius: 10, border: "1px solid var(--border)" }}>
            <TrendingUp size={20} className="green" />
            <div>
              <div style={{ fontSize: 17, fontWeight: 700, color: "var(--text)" }}>{careerScore}%</div>
              <div style={{ fontSize: 10, color: "var(--muted)", fontWeight: 600, textTransform: "uppercase" }}>Career Score</div>
            </div>
          </div>
          <div style={{ display: "flex", alignItems: "center", gap: 10, padding: "10px 14px", background: "var(--surface-2)", borderRadius: 10, border: "1px solid var(--border)" }}>
            <Flame size={20} className="amber" />
            <div>
              <div style={{ fontSize: 17, fontWeight: 700, color: "var(--text)" }}>{maturity}</div>
              <div style={{ fontSize: 10, color: "var(--muted)", fontWeight: 600, textTransform: "uppercase" }}>Maturity</div>
            </div>
          </div>
        </div>
      </header>

      {/* ── 10-Tab Career Command Navigation ────── */}
      <div style={{ display: "flex", gap: 8, flexWrap: "wrap", marginBottom: 22 }}>
        {PROFILE_TABS.map((tab) => {
          const isSelected = activeTab === tab.id;
          return (
            <button
              key={tab.id}
              type="button"
              onClick={() => setActiveTab(tab.id)}
              style={{
                padding: "8px 13px",
                borderRadius: "var(--radius)",
                border: `1px solid ${isSelected ? "rgba(59, 130, 246, 0.55)" : "var(--border)"}`,
                background: isSelected ? "rgba(59, 130, 246, 0.16)" : "var(--surface)",
                color: isSelected ? "#60a5fa" : "var(--muted)",
                fontWeight: isSelected ? 700 : 600,
                fontSize: 12,
                cursor: "pointer",
              }}
            >
              {tab.label}
            </button>
          );
        })}
      </div>

      {/* ── Active Tab Body ─────────────────────── */}
      {activeTab === "overview" && (
        <>
          <section className="panel-grid" style={{ marginBottom: 24 }}>
            <div className="panel" style={{ display: "flex", flexDirection: "column" }}>
              <h2 className="panel-title">
                <TrendingUp size={18} className="blue" /> Cloud Competencies Radar
              </h2>
              {skills.length === 0 ? (
                <div className="empty-state" style={{ minHeight: 120, flex: 1 }}>
                  <p className="metric-note">No AWS skill telemetry recorded yet.</p>
                </div>
              ) : (
                <div style={{ width: "100%", height: 290, marginTop: 10 }}>
                  <ResponsiveContainer minWidth={1}>
                    <RadarChart cx="50%" cy="50%" outerRadius="75%" data={skills}>
                      <PolarGrid stroke="var(--border)" />
                      <PolarAngleAxis dataKey="skill" tick={{ fill: "var(--muted)", fontSize: 11 }} />
                      <PolarRadiusAxis angle={30} domain={[0, 100]} tick={{ fill: "var(--muted)", fontSize: 10 }} />
                      <Radar name="Score" dataKey="score" stroke="var(--blue)" fill="var(--blue)" fillOpacity={0.5} />
                    </RadarChart>
                  </ResponsiveContainer>
                </div>
              )}
            </div>

            <div className="panel">
              <h2 className="panel-title">
                <ShieldCheck size={18} className="green" /> Verification &amp; Growth Telemetry
              </h2>
              <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 12, marginBottom: 16 }}>
                <div style={{ padding: 14, background: "var(--surface-2)", borderRadius: 8 }}>
                  <span className="metric-note">Verified Skills</span>
                  <div className="green" style={{ fontSize: 22, fontWeight: 700 }}>{knowledgeGraph?.summary?.verifiedCount ?? 0}</div>
                </div>
                <div style={{ padding: 14, background: "var(--surface-2)", borderRadius: 8 }}>
                  <span className="metric-note">Claimed (Unverified)</span>
                  <div className="amber" style={{ fontSize: 22, fontWeight: 700 }}>{knowledgeGraph?.summary?.claimedUnverifiedCount ?? 0}</div>
                </div>
                <div style={{ padding: 14, background: "var(--surface-2)", borderRadius: 8 }}>
                  <span className="metric-note">Growth Streak</span>
                  <div style={{ fontSize: 22, fontWeight: 700 }}>{learningProgress?.growthStreakDays ?? 1}d</div>
                </div>
                <div style={{ padding: 14, background: "var(--surface-2)", borderRadius: 8 }}>
                  <span className="metric-note">Best Match ({careerData?.targetRoleTitle || "Target"})</span>
                  <div className="blue" style={{ fontSize: 22, fontWeight: 700 }}>{careerData?.matchPercent ?? 0}%</div>
                </div>
              </div>
              <p className="metric-note">
                Certifications: {learningProgress?.certsCount ?? certs.length} | Interview Sets: {learningProgress?.interviewCount ?? interviewSessions.length} | Mentor Chats: {learningProgress?.mentorCount ?? mentorSessions.length}
              </p>
            </div>
          </section>

          <section className="panel">
            <h2 className="panel-title">
              <Award size={18} className="amber" /> Verified Achievements Engine (P.12)
            </h2>
            <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fill, minmax(210px, 1fr))", gap: 12 }}>
              {achievements.map((ach, idx) => (
                <div
                  key={idx}
                  style={{
                    padding: 14,
                    border: `1px solid ${ach.earned ? "rgba(16, 185, 129, 0.45)" : "var(--border)"}`,
                    borderRadius: 10,
                    background: "var(--surface-2)",
                    opacity: ach.earned ? 1 : 0.6,
                  }}
                >
                  <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 6 }}>
                    <span className={`badge ${ach.rarity === "EPIC" ? "badge-red" : ach.rarity === "RARE" ? "badge-amber" : "badge-green"}`}>
                      {ach.rarity}
                    </span>
                    <span style={{ fontSize: 11, fontWeight: 700, color: ach.earned ? "#34d399" : "var(--muted)" }}>
                      {ach.earned ? "EARNED" : "LOCKED"}
                    </span>
                  </div>
                  <div style={{ fontWeight: 700, fontSize: 13, marginBottom: 4 }}>{ach.title}</div>
                  <div style={{ fontSize: 11, color: "var(--muted)" }}>{ach.criteria}</div>
                </div>
              ))}
            </div>
          </section>
        </>
      )}

      {activeTab === "resume" && (
        <ResumeLinkedInTab
          resumeData={resumeData}
          linkedinData={linkedinData}
          onUploadResume={handleUploadResume}
          onSaveLinkedin={handleSaveLinkedin}
          busy={busy}
        />
      )}

      {activeTab === "github" && (
        <GithubTab githubData={githubData} onAnalyzeGithub={handleAnalyzeGithub} busy={busy} />
      )}

      {activeTab === "knowledge-graph" && (
        <KnowledgeGraphTab knowledgeGraph={knowledgeGraph} />
      )}

      {activeTab === "career-match" && (
        <CareerMatchTab careerData={careerData} selectedRole={selectedRole} onSelectRole={handleSelectRole} />
      )}

      {activeTab === "mentor" && (
        <MentorTab mentorSessions={mentorSessions} selectedRole={selectedRole} onRunMentor={handleRunMentor} busy={busy} />
      )}

      {activeTab === "market" && (
        <MarketTab marketData={marketData} role={selectedRole} location={marketLocation} onChangeFilter={handleMarketFilter} />
      )}

      {activeTab === "interview-prep" && (
        <InterviewPrepTab
          interviewSessions={interviewSessions}
          selectedRole={selectedRole}
          onGenerateInterview={handleGenerateInterview}
          busy={busy}
        />
      )}

      {activeTab === "growth-loop" && (
        <GrowthLoopTab
          knowledgeGraph={knowledgeGraph}
          careerData={careerData}
          onVerifyGrowth={handleVerifyGrowth}
          busy={busy}
        />
      )}

      {activeTab === "roadmap" && (
        <RoadmapCertsTab roadmapData={roadmapData} certs={certs} onAddCert={handleAddCert} busy={busy} />
      )}
    </MainLayout>
  );
}

export default Profile;
