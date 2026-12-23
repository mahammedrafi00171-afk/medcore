import React, { useState } from "react";
import { Activity, Lock, ShieldCheck, Sparkles, UserCheck } from "lucide-react";
import { useAuth } from "../context/AuthContext";

const DEMO_ACCOUNTS = [
  { label: "Admin", username: "admin", pass: "Admin@1234" },
  { label: "Staff", username: "registrar", pass: "Staff@1234" },
  { label: "Doctor", username: "dr.mehta", pass: "Doctor@1234" },
];

export default function LoginPage({ onNotify }) {
  const { login } = useAuth();
  const [username, setUsername] = useState("registrar");
  const [password, setPassword] = useState("Staff@1234");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError("");
    setLoading(true);
    try {
      const user = await login(username, password);
      onNotify("success", "Signed in", `Welcome back, ${user.full_name}`);
    } catch (err) {
      setError(err.message || "Invalid credentials.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="login-page">
      <div className="login-hero">
        <div style={{ display: "flex", alignItems: "center", gap: 12 }}>
          <div className="brand-icon">
            <Activity size={24} />
          </div>
          <div>
            <div style={{ fontSize: "1.15rem", fontWeight: 700 }}>MedCore Health Systems</div>
            <div style={{ fontSize: "0.82rem", color: "#bfdbfe" }}>
              Intelligent Patient Registration Agent
            </div>
          </div>
        </div>

        <div style={{ maxWidth: 480 }}>
          <h1 style={{ color: "#ffffff", fontSize: "2.25rem", lineHeight: 1.2, marginBottom: 16 }}>
            Faster, safer hospital intake powered by AI.
          </h1>
          <p style={{ color: "#dbeafe", fontSize: "1rem", lineHeight: 1.6, marginBottom: 28 }}>
            Capture structured patient demographics conversationally, prevent duplicate records
            with fuzzy matching, and generate concurrency-safe unique Patient IDs automatically.
          </p>

          <div style={{ display: "flex", flexDirection: "column", gap: 14 }}>
            <div style={{ display: "flex", alignItems: "center", gap: 12 }}>
              <Sparkles size={20} color="#7dd3fc" />
              <span>AI Assistant extracts & validates patient details in real time</span>
            </div>
            <div style={{ display: "flex", alignItems: "center", gap: 12 }}>
              <ShieldCheck size={20} color="#7dd3fc" />
              <span>Fuzzy duplicate review protects clinical record integrity</span>
            </div>
            <div style={{ display: "flex", alignItems: "center", gap: 12 }}>
              <UserCheck size={20} color="#7dd3fc" />
              <span>Role-based JWT security & encrypted MySQL persistence</span>
            </div>
          </div>
        </div>

        <div style={{ fontSize: "0.78rem", color: "#93c5fd" }}>
          HIPAA-aligned privacy controls • Fictional demo dataset preloaded
        </div>
      </div>

      <div className="login-form-wrap">
        <div className="login-card">
          <div style={{ marginBottom: 22 }}>
            <h2 style={{ fontSize: "1.45rem", fontWeight: 700 }}>Hospital Staff Sign In</h2>
            <p style={{ fontSize: "0.86rem", color: "#64748b", marginTop: 4 }}>
              Authenticate with your authorized hospital credentials
            </p>
          </div>

          <form onSubmit={handleSubmit} style={{ display: "flex", flexDirection: "column", gap: 14 }}>
            <div className="form-field">
              <label className="form-label" htmlFor="login-username">
                Username
              </label>
              <input
                id="login-username"
                className="input"
                type="text"
                value={username}
                onChange={(e) => setUsername(e.target.value)}
                required
              />
            </div>

            <div className="form-field">
              <label className="form-label" htmlFor="login-password">
                Password
              </label>
              <input
                id="login-password"
                className="input"
                type="password"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                required
              />
            </div>

            {error && (
              <div
                style={{
                  padding: "10px 12px",
                  borderRadius: 8,
                  background: "#fef0f0",
                  color: "#dc2626",
                  fontSize: "0.82rem",
                  fontWeight: 500,
                }}
              >
                {error}
              </div>
            )}

            <button type="submit" className="btn btn-primary" disabled={loading}>
              <Lock size={16} />
              <span>{loading ? "Signing in..." : "Sign In to Portal"}</span>
            </button>
          </form>

          <div style={{ marginTop: 22, paddingTop: 16, borderTop: "1px solid #e2ecf7" }}>
            <div style={{ fontSize: "0.76rem", fontWeight: 600, color: "#64748b", marginBottom: 8 }}>
              QUICK DEMO CREDENTIALS (FICTIONAL STAFF)
            </div>
            <div style={{ display: "flex", gap: 8, flexWrap: "wrap" }}>
              {DEMO_ACCOUNTS.map((acc) => (
                <button
                  key={acc.username}
                  type="button"
                  className="btn btn-outline btn-sm"
                  onClick={() => {
                    setUsername(acc.username);
                    setPassword(acc.pass);
                    setError("");
                  }}
                >
                  {acc.label} ({acc.username})
                </button>
              ))}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
