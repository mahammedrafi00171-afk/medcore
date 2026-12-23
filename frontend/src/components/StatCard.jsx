import React from "react";

export default function StatCard({ label, value, hint, icon: Icon, iconBg, iconColor }) {
  return (
    <div className="kpi-card">
      <div>
        <div className="kpi-label">{label}</div>
        <div className="kpi-value">{value}</div>
        {hint && <div className="kpi-hint">{hint}</div>}
      </div>
      <div className="kpi-icon" style={{ backgroundColor: iconBg, color: iconColor }}>
        <Icon size={21} />
      </div>
    </div>
  );
}
