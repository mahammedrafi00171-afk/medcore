import React, { useEffect, useMemo, useState } from "react";
import { AlertCircle, CheckCircle2, Search, Sparkles, UserPlus } from "lucide-react";

const BLOOD_GROUPS = ["", "A+", "A-", "B+", "B-", "AB+", "AB-", "O+", "O-"];
const GENDERS = ["Male", "Female", "Other", "Prefer not to say"];

export function computeAgeFromDob(dobStr) {
  if (!dobStr) return "";
  const dob = new Date(`${dobStr}T00:00:00`);
  if (Number.isNaN(dob.getTime())) return "";
  const today = new Date();
  let age = today.getFullYear() - dob.getFullYear();
  const mDiff = today.getMonth() - dob.getMonth();
  if (mDiff < 0 || (mDiff === 0 && today.getDate() < dob.getDate())) {
    age -= 1;
  }
  return age >= 0 ? String(age) : "";
}

export function validatePatientDraft(form) {
  const errors = {};
  const name = (form.full_name || "").trim();
  if (!name || name.length < 2 || !/^[A-Za-z][A-Za-z\s.\-']+$/.test(name)) {
    errors.full_name = "Enter a valid full name (alphabetic characters, 2+ chars).";
  }

  if (!form.date_of_birth) {
    errors.date_of_birth = "Date of Birth is required.";
  } else {
    const dob = new Date(`${form.date_of_birth}T00:00:00`);
    const today = new Date();
    today.setHours(0, 0, 0, 0);
    if (Number.isNaN(dob.getTime())) {
      errors.date_of_birth = "Enter a valid date.";
    } else if (dob > today) {
      errors.date_of_birth = "Date of Birth cannot be in the future.";
    } else if (Number(computeAgeFromDob(form.date_of_birth)) > 130) {
      errors.date_of_birth = "Age cannot exceed 130 years.";
    }
  }

  if (!GENDERS.includes(form.gender)) {
    errors.gender = "Select a valid gender option.";
  }

  const mobDigits = (form.mobile_number || "").replace(/\D/g, "");
  if (mobDigits.length < 10 || mobDigits.length > 15) {
    errors.mobile_number = "Mobile number must contain 10 to 15 digits.";
  }

  const email = (form.email || "").trim();
  if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email)) {
    errors.email = "Enter a valid email address.";
  }

  if (!(form.address || "").trim() || form.address.trim().length < 5) {
    errors.address = "Enter a complete address (at least 5 characters).";
  }

  const emDigits = (form.emergency_contact || "").replace(/\D/g, "");
  if (!(form.emergency_contact || "").trim() || emDigits.length < 10) {
    errors.emergency_contact = "Include emergency contact name and a 10+ digit phone number.";
  }

  if (!form.registration_date) {
    errors.registration_date = "Registration date is required.";
  }

  return errors;
}

