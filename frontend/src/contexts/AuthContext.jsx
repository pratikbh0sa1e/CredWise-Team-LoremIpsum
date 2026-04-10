import React, { createContext, useContext, useState, useEffect } from "react";
import { api } from "../lib/api";
import toast from "react-hot-toast";
import useStore from "../store/useStore";
import debug from "../lib/debug";
import {
  firebaseEmailLogin,
  firebaseEmailSignup,
  firebaseGoogleLogin,
  firebaseSignOut,
} from "../lib/firebase";
import { trackLogin, trackSignup, trackLogout } from "../lib/analytics";

const AuthContext = createContext();

export const useAuth = () => {
  const context = useContext(AuthContext);
  if (!context) {
    throw new Error("useAuth must be used within an AuthProvider");
  }
  return context;
};

export const AuthProvider = ({ children }) => {
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(true);
  const [token, setToken] = useState(localStorage.getItem("credwise_token"));
  const [refreshToken, setRefreshToken] = useState(
    localStorage.getItem("credwise_refresh_token"),
  );

  // Get store reset functions
  const resetStore = useStore((state) => state.reset);
  const fullResetStore = useStore((state) => state.fullReset);

  // Set up API interceptor for authentication
  useEffect(() => {
    if (token) {
      api.defaults.headers.common["Authorization"] = `Bearer ${token}`;
    } else {
      delete api.defaults.headers.common["Authorization"];
    }
  }, [token]);

  // Set up response interceptor for token refresh
  useEffect(() => {
    const responseInterceptor = api.interceptors.response.use(
      (response) => response,
      async (error) => {
        const originalRequest = error.config;

        if (
          error.response?.status === 401 &&
          !originalRequest._retry &&
          refreshToken
        ) {
          originalRequest._retry = true;

          try {
            const response = await api.post("/auth/refresh", {
              refresh_token: refreshToken,
            });

            const { access_token, user: userData } = response.data;
            setToken(access_token);
            setUser(userData);
            localStorage.setItem("credwise_token", access_token);

            // Retry the original request with new token
            originalRequest.headers["Authorization"] = `Bearer ${access_token}`;
            return api(originalRequest);
          } catch (refreshError) {
            debug.forceError("Token refresh failed:", refreshError);
            logout();
            return Promise.reject(refreshError);
          }
        }

        return Promise.reject(error);
      },
    );

    return () => {
      api.interceptors.response.eject(responseInterceptor);
    };
  }, [refreshToken]);

  // Check if user is authenticated on app load
  useEffect(() => {
    const checkAuth = async () => {
      if (token) {
        try {
          const response = await api.get("/auth/me");
          setUser(response.data);
        } catch (error) {
          debug.error("Auth check failed:", error);
          // Don't logout immediately, let the interceptor handle token refresh
          if (error.response?.status !== 401) {
            logout();
          }
        }
      }
      setLoading(false);
    };

    checkAuth();
  }, [token]);

  const login = async (email, password, rememberMe = false) => {
    try {
      // Step 1: Authenticate with Firebase
      const { idToken } = await firebaseEmailLogin(email, password);

      // Step 2: Exchange Firebase ID token for CredWise JWT
      const response = await api.post("/auth/firebase-verify", {
        id_token: idToken,
      });
      const { access_token, refresh_token, user: userData } = response.data;

      setToken(access_token);
      setRefreshToken(refresh_token);
      setUser(userData);
      localStorage.setItem("credwise_token", access_token);
      localStorage.setItem("credwise_refresh_token", refresh_token);

      toast.success(`Welcome back, ${userData.full_name}!`);
      trackLogin("email");
      return { success: true };
    } catch (error) {
      debug.error("Login error:", error);

      // Map Firebase error codes to user-friendly messages
      const firebaseErrors = {
        "auth/user-not-found": "No account found with this email",
        "auth/wrong-password": "Incorrect password",
        "auth/invalid-credential": "Invalid email or password",
        "auth/too-many-requests": "Too many failed attempts. Try again later",
        "auth/user-disabled": "This account has been disabled",
        "auth/invalid-email": "Invalid email address",
      };

      let message = "Login failed";
      if (error.code && firebaseErrors[error.code]) {
        message = firebaseErrors[error.code];
      } else if (error.response?.data?.detail) {
        message = error.response.data.detail;
      } else if (error.message) {
        message = error.message;
      }

      return { success: false, error: message };
    }
  };

  const loginWithGoogle = async () => {
    try {
      const { idToken, user: firebaseUser } = await firebaseGoogleLogin();
      const response = await api.post("/auth/firebase-verify", {
        id_token: idToken,
      });
      const { access_token, refresh_token, user: userData } = response.data;

      setToken(access_token);
      setRefreshToken(refresh_token);
      setUser(userData);
      localStorage.setItem("credwise_token", access_token);
      localStorage.setItem("credwise_refresh_token", refresh_token);

      toast.success(`Welcome, ${userData.full_name}!`);
      trackLogin("google");
      return { success: true };
    } catch (error) {
      debug.error("Google login error:", error);
      const message =
        error.code === "auth/popup-closed-by-user"
          ? "Sign-in cancelled"
          : "Google sign-in failed. Please try again.";
      return { success: false, error: message };
    }
  };

  const signup = async (email, password, fullName) => {
    try {
      resetStore();

      // Step 1: Create account in Firebase
      const { idToken } = await firebaseEmailSignup(email, password, fullName);

      // Step 2: Exchange Firebase ID token for CredWise JWT (auto-creates user in DB)
      const response = await api.post("/auth/firebase-verify", {
        id_token: idToken,
      });
      const { access_token, refresh_token, user: userData } = response.data;

      setToken(access_token);
      setRefreshToken(refresh_token);
      setUser(userData);
      localStorage.setItem("credwise_token", access_token);
      localStorage.setItem("credwise_refresh_token", refresh_token);

      toast.success(`Welcome to CredWise, ${userData.full_name}!`);
      trackSignup("email");
      return { success: true };
    } catch (error) {
      debug.error("Signup error:", error);

      const firebaseErrors = {
        "auth/email-already-in-use":
          "An account with this email already exists",
        "auth/weak-password": "Password should be at least 6 characters",
        "auth/invalid-email": "Invalid email address",
      };

      let message = "Signup failed";
      if (error.code && firebaseErrors[error.code]) {
        message = firebaseErrors[error.code];
      } else if (error.response?.data?.detail) {
        message =
          typeof error.response.data.detail === "string"
            ? error.response.data.detail
            : error.response.data.detail.map((e) => e.msg).join(", ");
      } else if (error.message) {
        message = error.message;
      }

      return { success: false, error: message };
    }
  };

  const logout = async () => {
    try {
      if (refreshToken) {
        await api.post("/auth/logout", { refresh_token: refreshToken });
      }
      await firebaseSignOut();
    } catch (error) {
      debug.error("Logout error:", error);
    } finally {
      // Clear authentication state
      setToken(null);
      setRefreshToken(null);
      setUser(null);
      localStorage.removeItem("credwise_token");
      localStorage.removeItem("credwise_refresh_token");
      delete api.defaults.headers.common["Authorization"];

      // Clear UI state but preserve user-specific data (onboarding completion, etc.)
      // Profile data will be fetched fresh from DB on next login
      resetStore();

      toast.success("Logged out successfully");
      trackLogout();
    }
  };

  const refreshAccessToken = async () => {
    if (!refreshToken) {
      throw new Error("No refresh token available");
    }

    try {
      const response = await api.post("/auth/refresh", {
        refresh_token: refreshToken,
      });
      const { access_token, user: userData } = response.data;

      setToken(access_token);
      setUser(userData);
      localStorage.setItem("credwise_token", access_token);

      return access_token;
    } catch (error) {
      logout();
      throw error;
    }
  };

  const value = {
    user,
    login,
    loginWithGoogle,
    signup,
    logout,
    refreshAccessToken,
    loading,
    isAuthenticated: !!user,
  };

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
};
