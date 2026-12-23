import React from "react";
import { AlertTriangle, CheckCircle2, Info, X, XCircle } from "lucide-react";

const ICONS = {
  success: <CheckCircle2 size={18} color="#0f9d58" />,
  error: <XCircle size={18} color="#dc2626" />,
  warning: <AlertTriangle size={18} color="#d97706" />,
  info: <Info size={18} color="#0f62fe" />,
};

export default function ToastContainer({ toasts, onDismiss }) {
  if (!toasts.length) return null;
  return (
    <div className="toast-stack" role="status" aria-live="polite">
      {toasts.map((toast) => (
        <div key={toast.id} className={`toast ${toast.type || "info"}`}>
          <div style={{ marginTop: 2 }}>{ICONS[toast.type] || ICONS.info}</div>
          <div style={{ flex: 1 }}>
            {toast.title && <div style={{ fontWeight: 700, marginBottom: 2 }}>{toast.title}</div>}
            <div style={{ color: "#475569" }}>{toast.message}</div>
          </div>
          <button
            type="button"
            onClick={() => onDismiss(toast.id)}
            style={{ background: "none", border: "none", cursor: "pointer", color: "#64748b" }}
            aria-label="Dismiss notification"
          >
            <X size={16} />
          </button>
        </div>
      ))}
    </div>
  );
}