export default function RegistrationForm({
  formData,
  aiFilledFields,
  serverErrors,
  onChangeField,
  onSubmit,
  onPreviewDuplicates,
  onReset,
  submitting,
  checkingDuplicates,
}) {
  const [touched, setTouched] = useState({});
  const [showAllErrors, setShowAllErrors] = useState(false);

  const age = useMemo(() => computeAgeFromDob(formData.date_of_birth), [formData.date_of_birth]);
  const clientErrors = useMemo(() => validatePatientDraft(formData), [formData]);

  useEffect(() => {
    setShowAllErrors(false);
    setTouched({});
  }, [formData.resetCounter]);

  const getFieldError = (field) => {
    if (serverErrors && serverErrors[field]) return serverErrors[field];
    if (showAllErrors || touched[field]) return clientErrors[field];
    return "";
  };

  const handleFormSubmit = (e) => {
    e.preventDefault();
    setShowAllErrors(true);
    if (Object.keys(clientErrors).length > 0) return;
    onSubmit();
  };

  const renderLabel = (name, label, required = true) => (
    <label className="form-label" htmlFor={`field-${name}`}>
      <span>
        {label}
        {required && <span className="required-star">*</span>}
      </span>
      {aiFilledFields.has(name) && (
        <span className="ai-tag">
          <Sparkles size={10} style={{ marginRight: 3, verticalAlign: "middle" }} />
          AI Filled
        </span>
      )}
    </label>
  );

  return (
    <form className="card" onSubmit={handleFormSubmit} noValidate>
      <div className="card-header">
        <div>
          <h3 className="card-title">Patient Registration Form</h3>
          <p className="card-subtitle">
            Validated intake form — auto-populates from AI Assistant or manual entry
          </p>
        </div>
        <button type="button" className="btn btn-outline btn-sm" onClick={onReset}>
          Clear Form
        </button>
      </div>

      <div className="form-grid">
        <div className="form-field full-width">
          {renderLabel("full_name", "Full Name")}
          <input
            id="field-full_name"
            className={`input ${getFieldError("full_name") ? "error" : ""}`}
            type="text"
            placeholder="e.g., Ananya Deshmukh"
            value={formData.full_name}
            onChange={(e) => onChangeField("full_name", e.target.value)}
            onBlur={() => setTouched((p) => ({ ...p, full_name: true }))}
          />
          {getFieldError("full_name") && (
            <span className="field-error">{getFieldError("full_name")}</span>
          )}
        </div>

        <div className="form-field">
          {renderLabel("date_of_birth", "Date of Birth")}
          <input
            id="field-date_of_birth"
            className={`input ${getFieldError("date_of_birth") ? "error" : ""}`}
            type="date"
            max={new Date().toISOString().split("T")[0]}
            value={formData.date_of_birth}
            onChange={(e) => onChangeField("date_of_birth", e.target.value)}
            onBlur={() => setTouched((p) => ({ ...p, date_of_birth: true }))}
          />
          {getFieldError("date_of_birth") && (
            <span className="field-error">{getFieldError("date_of_birth")}</span>
          )}
        </div>

        <div className="form-field">
          <label className="form-label" htmlFor="field-age">
            <span>Age (Auto-calculated)</span>
          </label>
          <input
            id="field-age"
            className="input input-readonly"
            type="text"
            readOnly
            value={age ? `${age} years` : "Calculated from DOB"}
          />
        </div>

        <div className="form-field">
          {renderLabel("gender", "Gender")}
          <select
            id="field-gender"
            className={`select ${getFieldError("gender") ? "error" : ""}`}
            value={formData.gender}
            onChange={(e) => onChangeField("gender", e.target.value)}
            onBlur={() => setTouched((p) => ({ ...p, gender: true }))}
          >
            <option value="">Select gender</option>
            {GENDERS.map((g) => (
              <option key={g} value={g}>
                {g}
              </option>
            ))}
          </select>
          {getFieldError("gender") && <span className="field-error">{getFieldError("gender")}</span>}
        </div>

        <div className="form-field">
          {renderLabel("blood_group", "Blood Group (Optional)", false)}
          <select
            id="field-blood_group"
            className="select"
            value={formData.blood_group || ""}
            onChange={(e) => onChangeField("blood_group", e.target.value)}
          >
            <option value="">Not specified</option>
            {BLOOD_GROUPS.filter(Boolean).map((bg) => (
              <option key={bg} value={bg}>
                {bg}
              </option>
            ))}
          </select>
        </div>

        <div className="form-field">
          {renderLabel("mobile_number", "Mobile Number")}
          <input
            id="field-mobile_number"
            className={`input ${getFieldError("mobile_number") ? "error" : ""}`}
            type="tel"
            placeholder="+919876543210"
            value={formData.mobile_number}
            onChange={(e) => onChangeField("mobile_number", e.target.value)}
            onBlur={() => setTouched((p) => ({ ...p, mobile_number: true }))}
          />
          {getFieldError("mobile_number") && (
            <span className="field-error">{getFieldError("mobile_number")}</span>
          )}
        </div>

        <div className="form-field">
          {renderLabel("email", "Email Address")}
          <input
            id="field-email"
            className={`input ${getFieldError("email") ? "error" : ""}`}
            type="email"
            placeholder="patient@example.com"
            value={formData.email}
            onChange={(e) => onChangeField("email", e.target.value)}
            onBlur={() => setTouched((p) => ({ ...p, email: true }))}
          />
          {getFieldError("email") && <span className="field-error">{getFieldError("email")}</span>}
        </div>

        <div className="form-field full-width">
          {renderLabel("address", "Residential Address")}
          <textarea
            id="field-address"
            rows={2}
            className={`textarea ${getFieldError("address") ? "error" : ""}`}
            placeholder="Street, Locality, City, State, PIN"
            value={formData.address}
            onChange={(e) => onChangeField("address", e.target.value)}
            onBlur={() => setTouched((p) => ({ ...p, address: true }))}
          />
          {getFieldError("address") && <span className="field-error">{getFieldError("address")}</span>}
        </div>

        <div className="form-field">
          {renderLabel("emergency_contact", "Emergency Contact")}
          <input
            id="field-emergency_contact"
            className={`input ${getFieldError("emergency_contact") ? "error" : ""}`}
            type="text"
            placeholder="Name & Phone (e.g., Rohan +919876500001)"
            value={formData.emergency_contact}
            onChange={(e) => onChangeField("emergency_contact", e.target.value)}
            onBlur={() => setTouched((p) => ({ ...p, emergency_contact: true }))}
          />
          {getFieldError("emergency_contact") && (
            <span className="field-error">{getFieldError("emergency_contact")}</span>
          )}
        </div>

        <div className="form-field">
          {renderLabel("registration_date", "Registration Date")}
          <input
            id="field-registration_date"
            className={`input ${getFieldError("registration_date") ? "error" : ""}`}
            type="date"
            value={formData.registration_date}
            onChange={(e) => onChangeField("registration_date", e.target.value)}
          />
          {getFieldError("registration_date") && (
            <span className="field-error">{getFieldError("registration_date")}</span>
          )}
        </div>
      </div>

      {showAllErrors && Object.keys(clientErrors).length > 0 && (
        <div
          style={{
            marginTop: 14,
            padding: "10px 12px",
            borderRadius: 8,
            background: "#fef0f0",
            color: "#b91c1c",
            fontSize: "0.82rem",
            display: "flex",
            alignItems: "center",
            gap: 8,
          }}
        >
          <AlertCircle size={16} />
          <span>Please resolve the highlighted validation errors before submitting.</span>
        </div>
      )}

      <div
        style={{
          marginTop: 18,
          paddingTop: 16,
          borderTop: "1px solid #e2ecf7",
          display: "flex",
          flexWrap: "wrap",
          gap: 10,
          justifyContent: "space-between",
          alignItems: "center",
        }}
      >
        <button
          type="button"
          className="btn btn-secondary"
          onClick={onPreviewDuplicates}
          disabled={checkingDuplicates || !formData.full_name}
        >
          <Search size={16} />
          <span>{checkingDuplicates ? "Scanning..." : "Check Potential Duplicates"}</span>
        </button>

        <button type="submit" className="btn btn-primary" disabled={submitting}>
          {submitting ? (
            <span>Processing...</span>
          ) : (
            <>
              <UserPlus size={16} />
              <span>Register Patient</span>
            </>
          )}
        </button>
      </div>
    </form>
  );
}
