import { createContext, useCallback, useContext, useEffect, useState } from "react";

import { getStoredAuthToken, setStoredAuthToken } from "@/services/apiClient";
import {
  bootstrapSuperAdmin,
  fetchCurrentUser,
  loginUser,
  logoutUser,
} from "@/services/authService";
import type {
  AuthUser,
  BootstrapAdminInput,
  LoginInput,
  UserRole,
} from "@/types/auth";

interface AuthContextValue {
  user: AuthUser | null;
  isLoading: boolean;
  isAuthenticated: boolean;
  login: (payload: LoginInput) => Promise<void>;
  bootstrap: (payload: BootstrapAdminInput) => Promise<void>;
  logout: () => Promise<void>;
  hasRole: (...roles: UserRole[]) => boolean;
}

const AuthContext = createContext<AuthContextValue | null>(null);

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [user, setUser] = useState<AuthUser | null>(null);
  const [isLoading, setIsLoading] = useState(true);

  const loadSession = useCallback(async () => {
    const token = getStoredAuthToken();
    if (!token) {
      setUser(null);
      setIsLoading(false);
      return;
    }
    try {
      const me = await fetchCurrentUser();
      setUser(me);
    } catch {
      setStoredAuthToken(null);
      setUser(null);
    } finally {
      setIsLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadSession();
    const handleUnauthorized = () => {
      setStoredAuthToken(null);
      setUser(null);
    };
    window.addEventListener("examseat:unauthorized", handleUnauthorized);
    return () => {
      window.removeEventListener("examseat:unauthorized", handleUnauthorized);
    };
  }, [loadSession]);

  const login = async (payload: LoginInput) => {
    const res = await loginUser(payload);
    setStoredAuthToken(res.access_token);
    setUser(res.user);
  };

  const bootstrap = async (payload: BootstrapAdminInput) => {
    const res = await bootstrapSuperAdmin(payload);
    setStoredAuthToken(res.access_token);
    setUser(res.user);
  };

  const logout = async () => {
    try {
      if (getStoredAuthToken()) {
        await logoutUser();
      }
    } finally {
      setStoredAuthToken(null);
      setUser(null);
    }
  };

  const hasRole = useCallback(
    (...roles: UserRole[]) => {
      if (!user) return false;
      return roles.includes(user.role);
    },
    [user],
  );

  return (
    <AuthContext.Provider
      value={{
        user,
        isLoading,
        isAuthenticated: Boolean(user),
        login,
        bootstrap,
        logout,
        hasRole,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth(): AuthContextValue {
  const ctx = useContext(AuthContext);
  if (!ctx) {
    throw new Error("useAuth must be used inside AuthProvider");
  }
  return ctx;
}

export function useOptionalAuth(): AuthContextValue | null {
  return useContext(AuthContext);
}
