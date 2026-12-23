import React, { useCallback, useEffect, useState } from "react";
import { Menu, ShieldCheck } from "lucide-react";
import { AuthProvider, useAuth } from "./context/AuthContext";
import { api } from "./api/client";
import Sidebar from "./components/Sidebar";
import ToastContainer from "./components/ToastContainer";
import PatientProfileModal from "./components/PatientProfileModal";
import LoginPage from "./pages/LoginPage";
import DashboardPage from "./pages/DashboardPage";
import RegistrationWorkspacePage from "./pages/RegistrationWorkspacePage";
import PatientsDirectoryPage from "./pages/PatientsDirectoryPage";
import DuplicateLogsPage from "./pages/DuplicateLogsPage";

const TAB_TITLES = {
  dashboard: {
    title: "Hospital Admin Dashboard",
    subtitle: "Real-time overview of patient intake, duplicate alerts, and registration trends",
  },
  register: {
    title: "Patient Registration & AI Assistant",
    subtitle: "Conversational NLP intake, validation, fuzzy duplicate check, and unique ID issuance",
  },
  patients: {
    title: "Digital Patient Profiles",
    subtitle: "Search, filter, inspect, and update patient registration records",
  },
  duplicates: {
    title: "Duplicate Review Queue",
    subtitle: "Authorized staff verification and audit trail for potential duplicate matches",
  },
};

function MainPortal() {
  const { user, loading, logout } = useAuth();
  const [activeTab, setActiveTab] = useState("dashboard");
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [pendingReviews, setPendingReviews] = useState(0);
  const [selectedPatient, setSelectedPatient] = useState(null);
  const [refreshTick, setRefreshTick] = useState(0);
  const [toasts, setToasts] = useState([]);

  const notify = useCallback((type, title, message) => {
    const id = `${Date.now()}-${Math.random()}`;
    setToasts((prev) => [...prev, { id, type, title, message }]);
    setTimeout(() => {
      setToasts((prev) => prev.filter((t) => t.id !== id));
    }, 5000);
  }, []);

  const refreshPendingCount = useCallback(() => {
    if (!user) return;
    api
      .getDashboardStats()
      .then((s) => setPendingReviews(s.pending_duplicate_reviews || 0))
      .catch(() => {});
  }, [user]);

  useEffect(() => {
    refreshPendingCount();
  }, [refreshPendingCount, refreshTick]);

  const handleSaveProfile = async (patientPk, updates) => {
    try {
      const updated = await api.updatePatient(patientPk, updates);
      setSelectedPatient(updated);
      setRefreshTick((n) => n + 1);
      notify("success", "Profile Updated", `Saved changes for ${updated.patient_id}`);
    } catch (err) {
      notify("error", "Update Failed", err.message);
      throw err;
    }
  };

  if (loading) {
    return (
      <div style={{ minHeight: "100vh", display: "grid", placeItems: "center", color: "#475569" }}>
        Verifying hospital session...
      </div>
    );
  }

  if (!user) {
    return (
      <>
        <ToastContainer
          toasts={toasts}
          onDismiss={(id) => setToasts((p) => p.filter((t) => t.id !== id))}
        />
        <LoginPage onNotify={notify} />
      </>
    );
  }

  const header = TAB_TITLES[activeTab] || TAB_TITLES.dashboard;
  const canEditProfiles = user.role === "admin" || user.role === "staff";

  return (
    <div className="app-shell">
      <ToastContainer
        toasts={toasts}
        onDismiss={(id) => setToasts((p) => p.filter((t) => t.id !== id))}
      />

      <Sidebar
        activeTab={activeTab}
        onSelectTab={setActiveTab}
        pendingReviews={pendingReviews}
        user={user}
        onLogout={logout}
        isOpen={sidebarOpen}
        onClose={() => setSidebarOpen(false)}
      />

      <div className="main-area">
        <header className="topbar">
          <div className="topbar-left">
            <button
              type="button"
              className="menu-toggle"
              onClick={() => setSidebarOpen(true)}
              aria-label="Open navigation menu"
            >
              <Menu size={20} />
            </button>
            <div>
              <h1 className="page-title">{header.title}</h1>
              <p className="page-subtitle">{header.subtitle}</p>
            </div>
          </div>

          <div className="topbar-pill">
            <ShieldCheck size={15} />
            <span>Role: {user.role.toUpperCase()}</span>
          </div>
        </header>

        <main className="content-container">
          {activeTab === "dashboard" && (
            <DashboardPage
              key={`dash-${refreshTick}`}
              onNavigate={setActiveTab}
              onSelectPatient={setSelectedPatient}
              onNotify={notify}
            />
          )}
          {activeTab === "register" && (
            <RegistrationWorkspacePage
              onNotify={notify}
              onPatientRegistered={() => setRefreshTick((n) => n + 1)}
              onViewProfile={setSelectedPatient}
            />
          )}
          {activeTab === "patients" && (
            <PatientsDirectoryPage
              key={`dir-${refreshTick}`}
              onSelectPatient={setSelectedPatient}
              onNotify={notify}
            />
          )}
          {activeTab === "duplicates" && (
            <DuplicateLogsPage key={`dup-${refreshTick}`} onNotify={notify} />
          )}
        </main>
      </div>

      {selectedPatient && (
        <PatientProfileModal
          patient={selectedPatient}
          canEdit={canEditProfiles}
          onClose={() => setSelectedPatient(null)}
          onSave={handleSaveProfile}
        />
      )}
    </div>
  );
}

export default function App() {
  return (
    <AuthProvider>
      <MainPortal />
    </AuthProvider>
  );
}
