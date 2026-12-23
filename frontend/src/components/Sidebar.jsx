import React from "react";
import {
  Activity,
  Bot,
  LayoutDashboard,
  LogOut,
  ShieldAlert,
  Users,
} from "lucide-react";

export default function Sidebar({
  activeTab,
  onSelectTab,
  pendingReviews,
  user,
  onLogout,
  isOpen,
  onClose,
}) {
  const navItems = [
    { id: "dashboard", label: "Admin Dashboard", icon: LayoutDashboard },
    { id: "register", label: "Register & AI Agent", icon: Bot },
    { id: "patients", label: "Patient Profiles", icon: Users },
    {
      id: "duplicates",
      label: "Duplicate Review",
      icon: ShieldAlert,
      badge: pendingReviews > 0 ? pendingReviews : null,
    },
  ];

  const initials = (user?.full_name || "HS")
    .split(" ")
    .map((p) => p[0])
    .join("")
    .slice(0, 2)
    .toUpperCase();

  return (
    <>
      {isOpen && (
        <div
          onClick={onClose}
          style={{
            position: "fixed",
            inset: 0,
            background: "rgba(15, 23, 42, 0.45)",
            zIndex: 35,
          }}
        />
      )}
      <aside className={`sidebar ${isOpen ? "open" : ""}`}>
        <div>
          <div className="sidebar-brand">
            <div className="brand-icon">
              <Activity size={22} />
            </div>
            <div>
              <div className="brand-title">MedCore AI</div>
              <div className="brand-sub">Patient Registration Agent</div>
            </div>
          </div>

          <nav className="nav-list" aria-label="Hospital navigation">
            {navItems.map((item) => {
              const Icon = item.icon;
              return (
                <button
                  key={item.id}
                  type="button"
                  className={`nav-item ${activeTab === item.id ? "active" : ""}`}
                  onClick={() => {
                    onSelectTab(item.id);
                    onClose();
                  }}
                >
                  <Icon size={18} />
                  <span>{item.label}</span>
                  {item.badge && <span className="nav-badge">{item.badge}</span>}
                </button>
              );
            })}
          </nav>
        </div>

        <div className="sidebar-footer">
          <div className="staff-card">
            <div className="staff-avatar">{initials}</div>
            <div style={{ minWidth: 0 }}>
              <div className="staff-name" style={{ whiteSpace: "nowrap", overflow: "hidden", textOverflow: "ellipsis" }}>
                {user?.full_name}
              </div>
              <div className="staff-role">{user?.role}</div>
            </div>
          </div>
          <button type="button" className="logout-btn" onClick={onLogout}>
            <LogOut size={16} />
            <span>Sign Out</span>
          </button>
        </div>
      </aside>
    </>
  );
}
