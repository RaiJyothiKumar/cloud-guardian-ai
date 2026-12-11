// Layout-matched skeleton loaders for each data page.
// Uses the .skeleton shimmer class defined in index.css.

// ── Primitive ─────────────────────────────────────────────────
function Sk({ w = "100%", h = 14, r = 6, mb = 0, style = {} }) {
  return (
    <div
      className="skeleton"
      style={{ width: w, height: h, borderRadius: r, marginBottom: mb, ...style }}
    />
  );
}

// ── Shared blocks ─────────────────────────────────────────────
function SkHeader() {
  return (
    <header className="page-header">
      <div style={{ flex: 1 }}>
        <Sk w={90}  h={11} r={4} mb={10} />
        <Sk w={220} h={28} r={6} mb={12} />
        <Sk w={380} h={13} r={4} style={{ maxWidth: "100%" }} />
      </div>
      <Sk w={150} h={32} r={99} />
    </header>
  );
}

function MetricCardsSkel({ n = 4 }) {
  return (
    <section className="metric-grid">
      {Array.from({ length: n }).map((_, i) => (
        <article className="metric-card" key={i}>
          <Sk w={100} h={11} r={4} mb={18} />
          <Sk w={80}  h={30} r={6} mb={16} />
          <Sk w="100%" h={4} r={99} />
        </article>
      ))}
    </section>
  );
}

function PanelsSkel({ n = 2 }) {
  return (
    <section className="panel-grid">
      {Array.from({ length: n }).map((_, i) => (
        <article className="panel" key={i}>
          <Sk w={170} h={17} r={6} mb={22} />
          <Sk w="100%" h={140} r={10} />
        </article>
      ))}
    </section>
  );
}

function TallPanelSkel({ titleW = 200, bodyH = 250 }) {
  return (
    <section className="panel">
      <Sk w={titleW} h={17} r={6} mb={24} />
      <Sk w="100%" h={bodyH} r={10} />
    </section>
  );
}

// ── Full-page skeletons (render inside <MainLayout>) ──────────
export function DashboardSkeleton() {
  return (
    <>
      <SkHeader />
      <MetricCardsSkel n={4} />
      <PanelsSkel n={2} />
    </>
  );
}

export function AdminSkeleton() {
  return (
    <>
      <SkHeader />
      <MetricCardsSkel n={4} />
      <PanelsSkel n={2} />
      <TallPanelSkel titleW={220} bodyH={240} />
    </>
  );
}

export function AuditSkeleton() {
  return (
    <>
      <SkHeader />
      <PanelsSkel n={2} />
      <TallPanelSkel titleW={200} bodyH={260} />
    </>
  );
}

export function ProfileSkeleton() {
  return (
    <>
      <SkHeader />
      <PanelsSkel n={2} />
      <TallPanelSkel titleW={170} bodyH={220} />
    </>
  );
}

// ── Content-region skeletons (header renders separately) ──────
export function AlertsGridSkeleton({ n = 6 }) {
  return (
    <section className="alerts-grid">
      {Array.from({ length: n }).map((_, i) => (
        <article className="alert-card" key={i}>
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
            <Sk w={72} h={20} r={99} />
            <Sk w={60} h={11} r={4} />
          </div>
          <Sk w="90%" h={14} r={4} mb={2} />
          <Sk w="65%" h={14} r={4} />
          <div className="alert-detail-grid">
            {Array.from({ length: 4 }).map((_, j) => (
              <Sk key={j} w="100%" h={46} r={6} />
            ))}
          </div>
        </article>
      ))}
    </section>
  );
}

export function SessionsGridSkeleton({ n = 6 }) {
  return (
    <section className="panel-grid" style={{ gridTemplateColumns: "repeat(auto-fill, minmax(300px, 1fr))" }}>
      {Array.from({ length: n }).map((_, i) => (
        <div className="session-card" key={i}>
          <div style={{ display: "flex", alignItems: "center", gap: 14, marginTop: 8 }}>
            <Sk w={48} h={48} r={10} />
            <div style={{ flex: 1 }}>
              <Sk w="70%" h={15} r={4} mb={8} />
              <Sk w="40%" h={11} r={4} />
            </div>
          </div>
          <Sk w="100%" h={96} r={10} />
          <Sk w="100%" h={38} r={6} style={{ marginTop: "auto" }} />
        </div>
      ))}
    </section>
  );
}
