import React, { Suspense, lazy } from "react";
import {
  BrowserRouter as Router,
  Routes,
  Route,
  Navigate,
} from "react-router-dom";
import { Toaster } from "react-hot-toast";

// Auth Context
import { AuthProvider } from "./contexts/AuthContext";

// Lazy-loaded pages for code splitting
const AuthPage = lazy(() => import("./pages/AuthPage"));
const LandingPage = lazy(() => import("./pages/LandingPage"));
const Dashboard = lazy(() => import("./pages/Dashboard"));
const ProfileSetup = lazy(() => import("./pages/ProfileSetup"));
const EMICalculator = lazy(() => import("./pages/EMICalculator"));
const EligibilityChecker = lazy(() => import("./pages/EligibilityChecker"));
const WhatIfSimulator = lazy(() => import("./pages/WhatIfSimulator"));
const CreditTracker = lazy(() => import("./pages/CreditTracker"));
const LoanComparison = lazy(() => import("./pages/LoanComparison"));
const SmartForecasting = lazy(() => import("./pages/SmartForecasting"));
const CreditCardBrowser = lazy(() => import("./pages/CreditCardBrowser"));
const CreditImpactSimulator = lazy(
  () => import("./pages/CreditImpactSimulator"),
);
const CommunitySupport = lazy(() => import("./pages/CommunitySupport"));
const AdminPanel = lazy(() => import("./pages/AdminPanel"));

// v2 Features (F014)
const LoanRecommendationsPage = lazy(
  () => import("./features/loan-recommendations/LoanRecommendationsPage"),
);

// v2 Features (F015) - AI Financial Assistant
const AIAssistantPage = lazy(
  () => import("./features/ai-assistant/AIAssistantPage"),
);

// Components
import DockNavbar from "./components/DockNavbar";
import Footer from "./components/Footer";
import ProtectedRoute from "./components/auth/ProtectedRoute";

const PageFallback = () => (
  <div className="min-h-screen flex items-center justify-center bg-background">
    <div className="animate-spin rounded-full h-10 w-10 border-b-2 border-teal-600" />
  </div>
);

function App() {
  return (
    <AuthProvider>
      <Router>
        <div className="min-h-screen bg-background">
          <Suspense fallback={<PageFallback />}>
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
              element={<Navigate to="/ai-recommendations" replace />}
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
          </Suspense>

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
