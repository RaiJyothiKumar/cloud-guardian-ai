import { useEffect, useState } from "react";
import MainLayout from "../layouts/MainLayout";
import {
  TrendingUp, Briefcase, GraduationCap,
  DollarSign, Award, Target, BookOpen, ExternalLink
} from "lucide-react";
import { Radar, RadarChart, PolarGrid, PolarAngleAxis, PolarRadiusAxis, ResponsiveContainer } from 'recharts';
import { ProfileSkeleton } from "../components/Skeleton";

const API = "https://zbh7jvxzl8.execute-api.us-east-1.amazonaws.com/prod";

function Profile() {
  const [skills,      setSkills]      = useState([]);
  const [careerPaths, setCareerPaths] = useState([]);
  const [roadmap,     setRoadmap]     = useState([]);
  const [achievements, setAchievements] = useState([]);
  const [maturity,    setMaturity]    = useState("Novice");
  const [loading,     setLoading]     = useState(true);
  const [error,       setError]       = useState(false);

  useEffect(() => {
    const load = async () => {
      try {
        setLoading(true);
        setError(false);

        const user  = JSON.parse(localStorage.getItem("cg_user") || "{}");
        const token = localStorage.getItem("token");
        const email = user.email;

        if (!email || !token) { setError(true); setLoading(false); return; }

        const headers = { "Content-Type": "application/json", Authorization: `Bearer ${token}` };

        const [resSkills, resCareer, resRoadmap] = await Promise.all([
          fetch(`${API}/skills?userId=${email}`, { headers }).then(r => r.json()),
          fetch(`${API}/career?userId=${email}`, { headers }).then(r => r.json()),
          fetch(`${API}/roadmap`,                { headers }).then(r => r.json()),
        ]);

        setSkills(resSkills.skills              || []);
        setAchievements(resSkills.achievements  || []);
        setMaturity(resSkills.maturity          || "Novice");
        setCareerPaths(resCareer.career_paths   || []);
        setRoadmap(resRoadmap.recommendations   || []);
      } catch {
        setError(true);
      } finally {
        setLoading(false);
      }
    };
    load();
  }, []);

  if (loading) return (
    <MainLayout active="profile">
      <ProfileSkeleton />
    </MainLayout>
  );

  if (error) return (
    <MainLayout active="profile">
      <div className="page-loader">
        <div className="panel loader-card" style={{ borderColor: "var(--red-border)" }}>
          <Award size={34} className="red" style={{ margin: "0 auto 4px" }} />
          <h2 style={{ color: "var(--red-soft)" }}>Profile Unavailable</h2>
          <p className="metric-note">Unable to load skills data. Please try again later.</p>
        </div>
      </div>
    </MainLayout>
  );

  return (
    <MainLayout active="profile">

      {/* ── Header ──────────────────────────────── */}
      <header className="page-header" style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-end", flexWrap: "wrap", gap: 16 }}>
        <div>
          <p className="eyebrow">Career Intelligence</p>
          <h1 className="page-title">Skills Intel</h1>
          <p className="page-copy">
            AI-driven analysis of your cloud infrastructure experience mapped to industry career paths,
            salary benchmarks, and personalised learning recommendations.
          </p>
        </div>
        <div style={{ display: "flex", alignItems: "center", gap: 12, padding: "10px 16px", background: "var(--surface-2)", borderRadius: 10, border: "1px solid var(--border)" }}>
           <TrendingUp size={24} className="amber" />
           <div>
             <div style={{ fontSize: 18, fontWeight: 700, color: "var(--text)", lineHeight: 1.1 }}>{maturity}</div>
             <div style={{ fontSize: 11, color: "var(--muted)", fontWeight: 600, textTransform: "uppercase" }}>Operational Maturity</div>
           </div>
        </div>
      </header>

      {/* ── Skills + Career Paths ────────────────── */}
      <section className="panel-grid" style={{ marginBottom: 24 }}>

        {/* Cloud Skills */}
        <div className="panel" style={{ display: "flex", flexDirection: "column" }}>
          <h2 className="panel-title">
            <TrendingUp size={18} className="blue" /> Cloud Competencies
          </h2>

          {skills.length === 0 ? (
            <div className="empty-state" style={{ minHeight: 120, flex: 1 }}>
              <p className="metric-note">No skills data available.</p>
            </div>
          ) : (
            <div style={{ width: "100%", height: 300, marginTop: 10 }}>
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

        {/* Career Paths */}
        <div className="panel" style={{ display: "flex", flexDirection: "column" }}>
          <h2 className="panel-title">
            <Briefcase size={18} className="indigo" /> Career Path Matches
          </h2>

          {careerPaths.length === 0 ? (
            <div className="empty-state" style={{ minHeight: 120, flex: 1 }}>
              <p className="metric-note">No career path data available.</p>
            </div>
          ) : (
            <div style={{ display: "flex", flexDirection: "column", gap: 14 }}>
              {careerPaths.map((path, i) => (
                <div key={i} style={{ background: "var(--surface-2)", border: "1px solid var(--border)", borderRadius: "var(--radius)", padding: "16px 18px" }}>
                  <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start", gap: 12, marginBottom: 10 }}>
                    <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
                      <Target size={15} className="indigo" style={{ flexShrink: 0 }} />
                      <span style={{ fontWeight: 700, fontSize: 14, color: "var(--text)" }}>{path.title}</span>
                    </div>
                    <div style={{ display: "flex", gap: 6 }}>
                        <span className="badge badge-green" style={{ flexShrink: 0 }}>{path.match}% match</span>
                        {path.readiness && <span className={`badge ${path.readiness === 'High' ? 'badge-amber' : 'badge-muted'}`} style={{ flexShrink: 0 }}>{path.readiness} Readiness</span>}
                    </div>
                  </div>

                  <div className="progress-bar" style={{ marginBottom: 10 }}>
                    <div
                      className="progress-fill"
                      style={{
                        width: `${path.match}%`,
                        background: `linear-gradient(90deg, var(--green), var(--blue))`,
                      }}
                    />
                  </div>

                  <div style={{ display: "flex", alignItems: "center", gap: 6, fontSize: 13, color: "var(--text-2)" }}>
                    <DollarSign size={13} className="green" />
                    <span>Salary: <strong style={{ color: "var(--text)" }}>{path.salary_range}</strong></span>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      </section>

      {/* ── Badge Showcase ─────────────────────────── */}
      <section className="panel" style={{ marginBottom: 24 }}>
        <h2 className="panel-title">
          <Award size={18} className="amber" /> Achievements
        </h2>
        <p className="metric-note" style={{ marginBottom: 16 }}>
          Unlock badges by completing cloud automation tasks and maintaining strong security postures.
        </p>
        <div style={{ display: "flex", gap: 16, flexWrap: "wrap" }}>
          {achievements.length === 0 ? (
            <p className="metric-note">Keep building on AWS to unlock operational achievements!</p>
          ) : (
            achievements.map((ach, i) => (
              <div key={i} className="badge-card" style={{ flex: "1 1 120px", padding: 16, border: "1px solid var(--border)", borderRadius: 10, textAlign: "center", background: "var(--surface-2)" }}>
                <Award size={32} className="green" style={{ margin: "0 auto 8px" }} />
                <p style={{ fontSize: 13, fontWeight: 600, color: "var(--text)" }}>{ach}</p>
              </div>
            ))
          )}
        </div>
      </section>

      {/* ── Learning Roadmap ─────────────────────── */}
      <section className="panel">
        <h2 className="panel-title">
          <GraduationCap size={18} className="blue" /> Learning Roadmap
        </h2>
        <p className="metric-note" style={{ marginBottom: 28 }}>
          Recommended courses to bridge skill gaps and accelerate career progression.
        </p>

        {roadmap.length === 0 ? (
          <div className="empty-state" style={{ minHeight: 120 }}>
            <p className="metric-note">No roadmap recommendations available.</p>
          </div>
        ) : (
          <div className="roadmap-timeline">
            {roadmap.map((course, i) => (
              <div key={i} className="roadmap-step">
                <div className="roadmap-marker">{i + 1}</div>

                <div className="roadmap-card">
                  <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start", flexWrap: "wrap", gap: 10, marginBottom: 8 }}>
                    <h3 style={{ fontWeight: 700, fontSize: 15, color: "var(--text)", display: "flex", alignItems: "center", gap: 8 }}>
                      <BookOpen size={15} className="blue" style={{ flexShrink: 0 }} />
                      {course.title}
                    </h3>
                    <span className="badge badge-muted">{course.provider}</span>
                  </div>

                  <p style={{ fontSize: 13, color: "var(--text-2)", marginBottom: 14 }}>
                    Duration: <strong style={{ color: "var(--text)" }}>{course.duration}</strong>
                  </p>

                  {course.metadata && (
                      <div style={{ display: "flex", gap: 10, flexWrap: "wrap", marginBottom: 14 }}>
                          <span className="badge badge-muted">ROI: {course.metadata.roi}/10</span>
                          <span className="badge badge-muted">Demand: {course.metadata.market_demand}/10</span>
                          <span className="badge badge-muted">Salary Impact: {course.metadata.salary_impact}</span>
                      </div>
                  )}

                  <button
                    className="primary-btn"
                    style={{ padding: "8px 16px", fontSize: 13 }}
                    onClick={() => window.open(course.url || "#", "_blank", "noopener,noreferrer")}
                  >
                    <ExternalLink size={13} /> Enroll Now
                  </button>
                </div>
              </div>
            ))}
          </div>
        )}
      </section>

    </MainLayout>
  );
}

export default Profile;
