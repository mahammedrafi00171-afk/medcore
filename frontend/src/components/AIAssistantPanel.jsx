import React, { useEffect, useRef, useState } from "react";
import { Bot, CheckCircle2, RotateCcw, Send, Sparkles } from "lucide-react";
import { api } from "../api/client";

const INITIAL_MESSAGE = {
  sender: "assistant",
  text:
    "Hello! I'm your AI Patient Information Assistant. Share the patient's details in natural language " +
    "(or answer one question at a time) — I'll extract structured fields, auto-fill the form, check for missing info, " +
    "and ask for your confirmation before saving.",
};

const SAMPLE_PROMPT =
  "Register Ananya Deshmukh, female, born 14 May 1993, mobile 9876512340, email ananya.d@example.com, " +
  "address 24 Koregaon Park Lane 5, Pune 411001, emergency contact Kabir Deshmukh 9876512349, blood group O+";

export default function AIAssistantPanel({
  formData,
  onApplyExtractedFields,
  onConfirmedRegister,
}) {
  const [sessionId, setSessionId] = useState(null);
  const [messages, setMessages] = useState([INITIAL_MESSAGE]);
  const [input, setInput] = useState("");
  const [sending, setSending] = useState(false);
  const [statusInfo, setStatusInfo] = useState({
    completion: 0,
    missing: [
      "full_name",
      "date_of_birth",
      "gender",
      "mobile_number",
      "email",
      "address",
      "emergency_contact",
    ],
    readyForConfirmation: false,
  });

  const endRef = useRef(null);

  useEffect(() => {
    endRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages]);

  const sendMessage = async (textToSend, confirmRequested = false) => {
    const trimmed = (textToSend || "").trim();
    if (!trimmed || sending) return;

    setMessages((prev) => [...prev, { sender: "user", text: trimmed }]);
    if (!confirmRequested) setInput("");
    setSending(true);

    try {
      const res = await api.aiChat({
        message: trimmed,
        session_id: sessionId,
        current_draft: formData,
        confirm_requested: confirmRequested,
      });

      setSessionId(res.session_id);
      setStatusInfo({
        completion: res.completion_percentage,
        missing: res.missing_required_fields || [],
        readyForConfirmation: res.ready_for_confirmation,
      });

      if (res.extracted_fields) {
        onApplyExtractedFields(res.extracted_fields, res.newly_captured_fields || []);
      }

      setMessages((prev) => [...prev, { sender: "assistant", text: res.reply }]);

      if (res.user_confirmed) {
        onConfirmedRegister(res.extracted_fields);
      }
    } catch (err) {
      setMessages((prev) => [
        ...prev,
        {
          sender: "assistant",
          text: `I encountered an issue processing that input: ${err.message}`,
        },
      ]);
    } finally {
      setSending(false);
    }
  };

  const handleReset = async () => {
    if (sessionId) {
      api.aiReset(sessionId).catch(() => {});
    }
    setSessionId(null);
    setMessages([INITIAL_MESSAGE]);
    setStatusInfo({
      completion: 0,
      missing: [
        "full_name",
        "date_of_birth",
        "gender",
        "mobile_number",
        "email",
        "address",
        "emergency_contact",
      ],
      readyForConfirmation: false,
    });
  };

  return (
    <div className="card ai-panel">
      <div className="ai-header">
        <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", gap: 8 }}>
          <div style={{ display: "flex", alignItems: "center", gap: 10 }}>
            <Bot size={22} />
            <div>
              <div style={{ fontWeight: 700, fontSize: "0.98rem" }}>AI Patient Information Assistant</div>
              <div style={{ fontSize: "0.76rem", opacity: 0.9 }}>
                Conversational NLP intake & form auto-fill
              </div>
            </div>
          </div>
          <button
            type="button"
            onClick={handleReset}
            title="Reset AI conversation"
            style={{
              background: "rgba(255,255,255,0.18)",
              border: "none",
              color: "#fff",
              borderRadius: 8,
              padding: "6px 10px",
              cursor: "pointer",
              display: "flex",
              alignItems: "center",
              gap: 5,
              fontSize: "0.76rem",
              fontWeight: 600,
            }}
          >
            <RotateCcw size={13} />
            Reset
          </button>
        </div>

        <div style={{ marginTop: 10, display: "flex", justifyContent: "space-between", fontSize: "0.74rem" }}>
          <span>Profile Completion</span>
          <span>{statusInfo.completion}%</span>
        </div>
        <div className="ai-progress-track">
          <div className="ai-progress-fill" style={{ width: `${statusInfo.completion}%` }} />
        </div>
      </div>

      <div
        style={{
          padding: "8px 16px",
          background: "#f1f7fe",
          borderBottom: "1px solid #dce6f2",
          display: "flex",
          alignItems: "center",
          justifyContent: "space-between",
          gap: 8,
        }}
      >
        <span style={{ fontSize: "0.76rem", color: "#475569" }}>
          Try single-message extraction:
        </span>
        <button
          type="button"
          className="btn btn-outline btn-sm"
          onClick={() => setInput(SAMPLE_PROMPT)}
        >
          <Sparkles size={13} />
          Load Sample Prompt
        </button>
      </div>

      <div className="ai-messages">
        {messages.map((msg, i) => (
          <div key={i} className={`chat-bubble ${msg.sender}`}>
            {msg.text}
          </div>
        ))}
        {sending && (
          <div className="chat-bubble assistant" style={{ color: "#64748b" }}>
            Analyzing patient details...
          </div>
        )}
        <div ref={endRef} />
      </div>

      <div className="ai-missing-strip">
        {statusInfo.missing.length > 0 ? (
          <>
            <span style={{ fontSize: "0.74rem", fontWeight: 600, color: "#64748b" }}>Missing:</span>
            {statusInfo.missing.map((field) => (
              <span key={field} className="badge badge-amber">
                {field.replace(/_/g, " ")}
              </span>
            ))}
          </>
        ) : (
          <div
            style={{
              width: "100%",
              display: "flex",
              alignItems: "center",
              justifyContent: "space-between",
              gap: 8,
            }}
          >
            <span className="badge badge-green">
              <CheckCircle2 size={13} />
              All required fields ready for confirmation
            </span>
            {statusInfo.readyForConfirmation && (
              <button
                type="button"
                className="btn btn-success btn-sm"
                onClick={() => sendMessage("Confirm and proceed with registration", true)}
                disabled={sending}
              >
                Confirm & Register
              </button>
            )}
          </div>
        )}
      </div>

      <form
        className="ai-input-bar"
        onSubmit={(e) => {
          e.preventDefault();
          sendMessage(input, false);
        }}
      >
        <input
          className="input"
          type="text"
          placeholder="Type patient details or reply to assistant..."
          value={input}
          onChange={(e) => setInput(e.target.value)}
          disabled={sending}
        />
        <button type="submit" className="btn btn-primary" disabled={sending || !input.trim()}>
          <Send size={16} />
        </button>
      </form>
    </div>
  );
}
