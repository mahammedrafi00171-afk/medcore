const API_BASE = import.meta.env.VITE_API_BASE_URL || "";

function getToken() {
  return sessionStorage.getItem("ipra_token");
}

async function request(path, options = {}) {
  const token = getToken();
  const headers = {
    "Content-Type": "application/json",
    ...(options.headers || {}),
  };

  if (token) {
    headers.Authorization = `Bearer ${token}`;
  }

  const response = await fetch(`${API_BASE}${path}`, {
    ...options,
    headers,
  });

  if (response.status === 401) {
    sessionStorage.removeItem("ipra_token");
    sessionStorage.removeItem("ipra_user");
    window.dispatchEvent(new Event("ipra-unauthorized"));
  }

  const data = await response.json().catch(() => ({}));
  if (!response.ok) {
    const error = new Error(data.detail || "Request failed");
    error.status = response.status;
    error.fieldErrors = data.errors || [];
    throw error;
  }

  return data;
}

export const api = {
  login: (username, password) =>
    request("/api/auth/login", {
      method: "POST",
      body: JSON.stringify({ username, password }),
    }),
  me: () => request("/api/auth/me"),

  getDashboardStats: () => request("/api/dashboard/stats"),
  getDashboardCharts: (days = 7) => request(`/api/dashboard/charts?days=${days}`),
  getRecentActivity: (limit = 8) => request(`/api/dashboard/recent?limit=${limit}`),

  listPatients: (params = {}) => {
    const qs = new URLSearchParams();
    Object.entries(params).forEach(([k, v]) => {
      if (v !== undefined && v !== null && String(v).trim() !== "") {
        qs.set(k, String(v));
      }
    });
    return request(`/api/patients?${qs.toString()}`);
  },
  getPatient: (idOrCode) => request(`/api/patients/${encodeURIComponent(idOrCode)}`),
  registerPatient: (payload) =>
    request("/api/patients", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  updatePatient: (idOrCode, payload) =>
    request(`/api/patients/${encodeURIComponent(idOrCode)}`, {
      method: "PUT",
      body: JSON.stringify(payload),
    }),
  deactivatePatient: (idOrCode) =>
    request(`/api/patients/${encodeURIComponent(idOrCode)}/deactivate`, {
      method: "PATCH",
    }),

  checkDuplicates: (payload) =>
    request("/api/duplicates/check", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  reviewDuplicate: (payload) =>
    request("/api/duplicates/review", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  getDuplicateLogs: (decision = "") => {
    const qs = decision ? `?decision=${encodeURIComponent(decision)}` : "";
    return request(`/api/duplicates/logs${qs}`);
  },

  aiChat: (payload) =>
    request("/api/ai/chat", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  aiReset: (sessionId) =>
    request(`/api/ai/reset?session_id=${encodeURIComponent(sessionId)}`, {
      method: "POST",
    }),
};
