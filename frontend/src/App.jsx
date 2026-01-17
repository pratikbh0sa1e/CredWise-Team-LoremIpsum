import React from "react";
import {
  BrowserRouter as Router,
  Routes,
  Route,
  Navigate,
} from "react-router-dom";
import { Toaster } from "react-hot-toast";

// Auth Context
import { AuthProvider } from "./contexts/AuthContext";

// Pages
import AuthPage from "./pages/AuthPage";
import LandingPage from "./pages/LandingPage";
import Dashboard from "./pages/Dashboard";
import ProfileSetup from "./pages/ProfileSetup";
import EMICalculator from "./pages/EMICalculator";
import EligibilityChecker from "./pages/EligibilityChecker";
import WhatIfSimulator from "./pages/WhatIfSimulator";
import CreditTracker from "./pages/CreditTracker";
import LoanComparison from "./pages/LoanComparison";

// Components
import Navbar from "./components/Navbar";
import Footer from "./components/Footer";
import ProtectedRoute from "./components/auth/ProtectedRoute";

function App() {
  return (
    <AuthProvider>
      <Router>
        <div className="min-h-screen bg-background">
          <Routes>
            {/* Public routes */}
            <Route path="/auth" element={<AuthPage />} />

            {/* Protected routes */}
            <Route
              path="/"
              element={
                <ProtectedRoute>
                  <Navbar />
                  <main className="flex-1">
                    <LandingPage />
                  </main>
                  <Footer />
                </ProtectedRoute>
              }
            />

            <Route
              path="/dashboard"
              element={
                <ProtectedRoute>
                  <Navbar />
                  <main className="flex-1">
                    <Dashboard />
                  </main>
                  <Footer />
                </ProtectedRoute>
              }
            />

            <Route
              path="/profile-setup"
              element={
                <ProtectedRoute>
                  <Navbar />
                  <main className="flex-1">
                    <ProfileSetup />
                  </main>
                  <Footer />
                </ProtectedRoute>
              }
            />

            <Route
              path="/emi-calculator"
              element={
                <ProtectedRoute>
                  <Navbar />
                  <main className="flex-1">
                    <EMICalculator />
                  </main>
                  <Footer />
                </ProtectedRoute>
              }
            />

            <Route
              path="/eligibility-checker"
              element={
                <ProtectedRoute>
                  <Navbar />
                  <main className="flex-1">
                    <EligibilityChecker />
                  </main>
                  <Footer />
                </ProtectedRoute>
              }
            />

            <Route
              path="/what-if-simulator"
              element={
                <ProtectedRoute>
                  <Navbar />
                  <main className="flex-1">
                    <WhatIfSimulator />
                  </main>
                  <Footer />
                </ProtectedRoute>
              }
            />

            <Route
              path="/credit-tracker"
              element={
                <ProtectedRoute>
                  <Navbar />
                  <main className="flex-1">
                    <CreditTracker />
                  </main>
                  <Footer />
                </ProtectedRoute>
              }
            />

            <Route
              path="/loan-comparison"
              element={
                <ProtectedRoute>
                  <Navbar />
                  <main className="flex-1">
                    <LoanComparison />
                  </main>
                  <Footer />
                </ProtectedRoute>
              }
            />

            {/* Catch all route - redirect to dashboard if authenticated, auth if not */}
            <Route path="*" element={<Navigate to="/dashboard" replace />} />
          </Routes>

          <Toaster
            position="top-right"
            toastOptions={{
              duration: 4000,
              style: {
                background: "#fff",
                color: "#1c1917",
                border: "1px solid #e7e5e4",
                borderRadius: "12px",
                padding: "16px",
              },
            }}
          />
        </div>
      </Router>
    </AuthProvider>
  );
}

export default App;
