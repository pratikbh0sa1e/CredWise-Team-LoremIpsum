import React, { useEffect } from "react";
import {
  BrowserRouter as Router,
  Routes,
  Route,
  Navigate,
  useLocation,
} from "react-router-dom";
import { Toaster } from "react-hot-toast";

// Auth Context
import { AuthProvider } from "./contexts/AuthContext";
import { trackPageView } from "./lib/analytics";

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
import SmartForecasting from "./pages/SmartForecasting";
import RealLoanBrowser from "./pages/RealLoanBrowser";
import CreditCardBrowser from "./pages/CreditCardBrowser";
import CreditImpactSimulator from "./pages/CreditImpactSimulator";
import CommunitySupport from "./pages/CommunitySupport";
import AdminPanel from "./pages/AdminPanel";

// v2 Features (F014)
import LoanRecommendationsPage from "./features/loan-recommendations/LoanRecommendationsPage";

// v2 Features (F015) - AI Financial Assistant
import AIAssistantPage from "./features/ai-assistant/AIAssistantPage";

// Components
import DockNavbar from "./components/DockNavbar";
import Footer from "./components/Footer";
import ProtectedRoute from "./components/auth/ProtectedRoute";

/** Tracks page views on every route change */
function RouteTracker() {
  const location = useLocation();
  useEffect(() => {
    trackPageView(location.pathname);
  }, [location.pathname]);
  return null;
}

function App() {
  return (
    <AuthProvider>
      <Router>
        <RouteTracker />
        <div className="min-h-screen bg-background">
          <Routes>
            {/* Public routes */}
            <Route path="/auth" element={<AuthPage />} />

            {/* Public Landing Page */}
            <Route
              path="/"
              element={
                <div className="min-h-screen bg-background">
                  <LandingPage />
                </div>
              }
            />

            {/* Protected routes with DockNavbar and Footer */}
            <Route
              path="/dashboard"
              element={
                <ProtectedRoute>
                  <DockNavbar />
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
                  <DockNavbar />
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
                  <DockNavbar />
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
                  <DockNavbar />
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
                  <DockNavbar />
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
                  <DockNavbar />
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
                  <DockNavbar />
                  <main className="flex-1">
                    <LoanComparison />
                  </main>
                  <Footer />
                </ProtectedRoute>
              }
            />

            <Route
              path="/smart-forecasting"
              element={
                <ProtectedRoute>
                  <DockNavbar />
                  <main className="flex-1">
                    <SmartForecasting />
                  </main>
                  <Footer />
                </ProtectedRoute>
              }
            />

            <Route
              path="/real-loan-browser"
              element={
                <ProtectedRoute>
                  <DockNavbar />
                  <main className="flex-1">
                    <RealLoanBrowser />
                  </main>
                  <Footer />
                </ProtectedRoute>
              }
            />

            <Route
              path="/credit-card-browser"
              element={
                <ProtectedRoute>
                  <DockNavbar />
                  <main className="flex-1">
                    <CreditCardBrowser />
                  </main>
                  <Footer />
                </ProtectedRoute>
              }
            />

            <Route
              path="/credit-impact-simulator"
              element={
                <ProtectedRoute>
                  <DockNavbar />
                  <main className="flex-1">
                    <CreditImpactSimulator />
                  </main>
                  <Footer />
                </ProtectedRoute>
              }
            />

            <Route
              path="/community-support"
              element={
                <ProtectedRoute>
                  <DockNavbar />
                  <main className="flex-1">
                    <CommunitySupport />
                  </main>
                  <Footer />
                </ProtectedRoute>
              }
            />

            <Route
              path="/admin"
              element={
                <ProtectedRoute>
                  <DockNavbar />
                  <main className="flex-1">
                    <AdminPanel />
                  </main>
                  <Footer />
                </ProtectedRoute>
              }
            />

            {/* v2 Feature: AI Loan Recommendations (F014) */}
            <Route
              path="/ai-recommendations"
              element={
                <ProtectedRoute>
                  <DockNavbar />
                  <main className="flex-1">
                    <LoanRecommendationsPage />
                  </main>
                  <Footer />
                </ProtectedRoute>
              }
            />

            {/* v2 Feature: AI Financial Assistant (F015) */}
            <Route
              path="/ai-assistant"
              element={
                <ProtectedRoute>
                  <DockNavbar />
                  <main className="flex-1">
                    <AIAssistantPage />
                  </main>
                  <Footer />
                </ProtectedRoute>
              }
            />

            {/* Catch all route - redirect to landing page */}
            <Route path="*" element={<Navigate to="/" replace />} />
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
