import React from "react";

/**
 * SourceBadge.js
 * Module F.3 / F.4 -- Reusable Provenance Verification Badge
 * Displays 🟢 Live, 🟡 Cached, or 🔴 Failed with tooltip on hover.
 */

export default function SourceBadge({ verified, source = "AWS_CLOUDWATCH", error, lastFetched, meta }) {
  // Support both meta prop (from Dashboards) and individual props
  const v = meta ? meta.verified : verified;
  const s = meta ? (meta.source || "AWS_CLOUDWATCH") : source;
  const e = meta ? meta.error : error;
  const lf = meta ? meta.lastFetched : lastFetched;

  if (v === false || e) {
    return (
      <span
        className="badge"
        style={{
          background: "rgba(239, 68, 68, 0.18)",
          color: "#ef4444",
          border: "1px solid rgba(239, 68, 68, 0.35)",
          fontSize: 10,
          fontWeight: 600,
          padding: "2px 8px",
          borderRadius: 9999,
          display: "inline-flex",
          alignItems: "center",
          gap: 4
        }}
        title={`Failed source: ${s} - ${e || "Verification failed"}`}
      >
        🔴 Failed
      </span>
    );
  }

  const isCached = s && (s.includes("CACHE") || s.includes("FALLBACK"));

  return (
    <span
      className="badge"
      style={{
        background: isCached ? "rgba(234, 179, 8, 0.18)" : "rgba(34, 197, 94, 0.18)",
        color: isCached ? "#eab308" : "#22c55e",
        border: isCached ? "1px solid rgba(234, 179, 8, 0.35)" : "1px solid rgba(34, 197, 94, 0.35)",
        fontSize: 10,
        fontWeight: 600,
        padding: "2px 8px",
        borderRadius: 9999,
        display: "inline-flex",
        alignItems: "center",
        gap: 4
      }}
      title={`Source: ${s} | Fetched: ${lf || "Live"}`}
    >
      {isCached ? "🟡 Cached" : "🟢 Live"}
    </span>
  );
}
