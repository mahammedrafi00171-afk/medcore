import React, { useState } from "react";
import { Edit3, Save, User, X } from "lucide-react";

const BLOOD_GROUPS = ["", "A+", "A-", "B+", "B-", "AB+", "AB-", "O+", "O-"];
const STATUSES = ["Active", "Verified", "Pending Review", "Inactive"];

export default function PatientProfileModal({ patient, canEdit, onClose, onSave }) {
  const [editing, setEditing] = useState(false);
  const [saving, setSaving] = useState(false);
  const [draft, setDraft] = useState({
    full_name: patient.full_name,
    date_of_birth: patient.date_of_birth,
    gender: patient.gender,
    mobile_number: patient.mobile_number,
    email: patient.email,
    address: patient.address,
    emergency_contact: patient.emergency_contact,
    blood_group: patient.blood_group || "",
    registration_status: patient.registration_status,
  });

  const handleSave = async (e) => {
    e.preventDefault();
    setSaving(true);
    try {
      await onSave(patient.id, {
        ...draft,
        blood_group: draft.blood_group || null,
      });
      setEditing(false);
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="modal-backdrop" role="dialog" aria-modal="true" aria-label="Digital Patient Profile">
      <div className="modal-card" style={{ maxWidth: 720 }}>
        <div className="card-header">
          <div style={{ display: "flex", alignItems: "center", gap: 12 }}>
            <div
              style={{
                width: 44,
                height: 44,
                borderRadius: 12,
                background: "#e6f0ff",
                color: "#0f62fe",
                display: "grid",
                placeItems: "center",
              }}
            >
              <User size={22} />
            </div>
            <div>
              <div style={{ display: "flex", alignItems: "center", gap: 8, flexWrap: "wrap" }}>
                <h3 className="card-title">{patient.full_name}</h3>
                <span className="badge badge-blue">{patient.patient_id}</span>
                <span
                  className={`badge ${
                    patient.registration_status === "Verified"
                      ? "badge-green"
                      : patient.registration_status === "Pending Review"
                      ? "badge-amber"
                      : "badge-slate"
                  }`}
                >
                  {patient.registration_status}
                </span>
              </div>
              <p className="card-subtitle">
                Registered on {patient.registration_date} • Age {patient.age} years
              </p>
            </div>
          </div>

          <div style={{ display: "flex", gap: 8 }}>
            {canEdit && !editing && (
              <button
                type="button"
                className="btn btn-secondary btn-sm"
                onClick={() => setEditing(true)}
              >
                <Edit3 size={14} />
                Edit Profile
              </button>
            )}
            <button type="button" className="btn btn-outline btn-sm" onClick={onClose}>
              <X size={16} />
            </button>
          </div>
        </div>

        {!editing ? (
          <div className="form-grid" style={{ marginTop: 10 }}>
            <div className="compare-box">
              <div style={{ fontSize: "0.74rem", fontWeight: 700, color: "#64748b", marginBottom: 6 }}>
                PERSONAL INFORMATION
              </div>
              <div style={{ display: "flex", flexDirection: "column", gap: 6, fontSize: "0.88rem" }}>
                <div><strong>Patient ID:</strong> {patient.patient_id}</div>
                <div><strong>Full Name:</strong> {patient.full_name}</div>
                <div><strong>Date of Birth:</strong> {patient.date_of_birth}</div>
                <div><strong>Age:</strong> {patient.age} years</div>
                <div><strong>Gender:</strong> {patient.gender}</div>
                <div><strong>Blood Group:</strong> {patient.blood_group || "Not specified"}</div>
              </div>
            </div>

            <div className="compare-box">
              <div style={{ fontSize: "0.74rem", fontWeight: 700, color: "#64748b", marginBottom: 6 }}>
                CONTACT & REGISTRATION
              </div>
              <div style={{ display: "flex", flexDirection: "column", gap: 6, fontSize: "0.88rem" }}>
                <div><strong>Mobile:</strong> {patient.mobile_number}</div>
                <div><strong>Email:</strong> {patient.email}</div>
                <div><strong>Address:</strong> {patient.address}</div>
                <div><strong>Emergency Contact:</strong> {patient.emergency_contact}</div>
                <div><strong>Registration Date:</strong> {patient.registration_date}</div>
                <div><strong>Status:</strong> {patient.registration_status}</div>
              </div>
            </div>
          </div>
        ) : (
          <form onSubmit={handleSave} style={{ marginTop: 10 }}>
            <div className="form-grid">
              <div className="form-field">
                <label className="form-label">Full Name</label>
                <input
                  className="input"
                  value={draft.full_name}
                  onChange={(e) => setDraft({ ...draft, full_name: e.target.value })}
                  required
                />
              </div>
              <div className="form-field">
                <label className="form-label">Date of Birth</label>
                <input
                  className="input"
                  type="date"
                  value={draft.date_of_birth}
                  onChange={(e) => setDraft({ ...draft, date_of_birth: e.target.value })}
                  required
                />
              </div>
              <div className="form-field">
                <label className="form-label">Gender</label>
                <select
                  className="select"
                  value={draft.gender}
                  onChange={(e) => setDraft({ ...draft, gender: e.target.value })}
                >
                  <option value="Male">Male</option>
                  <option value="Female">Female</option>
                  <option value="Other">Other</option>
                  <option value="Prefer not to say">Prefer not to say</option>
                </select>
              </div>
              <div className="form-field">
                <label className="form-label">Blood Group</label>
                <select
                  className="select"
                  value={draft.blood_group}
                  onChange={(e) => setDraft({ ...draft, blood_group: e.target.value })}
                >
                  {BLOOD_GROUPS.map((bg) => (
                    <option key={bg || "none"} value={bg}>
                      {bg || "Not specified"}
                    </option>
                  ))}
                </select>
              </div>
              <div className="form-field">
                <label className="form-label">Mobile Number</label>
                <input
                  className="input"
                  value={draft.mobile_number}
                  onChange={(e) => setDraft({ ...draft, mobile_number: e.target.value })}
                  required
                />
              </div>
              <div className="form-field">
                <label className="form-label">Email Address</label>
                <input
                  className="input"
                  type="email"
                  value={draft.email}
                  onChange={(e) => setDraft({ ...draft, email: e.target.value })}
                  required
                />
              </div>
              <div className="form-field full-width">
                <label className="form-label">Residential Address</label>
                <textarea
                  rows={2}
                  className="textarea"
                  value={draft.address}
                  onChange={(e) => setDraft({ ...draft, address: e.target.value })}
                  required
                />
              </div>
              <div className="form-field">
                <label className="form-label">Emergency Contact</label>
                <input
                  className="input"
                  value={draft.emergency_contact}
                  onChange={(e) => setDraft({ ...draft, emergency_contact: e.target.value })}
                  required
                />
              </div>
              <div className="form-field">
                <label className="form-label">Registration Status</label>
                <select
                  className="select"
                  value={draft.registration_status}
                  onChange={(e) => setDraft({ ...draft, registration_status: e.target.value })}
                >
                  {STATUSES.map((st) => (
                    <option key={st} value={st}>
                      {st}
                    </option>
                  ))}
                </select>
              </div>
            </div>

            <div style={{ marginTop: 16, display: "flex", justifyContent: "flex-end", gap: 10 }}>
              <button
                type="button"
                className="btn btn-outline"
                onClick={() => setEditing(false)}
                disabled={saving}
              >
                Cancel
              </button>
              <button type="submit" className="btn btn-primary" disabled={saving}>
                <Save size={15} />
                {saving ? "Saving..." : "Save Changes"}
              </button>
            </div>
          </form>
        )}
      </div>
    </div>
  );
}
