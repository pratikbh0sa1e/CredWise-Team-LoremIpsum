import React, { useState } from "react";
import { Button } from "../ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "../ui/card";
import {
  User,
  Sparkles,
  CreditCard,
  ChevronRight,
  ChevronLeft,
} from "lucide-react";
import { apiEndpoints } from "../../lib/api";
import { useAuth } from "../../contexts/AuthContext";
import debug from "../../lib/debug";
import toast from "react-hot-toast";

const JOB_TENURE_OPTIONS = [
  { label: "Less than 1 year", value: 0.5 },
  { label: "1–2 years", value: 1.5 },
  { label: "2–5 years", value: 3 },
  { label: "5+ years", value: 7 },
];

const CREDIT_HISTORY_OPTIONS = [
  { label: "No credit history", value: 0 },
  { label: "Less than 1 year", value: 0.5 },
  { label: "1–3 years", value: 2 },
  { label: "3–7 years", value: 5 },
  { label: "7+ years", value: 10 },
];

const MISSED_PAYMENT_OPTIONS = [
  { label: "Never missed a payment", value: 100 },
  { label: "Once or twice", value: 75 },
  { label: "A few times (3–5)", value: 55 },
  { label: "Often (6+)", value: 30 },
];

const CREDIT_UTILIZATION_OPTIONS = [
  { label: "I don't use credit cards", value: 0 },
  { label: "Less than 30%", value: 15 },
  { label: "30–60%", value: 45 },
  { label: "More than 60%", value: 80 },
];

const OptionButton = ({ label, selected, onClick }) => (
  <button
    type="button"
    onClick={onClick}
    className={`w-full text-left px-4 py-3 rounded-lg border-2 text-sm font-medium transition-all ${
      selected
        ? "border-teal-500 bg-teal-50 text-teal-700"
        : "border-stone-200 bg-white text-stone-700 hover:border-teal-300 hover:bg-teal-50/50"
    }`}
  >
    {label}
  </button>
);

