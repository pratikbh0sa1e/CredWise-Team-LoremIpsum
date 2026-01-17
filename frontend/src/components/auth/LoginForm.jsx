import React, { useState } from "react";
import { Eye, EyeOff, Mail, Lock, LogIn, AlertCircle } from "lucide-react";
import { Button } from "../ui/button";
import { Card } from "../ui/card";
import ValidatedInput from "../forms/ValidatedInput";
import { ValidationUtils } from "../../lib/validation";
import toast from "react-hot-toast";

const LoginForm = ({ onLogin, onSwitchToSignup, loading }) => {
  const [formData, setFormData] = useState({
    email: "",
    password: "",
    rememberMe: false,
  });

  const [errors, setErrors] = useState({});
  const [touched, setTouched] = useState({});
  const [isSubmitting, setIsSubmitting] = useState(false);

  // Validation rules
  const validationRules = {
    email: (value) => {
      if (!value) return ["Email is required"];
      const validation = ValidationUtils.validateEmail(value);
      return validation.isValid ? [] : validation.errors;
    },
    password: (value) => {
      if (!value) return ["Password is required"];
      return [];
    },
  };

  const handleChange = (name, value) => {
    setFormData((prev) => ({
      ...prev,
      [name]: value,
    }));

    // Clear errors when user starts typing
    if (errors[name]) {
      setErrors((prev) => ({
        ...prev,
        [name]: [],
      }));
    }

    // Validate field if it has been touched
    if (touched[name]) {
      const fieldErrors = validationRules[name](value);
      setErrors((prev) => ({
        ...prev,
        [name]: fieldErrors,
      }));
    }
  };

  const handleBlur = (name) => {
    setTouched((prev) => ({
      ...prev,
      [name]: true,
    }));

    const fieldErrors = validationRules[name](formData[name]);
    setErrors((prev) => ({
      ...prev,
      [name]: fieldErrors,
    }));
  };

  const validateForm = () => {
    const newErrors = {};
    let isValid = true;

    Object.keys(validationRules).forEach((name) => {
      const fieldErrors = validationRules[name](formData[name]);
      if (fieldErrors.length > 0) {
        newErrors[name] = fieldErrors;
        isValid = false;
      }
    });

    setErrors(newErrors);
    setTouched(
      Object.keys(validationRules).reduce((acc, key) => {
        acc[key] = true;
        return acc;
      }, {}),
    );

    return isValid;
  };

  const handleSubmit = async (e) => {
    e.preventDefault();

    if (!validateForm()) {
      toast.error("Please fix the errors in the form");
      return;
    }

    setIsSubmitting(true);

    try {
      const result = await onLogin(formData.email, formData.password);

      if (!result.success) {
        toast.error(result.error || "Login failed");
      }
    } catch (error) {
      toast.error("An unexpected error occurred");
    } finally {
      setIsSubmitting(false);
    }
  };

  const isFormValid = Object.keys(validationRules).every(
    (key) => formData[key] && (!errors[key] || errors[key].length === 0),
  );

  return (
    <Card className="w-full max-w-md mx-auto p-8 bg-white shadow-xl border-0">
      <div className="text-center mb-8">
        <div className="flex items-center justify-center mb-4">
          <div className="w-12 h-12 bg-teal-600 rounded-xl flex items-center justify-center">
            <LogIn className="w-6 h-6 text-white" />
          </div>
        </div>
        <h2 className="text-2xl font-bold text-stone-900 mb-2">Welcome Back</h2>
        <p className="text-stone-600">Sign in to your CredWise account</p>
      </div>

      <form onSubmit={handleSubmit} className="space-y-6">
        <ValidatedInput
          label="Email Address"
          name="email"
          type="email"
          value={formData.email}
          onChange={handleChange}
          onBlur={handleBlur}
          errors={errors.email || []}
          touched={touched.email}
          required
          placeholder="Enter your email"
          realTimeValidation={false}
        />

        <ValidatedInput
          label="Password"
          name="password"
          type="password"
          value={formData.password}
          onChange={handleChange}
          onBlur={handleBlur}
          errors={errors.password || []}
          touched={touched.password}
          required
          placeholder="Enter your password"
        />

        <div className="flex items-center justify-between">
          <div className="flex items-center space-x-2">
            <input
              id="rememberMe"
              type="checkbox"
              checked={formData.rememberMe}
              onChange={(e) => handleChange("rememberMe", e.target.checked)}
              className="h-4 w-4 text-teal-600 focus:ring-teal-500 border-stone-300 rounded"
            />
            <label htmlFor="rememberMe" className="text-sm text-stone-600">
              Remember me
            </label>
          </div>

          <button
            type="button"
            className="text-sm text-teal-600 hover:text-teal-700 font-medium"
          >
            Forgot password?
          </button>
        </div>

        <Button
          type="submit"
          className="w-full bg-teal-600 hover:bg-teal-700 text-white py-3"
          disabled={loading || isSubmitting || !isFormValid}
        >
          {loading || isSubmitting ? (
            <div className="flex items-center space-x-2">
              <div className="animate-spin rounded-full h-4 w-4 border-b-2 border-white"></div>
              <span>Signing In...</span>
            </div>
          ) : (
            "Sign In"
          )}
        </Button>
      </form>

      <div className="mt-8 text-center">
        <p className="text-stone-600">
          Don't have an account?{" "}
          <button
            onClick={onSwitchToSignup}
            className="text-teal-600 hover:text-teal-700 font-medium"
          >
            Create account
          </button>
        </p>
      </div>

      {/* Demo credentials */}
      <div className="mt-6 p-4 bg-yellow-50 rounded-lg border border-yellow-200">
        <div className="flex items-start space-x-2">
          <AlertCircle className="h-4 w-4 text-yellow-600 mt-0.5 flex-shrink-0" />
          <div className="text-xs text-yellow-700">
            <p className="font-medium">Demo Credentials</p>
            <p>Email: demo@credwise.com</p>
            <p>Password: demo123</p>
          </div>
        </div>
      </div>
    </Card>
  );
};

export default LoginForm;
