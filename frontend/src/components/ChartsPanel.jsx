import React from "react";

export default function ChartsPanel({ charts }) {
  if (!charts) return null;

  const daily = charts.daily_registrations || [];
  const maxDaily = Math.max(1, ...daily.map((d) => d.count));

  const genders = charts.gender_distribution || [];
  const totalGender = Math.max(1, genders.reduce((acc, g) => acc + g.count, 0));

  const bloodGroups = charts.blood_group_distribution || [];
  const statuses = charts.status_distribution || [];

  const barPalette = ["#0f62fe", "#0ea5e9", "#6366f1", "#14b8a6"];

  return (
    <div className="dashboard-grid">
      <div className="card">
        <div className="card-header">
          <div>
            <h3 className="card-title">Daily Patient Registrations (Last 7 Days)</h3>
            <p className="card-subtitle">Registration volume across hospital intake desks</p>
          </div>
        </div>
        <div
          style={{
            display: "grid",
            gridTemplateColumns: `repeat(${Math.max(daily.length, 1)}, 1fr)`,
            gap: 10,
            alignItems: "end",
            height: 190,
            paddingTop: 18,
          }}
        >
          {daily.map((point) => {
            const pct = Math.max(8, Math.round((point.count / maxDaily) * 100));
            return (
              <div
                key={point.label}
                style={{
                  display: "flex",
                  flexDirection: "column",
                  alignItems: "center",
                  height: "100%",
                  justifyContent: "flex-end",
                  gap: 6,
                }}
              >
                <span style={{ fontSize: "0.78rem", fontWeight: 700, color: "#0f62fe" }}>
                  {point.count}
                </span>
                <div
                  style={{
                    width: "100%",
                    maxWidth: 40,
                    height: `${pct}%`,
                    background: "linear-gradient(180deg, #38bdf8 0%, #0f62fe 100%)",
                    borderRadius: "8px 8px 4px 4px",
                    transition: "height 0.3s ease",
                  }}
                />
                <span style={{ fontSize: "0.74rem", color: "#64748b" }}>{point.label}</span>
              </div>
            );
          })}
        </div>
      </div>

      <div className="card" style={{ display: "flex", flexDirection: "column", gap: 18 }}>
        <div>
          <h3 className="card-title">Demographics & Profile Status</h3>
          <p className="card-subtitle">Gender split, blood groups, and registration status</p>
        </div>

        <div style={{ display: "flex", flexDirection: "column", gap: 10 }}>
          {genders.map((g, idx) => {
            const pct = Math.round((g.count / totalGender) * 100);
            return (
              <div key={g.label}>
                <div
                  style={{
                    display: "flex",
                    justifyContent: "space-between",
                    fontSize: "0.82rem",
                    marginBottom: 4,
                  }}
                >
                  <span style={{ fontWeight: 600 }}>{g.label}</span>
                  <span style={{ color: "#64748b" }}>
                    {g.count} ({pct}%)
                  </span>
                </div>
                <div style={{ height: 8, background: "#eef4fb", borderRadius: 999, overflow: "hidden" }}>
                  <div
                    style={{
                      width: `${pct}%`,
                      height: "100%",
                      background: barPalette[idx % barPalette.length],
                      borderRadius: 999,
                    }}
                  />
                </div>
              </div>
            );
          })}
        </div>

        <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 12 }}>
          <div style={{ background: "#f8fbff", padding: 12, borderRadius: 10, border: "1px solid #e2ecf7" }}>
            <div style={{ fontSize: "0.76rem", fontWeight: 700, color: "#475569", marginBottom: 8 }}>
              BLOOD GROUPS
            </div>
            <div style={{ display: "flex", flexWrap: "wrap", gap: 6 }}>
              {bloodGroups.map((bg) => (
                <span key={bg.label} className="badge badge-blue">
                  {bg.label}: {bg.count}
                </span>
              ))}
            </div>
          </div>

          <div style={{ background: "#f8fbff", padding: 12, borderRadius: 10, border: "1px solid #e2ecf7" }}>
            <div style={{ fontSize: "0.76rem", fontWeight: 700, color: "#475569", marginBottom: 8 }}>
              PROFILE STATUS
            </div>
            <div style={{ display: "flex", flexWrap: "wrap", gap: 6 }}>
              {statuses.map((st) => (
                <span
                  key={st.label}
                  className={`badge ${
                    st.label === "Verified"
                      ? "badge-green"
                      : st.label === "Pending Review"
                      ? "badge-amber"
                      : "badge-slate"
                  }`}
                >
                  {st.label}: {st.count}
                </span>
              ))}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
