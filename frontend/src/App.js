import React from 'react'
import { BrowserRouter as Router, Routes, Route } from 'react-router-dom'
import { Toaster } from 'react-hot-toast'

// Pages
import LandingPage from './pages/LandingPage'
import Dashboard from './pages/Dashboard'
import ProfileSetup from './pages/ProfileSetup'
import EMICalculator from './pages/EMICalculator'
import EligibilityChecker from './pages/EligibilityChecker'
import WhatIfSimulator from './pages/WhatIfSimulator'
import CreditTracker from './pages/CreditTracker'
import LoanComparison from './pages/LoanComparison'

// Components
import Navbar from './components/Navbar'
import Footer from './components/Footer'

function App() {
  return (
    <Router>
      <div className="min-h-screen bg-background">
        <Navbar />
        <main className="flex-1">
          <Routes>
            <Route path="/" element={<LandingPage />} />
            <Route path="/dashboard" element={<Dashboard />} />
            <Route path="/profile-setup" element={<ProfileSetup />} />
            <Route path="/emi-calculator" element={<EMICalculator />} />
            <Route path="/eligibility-checker" element={<EligibilityChecker />} />
            <Route path="/what-if-simulator" element={<WhatIfSimulator />} />
            <Route path="/credit-tracker" element={<CreditTracker />} />
            <Route path="/loan-comparison" element={<LoanComparison />} />
          </Routes>
        </main>
        <Footer />
        <Toaster 
          position="top-right"
          toastOptions={{
            duration: 4000,
            style: {
              background: '#fff',
              color: '#1c1917',
              border: '1px solid #e7e5e4',
              borderRadius: '12px',
              padding: '16px',
            },
          }}
        />
      </div>
    </Router>
  )
}

export default App