const SimpleOnboarding = ({ onComplete, onSkip }) => {
  const { user } = useAuth();
  const [step, setStep] = useState(1);
  const [isSubmitting, setIsSubmitting] = useState(false);

  // Step 1 — basic financial info
  const [step1, setStep1] = useState({
    name: user?.full_name || "",
    age: "",
    monthly_income: "",
    monthly_expenses: "",
    existing_emis: "0",
    employment_type: "salaried",
  });

  // Step 2 — credit profile
  const [step2, setStep2] = useState({
    job_tenure: null, // employment_stability
    credit_history: null, // credit_history_length
    missed_payments: null, // payment_history_score
    credit_utilization: null, // credit_utilization_ratio
  });

  const step1Valid =
    step1.name.trim() &&
    step1.age &&
    parseInt(step1.age) >= 18 &&
    step1.monthly_income &&
    parseFloat(step1.monthly_income) > 0;

  const handleSubmit = async () => {
    setIsSubmitting(true);
    try {
      const profileData = {
        name: step1.name,
        age: parseInt(step1.age),
        employment_type: step1.employment_type,
        monthly_income: parseFloat(step1.monthly_income),
        monthly_expenses: parseFloat(step1.monthly_expenses) || 0,
        existing_emis: parseFloat(step1.existing_emis) || 0,
        // Credit profile fields — use selected values or sensible defaults
        employment_stability:
          step2.job_tenure ?? (step1.employment_type === "salaried" ? 3 : 2),
        credit_history_length:
          step2.credit_history ?? Math.max(1, (parseInt(step1.age) - 18) / 2),
        payment_history_score: step2.missed_payments ?? 85,
        credit_utilization_ratio: step2.credit_utilization ?? 25,
      };

      const response = await apiEndpoints.createProfile(profileData);
      if (response.data) {
        toast.success(
          "Profile created! Your credit score has been calculated 🎉",
        );
        onComplete(response.data);
      }
    } catch (error) {
      debug.error("Error creating profile:", error);
      toast.error("Failed to create profile. Please try again.");
    } finally {
      setIsSubmitting(false);
    }
  };

  return (
    <div className="min-h-screen bg-gradient-to-br from-teal-50 to-blue-50 flex items-center justify-center p-4">
      <Card className="w-full max-w-lg mx-auto shadow-xl">
        <CardHeader className="text-center pb-4">
          <div className="flex items-center justify-center mb-3">
            <div className="w-14 h-14 bg-teal-600 rounded-2xl flex items-center justify-center">
              {step === 1 ? (
                <User className="w-7 h-7 text-white" />
              ) : (
                <CreditCard className="w-7 h-7 text-white" />
              )}
            </div>
          </div>
          <CardTitle className="text-xl font-bold">
            {step === 1 ? "Welcome to CredWise!" : "Credit Profile"}
          </CardTitle>
          <p className="text-stone-500 text-sm mt-1">
            {step === 1
              ? "Step 1 of 2 — Basic financial info"
              : "Step 2 of 2 — Helps us calculate your credit score accurately"}
          </p>
          {/* Progress bar */}
          <div className="flex gap-2 mt-3">
            <div className="h-1.5 flex-1 rounded-full bg-teal-500" />
            <div
              className={`h-1.5 flex-1 rounded-full ${step === 2 ? "bg-teal-500" : "bg-stone-200"}`}
            />
          </div>
        </CardHeader>

        <CardContent>
          {step === 1 && (
            <div className="space-y-4">
              <div>
                <label className="block text-sm font-medium mb-1">
                  Full Name *
                </label>
                <input
                  type="text"
                  value={step1.name}
                  onChange={(e) =>
                    setStep1((p) => ({ ...p, name: e.target.value }))
                  }
                  className="w-full px-3 py-2 border rounded-lg focus:ring-2 focus:ring-teal-500 focus:outline-none"
                  placeholder="Your name"
                  required
                />
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-sm font-medium mb-1">
                    Age *
                  </label>
                  <input
                    type="number"
                    value={step1.age}
                    onChange={(e) =>
                      setStep1((p) => ({ ...p, age: e.target.value }))
                    }
                    className="w-full px-3 py-2 border rounded-lg focus:ring-2 focus:ring-teal-500 focus:outline-none"
                    min="18"
                    max="100"
                    placeholder="25"
                  />
                </div>
                <div>
                  <label className="block text-sm font-medium mb-1">
                    Employment *
                  </label>
                  <select
                    value={step1.employment_type}
                    onChange={(e) =>
                      setStep1((p) => ({
                        ...p,
                        employment_type: e.target.value,
                      }))
                    }
                    className="w-full px-3 py-2 border rounded-lg focus:ring-2 focus:ring-teal-500 focus:outline-none text-sm"
                  >
                    <option value="salaried">Salaried</option>
                    <option value="self_employed">Self Employed</option>
                    <option value="business_owner">Business Owner</option>
                    <option value="freelancer">Freelancer</option>
                    <option value="student">Student</option>
                    <option value="retired">Retired</option>
                  </select>
                </div>
              </div>

              <div>
                <label className="block text-sm font-medium mb-1">
                  Monthly Income (₹) *
                </label>
                <input
                  type="number"
                  value={step1.monthly_income}
                  onChange={(e) =>
                    setStep1((p) => ({ ...p, monthly_income: e.target.value }))
                  }
                  className="w-full px-3 py-2 border rounded-lg focus:ring-2 focus:ring-teal-500 focus:outline-none"
                  placeholder="50000"
                  min="0"
                />
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-sm font-medium mb-1">
                    Monthly Expenses (₹)
                  </label>
                  <input
                    type="number"
                    value={step1.monthly_expenses}
                    onChange={(e) =>
                      setStep1((p) => ({
                        ...p,
                        monthly_expenses: e.target.value,
                      }))
                    }
                    className="w-full px-3 py-2 border rounded-lg focus:ring-2 focus:ring-teal-500 focus:outline-none"
                    placeholder="20000"
                    min="0"
                  />
                </div>
                <div>
                  <label className="block text-sm font-medium mb-1">
                    Existing EMIs (₹)
                  </label>
                  <input
                    type="number"
                    value={step1.existing_emis}
                    onChange={(e) =>
                      setStep1((p) => ({ ...p, existing_emis: e.target.value }))
                    }
                    className="w-full px-3 py-2 border rounded-lg focus:ring-2 focus:ring-teal-500 focus:outline-none"
                    placeholder="0"
                    min="0"
                  />
                </div>
              </div>

              <div className="flex gap-3 pt-2">
                <Button
                  type="button"
                  variant="outline"
                  onClick={onSkip}
                  className="flex-1"
                >
                  Skip for Now
                </Button>
                <Button
                  type="button"
                  disabled={!step1Valid}
                  onClick={() => setStep(2)}
                  className="flex-1 bg-teal-600 hover:bg-teal-700 flex items-center justify-center gap-2"
                >
                  Next <ChevronRight className="w-4 h-4" />
                </Button>
              </div>
            </div>
          )}

          {step === 2 && (
            <div className="space-y-5">
              {/* Job tenure */}
              <div>
                <label className="block text-sm font-semibold mb-2">
                  How long have you been at your current job?
                </label>
                <div className="space-y-2">
                  {JOB_TENURE_OPTIONS.map((opt) => (
                    <OptionButton
                      key={opt.value}
                      label={opt.label}
                      selected={step2.job_tenure === opt.value}
                      onClick={() =>
                        setStep2((p) => ({ ...p, job_tenure: opt.value }))
                      }
                    />
                  ))}
                </div>
              </div>

              {/* Credit history */}
              <div>
                <label className="block text-sm font-semibold mb-2">
                  How long have you had credit cards or loans?
                </label>
                <div className="space-y-2">
                  {CREDIT_HISTORY_OPTIONS.map((opt) => (
                    <OptionButton
                      key={opt.value}
                      label={opt.label}
                      selected={step2.credit_history === opt.value}
                      onClick={() =>
                        setStep2((p) => ({ ...p, credit_history: opt.value }))
                      }
                    />
                  ))}
                </div>
              </div>

              {/* Missed payments */}
              <div>
                <label className="block text-sm font-semibold mb-2">
                  Have you ever missed a loan or credit card payment?
                </label>
                <div className="space-y-2">
                  {MISSED_PAYMENT_OPTIONS.map((opt) => (
                    <OptionButton
                      key={opt.value}
                      label={opt.label}
                      selected={step2.missed_payments === opt.value}
                      onClick={() =>
                        setStep2((p) => ({ ...p, missed_payments: opt.value }))
                      }
                    />
                  ))}
                </div>
              </div>

              {/* Credit utilization */}
              <div>
                <label className="block text-sm font-semibold mb-2">
                  What % of your credit card limit do you typically use?
                </label>
                <div className="space-y-2">
                  {CREDIT_UTILIZATION_OPTIONS.map((opt) => (
                    <OptionButton
                      key={opt.value}
                      label={opt.label}
                      selected={step2.credit_utilization === opt.value}
                      onClick={() =>
                        setStep2((p) => ({
                          ...p,
                          credit_utilization: opt.value,
                        }))
                      }
                    />
                  ))}
                </div>
              </div>

              <div className="flex gap-3 pt-2">
                <Button
                  type="button"
                  variant="outline"
                  onClick={() => setStep(1)}
                  className="flex-1 flex items-center justify-center gap-2"
                >
                  <ChevronLeft className="w-4 h-4" /> Back
                </Button>
                <Button
                  type="button"
                  onClick={handleSubmit}
                  disabled={isSubmitting}
                  className="flex-1 bg-teal-600 hover:bg-teal-700 flex items-center justify-center gap-2"
                >
                  <Sparkles className="w-4 h-4" />
                  {isSubmitting ? "Calculating..." : "Get My Score"}
                </Button>
              </div>

              <p className="text-xs text-stone-400 text-center">
                Step 2 is optional — we'll use smart defaults if you skip any
                question
              </p>
            </div>
          )}
        </CardContent>
      </Card>
    </div>
  );
};

export default SimpleOnboarding;
