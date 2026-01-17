import React, { createContext, useContext, useState, useEffect } from "react";
import { api } from "../lib/api";
import toast from "react-hot-toast";
import useStore from "../store/useStore";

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

  // Get store reset function
  const resetStore = useStore((state) => state.reset);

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
            console.error("Token refresh failed:", refreshError);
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
          console.error("Auth check failed:", error);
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
    console.log("AuthContext: Login attempt started", { email, rememberMe });

    try {
      // Clear any existing user data before login
      resetStore();

      const response = await api.post("/auth/login", {
        email,
        password,
        remember_me: rememberMe,
      });

      console.log("AuthContext: Login API response received", response.status);

      const { access_token, refresh_token, user: userData } = response.data;

      setToken(access_token);
      setRefreshToken(refresh_token);
      setUser(userData);
      localStorage.setItem("credwise_token", access_token);
      localStorage.setItem("credwise_refresh_token", refresh_token);

      toast.success(`Welcome back, ${userData.full_name}!`);
      console.log("AuthContext: Login successful, returning success");
      return { success: true };
    } catch (error) {
      console.error("AuthContext: Login error occurred:", error);

      let message = "Login failed";

      if (error.response?.data) {
        const errorData = error.response.data;
        console.log("AuthContext: Error response data:", errorData);

        // Handle validation errors (422)
        if (Array.isArray(errorData.detail)) {
          const validationErrors = errorData.detail
            .map((err) => err.msg)
            .join(", ");
          message = `Validation error: ${validationErrors}`;
        }
        // Handle simple error messages (401, etc.)
        else if (typeof errorData.detail === "string") {
          message = errorData.detail;
        }
        // Handle other error formats
        else if (errorData.message) {
          message = errorData.message;
        }
      } else if (error.message) {
        message = error.message;
      }

      console.log("AuthContext: Final error message:", message);
      toast.error(message);
      return { success: false, error: message };
    }
  };

  const signup = async (email, password, fullName) => {
    try {
      // Clear any existing user data before signup
      resetStore();

      const response = await api.post("/auth/signup", {
        email,
        password,
        full_name: fullName,
        confirm_password: password,
      });
      const { access_token, refresh_token, user: userData } = response.data;

      setToken(access_token);
      setRefreshToken(refresh_token);
      setUser(userData);
      localStorage.setItem("credwise_token", access_token);
      localStorage.setItem("credwise_refresh_token", refresh_token);

      toast.success(`Welcome to CredWise, ${userData.full_name}!`);
      return { success: true };
    } catch (error) {
      console.error("Signup error:", error);

      let message = "Signup failed";

      if (error.response?.data) {
        const errorData = error.response.data;

        // Handle validation errors (422)
        if (Array.isArray(errorData.detail)) {
          const validationErrors = errorData.detail
            .map((err) => err.msg)
            .join(", ");
          message = `Validation error: ${validationErrors}`;
        }
        // Handle simple error messages (400, etc.)
        else if (typeof errorData.detail === "string") {
          message = errorData.detail;
        }
        // Handle other error formats
        else if (errorData.message) {
          message = errorData.message;
        }
      } else if (error.message) {
        message = error.message;
      }

      toast.error(message);
      return { success: false, error: message };
    }
  };

  const logout = async () => {
    try {
      if (refreshToken) {
        await api.post("/auth/logout", { refresh_token: refreshToken });
      }
    } catch (error) {
      console.error("Logout error:", error);
    } finally {
      // Clear authentication state
      setToken(null);
      setRefreshToken(null);
      setUser(null);
      localStorage.removeItem("credwise_token");
      localStorage.removeItem("credwise_refresh_token");
      delete api.defaults.headers.common["Authorization"];

      // Clear all user-specific data from store
      resetStore();

      // Clear onboarding data for all users
      Object.keys(localStorage).forEach((key) => {
        if (key.startsWith("onboarding_")) {
          localStorage.removeItem(key);
        }
      });

      toast.success("Logged out successfully");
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
    signup,
    logout,
    refreshAccessToken,
    loading,
    isAuthenticated: !!user,
  };

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
};
