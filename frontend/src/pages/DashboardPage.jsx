import React, { useEffect, useState } from "react";
import {
  Activity,
  CalendarCheck,
  ShieldAlert,
  UserPlus,
  Users,
} from "lucide-react";
import { api } from "../api/client";
import StatCard from "../components/StatCard";
import ChartsPanel from "../components/ChartsPanel";

export default function DashboardPage({ onNavigate, onSelectPatient, onNotify }) {
  const [stats, setStats] = useState(null);
  const [charts, setCharts] = useState(null);
  const [recent, setRecent] = useState({ recent_patients: [], recent_logs: [] });
  const [loading, setLoading] = useState(true);

  const loadDashboard = async () => {
    setLoading(true);
    try {
      const [s, c, r] = await Promise.all([
        api.getDashboardStats(),
        api.getDashboardCharts(7),
        api.getRecentActivity(6),
      ]);
      setStats(s);
      setCharts(c);
      setRecent(r);
    } catch (err) {
      onNotify("error", "Dashboard error", err.message);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadDashboard();
  }, []);

  if (loading && !stats) {
    return <div className="card">Loading hospital dashboard metrics...</div>;
  }

  return (
    <div>
      <div className="kpi-grid">
        <StatCard
          label="Total Registered Patients"
          value={stats?.total_patients ?? 0}
          hint={`${stats?.verified_patients ?? 0} active/verified profiles`}
          icon={Users}
          iconBg="#e6f0ff"
          iconColor="#0f62fe"
        />
        <StatCard
          label="Today's Registrations"
          value={stats?.todays_registrations ?? 0}
          hint="Confirmed today across desks"
          icon={CalendarCheck}
          iconBg="#e7f8ef"
          iconColor="#0f9d58"
        />
        <StatCard
          label="New Patients (7 Days)"
          value={stats?.new_patients_this_week ?? 0}
          hint="Recent weekly intake volume"
          icon={UserPlus}
          iconBg="#e0f2fe"
          iconColor="#0284c7"
        />
        <StatCard
          label="Possible Duplicate Records"
          value={stats?.possible_duplicate_records ?? 0}
          hint={`${stats?.pending_duplicate_reviews ?? 0} pending staff review`}
          icon={ShieldAlert}
          iconBg="#fef5e7"
          iconColor="#d97706"
        />
      </div>

      <ChartsPanel charts={charts} />

      <div className="dashboard-grid">
        <div className="card">
          <div className="card-header">
            <div>
              <h3 className="card-title">Recent Registrations</h3>
              <p className="card-subtitle">Latest digital patient profiles issued</p>
            </div>
            <button
              type="button"
              className="btn btn-secondary btn-sm"
              onClick={() => onNavigate("patients")}
            >
              View Directory
            </button>
          </div>
          <div className="table-wrap">
            <table className="table">
              <thead>
                <tr>
                  <th>Patient ID</th>
                  <th>Full Name</th>
                  <th>Age / Gender</th>
                  <th>Reg. Date</th>
                  <th>Status</th>
                </tr>
              </thead>
              <tbody>
                {recent.recent_patients.map((p) => (
                  <tr
                    key={p.id}
                    style={{ cursor: "pointer" }}
                    onClick={() => onSelectPatient(p)}
                  >
                    <td>
                      <span className="badge badge-blue">{p.patient_id}</span>
                    </td>
                    <td style={{ fontWeight: 600 }}>{p.full_name}</td>
                    <td>
                      {p.age}y / {p.gender}
                    </td>
                    <td>{p.registration_date}</td>
                    <td>
                      <span
                        className={`badge ${
                          p.registration_status === "Verified"
                            ? "badge-green"
                            : p.registration_status === "Pending Review"
                            ? "badge-amber"
                            : "badge-slate"
                        }`}
                      >
                        {p.registration_status}
                      </span>
                    </td>
                  </tr>
                ))}
                {!recent.recent_patients.length && (
                  <tr>
                    <td colSpan={5} style={{ textAlign: "center", color: "#64748b" }}>
                      No patient registrations recorded yet.
                    </td>
                  </tr>
                )}
              </tbody>
            </table>
          </div>
        </div>

        <div className="card">
          <div className="card-header">
            <div>
              <h3 className="card-title">Audit Activity Feed</h3>
              <p className="card-subtitle">Privacy-safe operational registration logs (no PII)</p>
            </div>
            <Activity size={18} color="#0f62fe" />
          </div>
          <div style={{ display: "flex", flexDirection: "column", gap: 10 }}>
            {recent.recent_logs.map((log) => (
              <div
                key={log.id}
                style={{
                  padding: "10px 12px",
                  borderRadius: 10,
                  background: "#f8fbff",
                  border: "1px solid #e2ecf7",
                }}
              >
                <div style={{ display: "flex", justifyContent: "space-between", gap: 8 }}>
                  <span style={{ fontWeight: 600, fontSize: "0.84rem" }}>
                    {log.action.replace(/_/g, " ")}
                  </span>
                  <span className="badge badge-blue">{log.patient_code || "Review"}</span>
                </div>
                <div style={{ fontSize: "0.78rem", color: "#475569", marginTop: 4 }}>
                  {log.details}
                </div>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}
