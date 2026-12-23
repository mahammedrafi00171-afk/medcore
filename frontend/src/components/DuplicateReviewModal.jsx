import React, { useState } from "react";
import { AlertTriangle, Check, ShieldAlert, UserCheck, UserPlus, X } from "lucide-react";

export default function DuplicateReviewModal({
  candidateData,
  duplicateCheck,
  onClose,
  onConfirmDecision,
  submitting,
}) {
  const [selectedMatchId, setSelectedMatchId] = useState(
    duplicateCheck?.matches?.[0]?.matched_patient?.id || null
  );
  const [notes, setNotes] = useState("");

  if (!duplicateCheck || !duplicateCheck.matches?.length) return null;

  const selectedMatch =
    duplicateCheck.matches.find((m) => m.matched_patient.id === selectedMatchId) ||
    duplicateCheck.matches[0];

  const existing = selectedMatch.matched_patient;

  return (
    <div className="modal-backdrop" role="dialog" aria-modal="true" aria-label="Duplicate Review">
      <div className="modal-card">
        <div className="card-header" style={{ marginBottom: 10 }}>
          <div style={{ display: "flex", alignItems: "center", gap: 10 }}>
            <div
              style={{
                width: 40,
                height: 40,
                borderRadius: 10,
                background: "#fef5e7",
                color: "#d97706",
                display: "grid",
                placeItems: "center",
              }}
            >
              <ShieldAlert size={22} />
            </div>
            <div>
              <h3 className="card-title">Potential Duplicate Patient Detected</h3>
              <p className="card-subtitle">
                Authorized staff review required before generating a new Patient ID
              </p>
            </div>
          </div>
          <button
            type="button"
            className="btn btn-outline btn-sm"
            onClick={onClose}
            aria-label="Close modal"
          >
            <X size={16} />
          </button>
        </div>

        <div
          style={{
            padding: "10px 14px",
            borderRadius: 10,
            background: "#fffbeb",
            border: "1px solid #fde68a",
            fontSize: "0.84rem",
            color: "#92400e",
            display: "flex",
            alignItems: "center",
            gap: 8,
            marginBottom: 14,
          }}
        >
          <AlertTriangle size={18} style={{ flexShrink: 0 }} />
          <span>
            <strong>Data Safety Policy:</strong> Existing patient records are never automatically
            merged or deleted. Review the comparison below and confirm whether this is an existing
            patient or a distinct new patient.
          </span>
        </div>

        {duplicateCheck.matches.length > 1 && (
          <div style={{ marginBottom: 12, display: "flex", flexWrap: "wrap", gap: 8 }}>
            {duplicateCheck.matches.map((match) => (
              <button
                key={match.matched_patient.id}
                type="button"
                className={`btn btn-sm ${
                  match.matched_patient.id === existing.id ? "btn-primary" : "btn-outline"
                }`}
                onClick={() => setSelectedMatchId(match.matched_patient.id)}
              >
                {match.matched_patient.patient_id} ({match.similarity_score}%)
              </button>
            ))}
          </div>
        )}

        <div style={{ display: "flex", flexWrap: "wrap", gap: 8, alignItems: "center", marginBottom: 8 }}>
          <span
            className={`badge ${
              selectedMatch.risk_level === "High" ? "badge-red" : "badge-amber"
            }`}
          >
            Similarity: {selectedMatch.similarity_score}% ({selectedMatch.risk_level} Risk)
          </span>
          {selectedMatch.match_reasons.map((reason) => (
            <span key={reason} className="badge badge-blue">
              {reason}
            </span>
          ))}
        </div>

        <div className="compare-grid">
          <div className="compare-box">
            <div style={{ fontSize: "0.75rem", fontWeight: 700, color: "#0f62fe", marginBottom: 8 }}>
              NEW INTAKE CANDIDATE
            </div>
            <div style={{ display: "flex", flexDirection: "column", gap: 6, fontSize: "0.86rem" }}>
              <div><strong>Name:</strong> {candidateData.full_name}</div>
              <div><strong>DOB:</strong> {candidateData.date_of_birth}</div>
              <div><strong>Gender:</strong> {candidateData.gender}</div>
              <div><strong>Mobile:</strong> {candidateData.mobile_number}</div>
              <div><strong>Email:</strong> {candidateData.email}</div>
              <div><strong>Address:</strong> {candidateData.address}</div>
              <div><strong>Emergency:</strong> {candidateData.emergency_contact}</div>
            </div>
          </div>

          <div className="compare-box" style={{ background: "#fff", borderColor: "#93c5fd" }}>
            <div style={{ fontSize: "0.75rem", fontWeight: 700, color: "#0f9d58", marginBottom: 8 }}>
              EXISTING REGISTERED PROFILE ({existing.patient_id})
            </div>
            <div style={{ display: "flex", flexDirection: "column", gap: 6, fontSize: "0.86rem" }}>
              <div>
                <strong>Name:</strong> {existing.full_name}{" "}
                <span className="badge badge-slate">
                  {selectedMatch.field_scores?.full_name}%
                </span>
              </div>
              <div>
                <strong>DOB:</strong> {existing.date_of_birth} ({existing.age} yrs){" "}
                <span className="badge badge-slate">
                  {selectedMatch.field_scores?.date_of_birth}%
                </span>
              </div>
              <div><strong>Gender:</strong> {existing.gender}</div>
              <div>
                <strong>Mobile:</strong> {existing.mobile_number}{" "}
                <span className="badge badge-slate">
                  {selectedMatch.field_scores?.mobile_number}%
                </span>
              </div>
              <div>
                <strong>Email:</strong> {existing.email}{" "}
                <span className="badge badge-slate">
                  {selectedMatch.field_scores?.email}%
                </span>
              </div>
              <div><strong>Address:</strong> {existing.address}</div>
              <div><strong>Status:</strong> {existing.registration_status}</div>
            </div>
          </div>
        </div>

        <div className="form-field" style={{ marginTop: 14 }}>
          <label className="form-label" htmlFor="dup-review-notes">
            Staff Verification Notes (Optional)
          </label>
          <input
            id="dup-review-notes"
            className="input"
            type="text"
            placeholder="e.g., Verified national ID / confirmed twin sibling / returning patient"
            value={notes}
            onChange={(e) => setNotes(e.target.value)}
          />
        </div>

        <div
          style={{
            marginTop: 18,
            display: "flex",
            flexWrap: "wrap",
            gap: 10,
            justifyContent: "flex-end",
          }}
        >
          <button type="button" className="btn btn-outline" onClick={onClose} disabled={submitting}>
            Cancel
          </button>
          <button
            type="button"
            className="btn btn-warning"
            disabled={submitting}
            onClick={() =>
              onConfirmDecision("existing_patient_confirmed", existing.id, notes)
            }
          >
            <UserCheck size={16} />
            <span>Confirm Existing Patient ({existing.patient_id})</span>
          </button>
          <button
            type="button"
            className="btn btn-success"
            disabled={submitting}
            onClick={() =>
              onConfirmDecision("new_patient_confirmed", existing.id, notes)
            }
          >
            <UserPlus size={16} />
            <span>Confirm New Patient & Generate ID</span>
          </button>
        </div>
      </div>
    </div>
  );
}
