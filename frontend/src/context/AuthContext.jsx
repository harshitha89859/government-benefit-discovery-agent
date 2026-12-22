import { createContext, useCallback, useContext, useEffect, useState } from "react";
import { authService } from "../services/authService";

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [isLoading, setIsLoading] = useState(true);
  const [sessionNotice, setSessionNotice] = useState("");

  const refreshUser = useCallback(async () => {
    try {
      const currentUser = await authService.getCurrentUser();
      setUser(currentUser);
      return currentUser;
    } catch {
      setUser(null);
      return null;
    } finally {
      setIsLoading(false);
    }
  }, []);

  useEffect(() => {
    refreshUser();
  }, [refreshUser]);

  useEffect(() => {
    function handleSessionExpired() {
      setUser(null);
      setSessionNotice("Your session has expired. Please sign in again.");
    }

    window.addEventListener("gov:session-expired", handleSessionExpired);
    return () => window.removeEventListener("gov:session-expired", handleSessionExpired);
  }, []);

  const loginUser = useCallback(async (credentials) => {
    const data = await authService.login(credentials);
    setUser(data.user);
    setSessionNotice("");
    return data;
  }, []);

  const logoutUser = useCallback(async (onBeforeClearUser) => {
    try {
      await authService.logout();
    } finally {
      if (typeof onBeforeClearUser === "function") {
        onBeforeClearUser();
      }
      setUser(null);
    }
  }, []);

  const clearSessionNotice = useCallback(() => {
    setSessionNotice("");
  }, []);

  const value = {
    user,
    setUser,
    isAuthenticated: Boolean(user),
    isLoading,
    sessionNotice,
    clearSessionNotice,
    loginUser,
    logoutUser,
    refreshUser,
  };

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth() {
  const context = useContext(AuthContext);
  if (!context) {
    throw new Error("useAuth must be used within an AuthProvider.");
  }
  return context;
}
