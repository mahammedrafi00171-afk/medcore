import React, { useEffect, useState } from "react";
import { RefreshCw, ShieldAlert } from "lucide-react";
import { api } from "../api/client";

export default function DuplicateLogsPage({ onNotify }) {
  const [logs, setLogs] = useState([]);
  const [filter, setFilter] = useState("");
  const [loading, setLoading] = useState(true);

  const loadLogs = async (decisionFilter = filter) => {
    setLoading(true);
    try {
      const data = await api.getDuplicateLogs(decisionFilter);
      setLogs(data || []);
    } catch (err) {
      onNotify("error", "Load Error", err.message);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadLogs(filter);
  }, [filter]);

  return (
    <div className="card">
      <div className="card-header" style={{ flexWrap: "wrap" }}>
        <div style={{ display: "flex", alignItems: "center", gap: 10 }}>
          <ShieldAlert size={20} color="#d97706" />
          <div>
            <h3 className="card-title">Duplicate Detection & Review Logs</h3>
            <p className="card-subtitle">
              Audit trail of fuzzy matches and staff verification decisions (no automatic merges)
            </p>
          </div>
        </div>

        <div style={{ display: "flex", gap: 8, alignItems: "center" }}>
          <select
            className="select"
            style={{ width: 220 }}
            value={filter}
            onChange={(e) => setFilter(e.target.value)}
          >
            <option value="">All Review Decisions</option>
            <option value="pending">Pending Review</option>
            <option value="new_patient_confirmed">New Patient Confirmed</option>
            <option value="existing_patient_confirmed">Existing Patient Confirmed</option>
          </select>
          <button type="button" className="btn btn-outline btn-sm" onClick={() => loadLogs(filter)}>
            <RefreshCw size={14} />
            Refresh
          </button>
        </div>
      </div>

      <div className="table-wrap">
        <table className="table">
          <thead>
            <tr>
              <th>Candidate</th>
              <th>Matched Existing Patient</th>
              <th>Similarity</th>
              <th>Match Reasons</th>
              <th>Decision</th>
              <th>Notes</th>
            </tr>
          </thead>
          <tbody>
            {loading ? (
              <tr>
                <td colSpan={6} style={{ textAlign: "center", color: "#64748b" }}>
                  Loading duplicate review logs...
                </td>
              </tr>
            ) : logs.length === 0 ? (
              <tr>
                <td colSpan={6} style={{ textAlign: "center", color: "#64748b" }}>
                  No duplicate review entries found.
                </td>
              </tr>
            ) : (
              logs.map((entry) => (
                <tr key={entry.id}>
                  <td>
                    <div style={{ fontWeight: 600 }}>{entry.candidate_name}</div>
                    <div style={{ fontSize: "0.78rem", color: "#64748b" }}>
                      DOB: {entry.candidate_dob} • {entry.candidate_mobile}
                    </div>
                  </td>
                  <td>
                    <span className="badge badge-blue">{entry.matched_patient_code || `#${entry.matched_patient_id}`}</span>
                    <div style={{ fontSize: "0.8rem", marginTop: 3 }}>{entry.matched_patient_name}</div>
                  </td>
                  <td>
                    <span
                      className={`badge ${
                        entry.similarity_score >= 82 ? "badge-red" : "badge-amber"
                      }`}
                    >
                      {entry.similarity_score}%
                    </span>
                  </td>
                  <td style={{ maxWidth: 280, fontSize: "0.82rem", color: "#334155" }}>
                    {entry.match_reasons}
                  </td>
                  <td>
                    <span
                      className={`badge ${
                        entry.decision === "pending"
                          ? "badge-amber"
                          : entry.decision === "new_patient_confirmed"
                          ? "badge-green"
                          : "badge-blue"
                      }`}
                    >
                      {entry.decision.replace(/_/g, " ")}
                    </span>
                  </td>
                  <td style={{ fontSize: "0.8rem", color: "#475569" }}>{entry.notes || "—"}</td>
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
}
