import React, { createContext, useContext, useEffect, useState } from "react";
import { api } from "../api/client";

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(() => {
    try {
      const saved = sessionStorage.getItem("ipra_user");
      return saved ? JSON.parse(saved) : null;
    } catch {
      return null;
    }
  });
  const [loading, setLoading] = useState(Boolean(sessionStorage.getItem("ipra_token")));

  useEffect(() => {
    const handleUnauthorized = () => {
      setUser(null);
    };
    window.addEventListener("ipra-unauthorized", handleUnauthorized);
    return () => window.removeEventListener("ipra-unauthorized", handleUnauthorized);
  }, []);

  useEffect(() => {
    const token = sessionStorage.getItem("ipra_token");
    if (!token) {
      setLoading(false);
      return;
    }
    api
      .me()
      .then((profile) => {
        setUser(profile);
        sessionStorage.setItem("ipra_user", JSON.stringify(profile));
      })
      .catch(() => {
        sessionStorage.removeItem("ipra_token");
        sessionStorage.removeItem("ipra_user");
        setUser(null);
      })
      .finally(() => setLoading(false));
  }, []);

  const login = async (username, password) => {
    const data = await api.login(username, password);
    sessionStorage.setItem("ipra_token", data.access_token);
    sessionStorage.setItem("ipra_user", JSON.stringify(data.user));
    setUser(data.user);
    return data.user;
  };

  const logout = () => {
    sessionStorage.removeItem("ipra_token");
    sessionStorage.removeItem("ipra_user");
    setUser(null);
  };

  return (
    <AuthContext.Provider value={{ user, loading, login, logout }}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used inside AuthProvider");
  return ctx;
}
