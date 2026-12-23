import React, { useState } from "react";
import { CheckCircle2, Eye } from "lucide-react";
import { api } from "../api/client";
import RegistrationForm from "../components/RegistrationForm";
import AIAssistantPanel from "../components/AIAssistantPanel";
import DuplicateReviewModal from "../components/DuplicateReviewModal";

const buildEmptyDraft = () => ({
  full_name: "",
  date_of_birth: "",
  gender: "",
  mobile_number: "",
  email: "",
  address: "",
  emergency_contact: "",
  blood_group: "",
  registration_date: new Date().toISOString().split("T")[0],
  registration_status: "Active",
  resetCounter: Date.now(),
});

export default function RegistrationWorkspacePage({
  onNotify,
  onPatientRegistered,
  onViewProfile,
}) {
  const [formData, setFormData] = useState(buildEmptyDraft);
  const [aiFilledFields, setAiFilledFields] = useState(new Set());
  const [usedAiAssistant, setUsedAiAssistant] = useState(false);
  const [serverErrors, setServerErrors] = useState({});
  const [submitting, setSubmitting] = useState(false);
  const [checkingDuplicates, setCheckingDuplicates] = useState(false);
  const [duplicateReviewState, setDuplicateReviewState] = useState(null);
  const [confirmedPatient, setConfirmedPatient] = useState(null);

  const handleFieldChange = (field, value) => {
    setFormData((prev) => ({ ...prev, [field]: value }));
    setServerErrors((prev) => {
      if (!prev[field]) return prev;
      const copy = { ...prev };
      delete copy[field];
      return copy;
    });
  };

  const handleApplyExtractedFields = (extracted, newlyCaptured) => {
    setUsedAiAssistant(true);
    setFormData((prev) => ({
      ...prev,
      full_name: extracted.full_name ?? prev.full_name,
      date_of_birth: extracted.date_of_birth ?? prev.date_of_birth,
      gender: extracted.gender ?? prev.gender,
      mobile_number: extracted.mobile_number ?? prev.mobile_number,
      email: extracted.email ?? prev.email,
      address: extracted.address ?? prev.address,
      emergency_contact: extracted.emergency_contact ?? prev.emergency_contact,
      blood_group: extracted.blood_group ?? prev.blood_group,
      registration_date: extracted.registration_date ?? prev.registration_date,
    }));
    if (newlyCaptured.length) {
      setAiFilledFields((prev) => new Set([...prev, ...newlyCaptured]));
    }
  };

  const buildApiPayload = (overrideDraft = null) => {
    const src = overrideDraft || formData;
    return {
      full_name: src.full_name,
      date_of_birth: src.date_of_birth,
      gender: src.gender,
      mobile_number: src.mobile_number,
      email: src.email,
      address: src.address,
      emergency_contact: src.emergency_contact,
      blood_group: src.blood_group || null,
      registration_date: src.registration_date || new Date().toISOString().split("T")[0],
      registration_status: src.registration_status || "Active",
      ai_assisted: Boolean(overrideDraft) || usedAiAssistant,
    };
  };

  const submitRegistration = async (overrideDraft = null) => {
    setSubmitting(true);
    setServerErrors({});
    const payload = buildApiPayload(overrideDraft);

    try {
      const result = await api.registerPatient(payload);
      if (result.status === "duplicate_review_required") {
        setDuplicateReviewState({
          candidateData: payload,
          duplicateCheck: result.duplicate_check,
        });
        onNotify(
          "warning",
          "Duplicate Review Required",
          result.message
        );
      } else if (result.status === "registered" && result.patient) {
        setConfirmedPatient(result.patient);
        onNotify(
          "success",
          "Patient Registered",
          `Assigned unique ID ${result.patient.patient_id}`
        );
        setFormData(buildEmptyDraft());
        setAiFilledFields(new Set());
        setUsedAiAssistant(false);
        onPatientRegistered();
      }
    } catch (err) {
      if (err.fieldErrors?.length) {
        const mapped = {};
        err.fieldErrors.forEach((fe) => {
          mapped[fe.field] = fe.message;
        });
        setServerErrors(mapped);
      }
      onNotify("error", "Registration Failed", err.message);
    } finally {
      setSubmitting(false);
    }
  };

  const handlePreviewDuplicates = async () => {
    setCheckingDuplicates(true);
    try {
      const dupRes = await api.checkDuplicates({
        full_name: formData.full_name,
        date_of_birth: formData.date_of_birth || null,
        mobile_number: formData.mobile_number || null,
        email: formData.email || null,
      });
      if (dupRes.has_potential_duplicates) {
        setDuplicateReviewState({
          candidateData: buildApiPayload(),
          duplicateCheck: dupRes,
        });
        onNotify(
          "warning",
          "Potential Matches Found",
          `Found ${dupRes.matches.length} possible duplicate record(s).`
        );
      } else {
        onNotify(
          "success",
          "No Duplicates Found",
          "No existing patient records match these details."
        );
      }
    } catch (err) {
      onNotify("error", "Duplicate Check Error", err.message);
    } finally {
      setCheckingDuplicates(false);
    }
  };

  const handleDuplicateDecision = async (decision, matchedPatientId, notes) => {
    if (!duplicateReviewState) return;
    setSubmitting(true);
    try {
      const res = await api.reviewDuplicate({
        decision,
        matched_patient_id: matchedPatientId,
        candidate_data: duplicateReviewState.candidateData,
        notes: notes || null,
      });
      setDuplicateReviewState(null);
      if (res.patient) {
        setConfirmedPatient(res.patient);
      }
      onNotify("success", "Review Recorded", res.message);
      setFormData(buildEmptyDraft());
      setAiFilledFields(new Set());
      setUsedAiAssistant(false);
      onPatientRegistered();
    } catch (err) {
      onNotify("error", "Review Error", err.message);
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 18 }}>
      {confirmedPatient && (
        <div
          className="card"
          style={{
            background: "#e7f8ef",
            borderColor: "#86efac",
            display: "flex",
            flexWrap: "wrap",
            alignItems: "center",
            justifyContent: "space-between",
            gap: 12,
          }}
        >
          <div style={{ display: "flex", alignItems: "center", gap: 12 }}>
            <CheckCircle2 size={24} color="#0f9d58" />
            <div>
              <div style={{ fontWeight: 700, color: "#065f46" }}>
                Registration Confirmed — {confirmedPatient.full_name}
              </div>
              <div style={{ fontSize: "0.85rem", color: "#047857" }}>
                Unique Patient ID: <strong>{confirmedPatient.patient_id}</strong> • Registered{" "}
                {confirmedPatient.registration_date}
              </div>
            </div>
          </div>
          <div style={{ display: "flex", gap: 8 }}>
            <button
              type="button"
              className="btn btn-success btn-sm"
              onClick={() => onViewProfile(confirmedPatient)}
            >
              <Eye size={14} />
              View Digital Profile
            </button>
            <button
              type="button"
              className="btn btn-outline btn-sm"
              onClick={() => setConfirmedPatient(null)}
            >
              Dismiss
            </button>
          </div>
        </div>
      )}

      <div className="workspace-grid">
        <RegistrationForm
          formData={formData}
          aiFilledFields={aiFilledFields}
          serverErrors={serverErrors}
          onChangeField={handleFieldChange}
          onSubmit={() => submitRegistration()}
          onPreviewDuplicates={handlePreviewDuplicates}
          onReset={() => {
            setFormData(buildEmptyDraft());
            setAiFilledFields(new Set());
            setServerErrors({});
          }}
          submitting={submitting}
          checkingDuplicates={checkingDuplicates}
        />

        <AIAssistantPanel
          formData={formData}
          onApplyExtractedFields={handleApplyExtractedFields}
          onConfirmedRegister={(extracted) => submitRegistration(extracted)}
        />
      </div>

      {duplicateReviewState && (
        <DuplicateReviewModal
          candidateData={duplicateReviewState.candidateData}
          duplicateCheck={duplicateReviewState.duplicateCheck}
          onClose={() => setDuplicateReviewState(null)}
          onConfirmDecision={handleDuplicateDecision}
          submitting={submitting}
        />
      )}
    </div>
  );
}
