"use client";

import React, { createContext, useContext, useEffect, useState } from "react";
import {
  apiFetch,
  clearStoredSession,
  getStoredToken,
  getStoredUser,
  setStoredSession,
} from "@/lib/api";
import type { AdminUser } from "@/types";

interface AuthContextValue {
  user: AdminUser | null;
  loading: boolean;
  login: (email: string, password: string) => Promise<void>;
  logout: () => Promise<void>;
}

const AuthContext = createContext<AuthContextValue | undefined>(undefined);

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [user, setUser] = useState<AdminUser | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const token = getStoredToken();
    const cached = getStoredUser<AdminUser>();
    if (!token) {
      setLoading(false);
      return;
    }
    if (cached) setUser(cached);

    apiFetch<AdminUser>("/api/v1/auth/me", { auth: true })
      .then((me) => setUser(me))
      .catch(() => {
        clearStoredSession();
        setUser(null);
      })
      .finally(() => setLoading(false));
  }, []);

  async function login(email: string, password: string) {
    const res = await apiFetch<{
      access_token: string;
      refresh_token: string;
      user: AdminUser;
    }>("/api/v1/auth/login", {
      method: "POST",
      body: JSON.stringify({ email, password }),
    });
    setStoredSession(res.access_token, res.refresh_token, res.user);
    setUser(res.user);
  }

  async function logout() {
    try {
      await apiFetch("/api/v1/auth/logout", { method: "POST", auth: true });
    } catch {
      // Ignore logout network error
    }
    clearStoredSession();
    setUser(null);
  }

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
