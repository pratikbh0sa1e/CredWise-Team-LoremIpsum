import React, { useState, useEffect } from "react";
import { Link } from "react-router-dom";
import {
  ArrowRight,
  Brain,
  Shield,
  Users,
  TrendingUp,
  Calculator,
  CheckCircle,
  BarChart3,
  Lightbulb,
  Star,
  Menu,
  X,
} from "lucide-react";
import { Button } from "../components/ui/button";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "../components/ui/card";
import { useAuth } from "../contexts/AuthContext";
import { api } from "../lib/api";

const features = [
  {
    icon: Brain,
    title: "Explainable AI Decisions",
    description:
      "Get clear, human-readable explanations for every loan decision. No black boxes, just transparent reasoning.",
    color: "bg-blue-50 text-blue-600",
  },
  {
    icon: Calculator,
    title: "Smart EMI Calculator",
    description:
      "Calculate EMIs for personal, education, and home loans with interactive sliders and real-time updates.",
    color: "bg-green-50 text-green-600",
  },
  {
    icon: TrendingUp,
    title: "What-If Simulator",
    description:
      "Visualize how changes in income, expenses, or loan terms affect your eligibility and EMI.",
    color: "bg-purple-50 text-purple-600",
  },
  {
    icon: BarChart3,
    title: "Credit Score Tracking",
    description:
      "Monitor your credit health with trend analysis and personalized improvement recommendations.",
    color: "bg-orange-50 text-orange-600",
  },
  {
    icon: CheckCircle,
    title: "Eligibility Checker",
    description:
      "Instant loan eligibility assessment with detailed reasons and actionable suggestions.",
    color: "bg-teal-50 text-teal-600",
  },
  {
    icon: Shield,
    title: "Ethical & Transparent",
    description:
      "Built with fairness in mind, promoting financial inclusion and reducing bias in credit decisions.",
    color: "bg-red-50 text-red-600",
  },
];

const testimonials = [
  {
    name: "Priya Sharma",
    role: "First-time Home Buyer",
    content:
      "CredWise AI helped me understand exactly what I needed to improve my credit score. The explanations were so clear!",
    rating: 5,
  },
  {
    name: "Rajesh Kumar",
    role: "Small Business Owner",
    content:
      "The What-If simulator showed me how reducing my expenses could improve my loan eligibility. Game changer!",
    rating: 5,
  },
  {
    name: "Anita Patel",
    role: "Recent Graduate",
    content:
      "As someone new to credit, this platform made everything so easy to understand. No confusing jargon!",
    rating: 5,
  },
];

export default function LandingPage() {
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);
  const { user, isAuthenticated } = useAuth();

  // Warm up the server on landing page load
  useEffect(() => {
    const warmUpServer = async () => {
      try {
        // Make a simple API call to wake up the server
        await api.get("/health");
        console.log("✅ Server warmed up successfully");
      } catch (error) {
        // Silent fail - this is just for warming up
        console.log("🔥 Server warming up in background...");
      }
    };

    // Warm up server after a short delay to not block initial page render
    const timer = setTimeout(warmUpServer, 1000);

    return () => clearTimeout(timer);
  }, []);

  return (
    <div className="flex flex-col">
      {/* Navigation Header */}
      <header className="bg-white/95 backdrop-blur-md border-b border-stone-200 sticky top-0 z-50">
        <nav className="mx-auto flex max-w-7xl items-center justify-between p-4 lg:px-6 xl:px-8">
          {/* Logo */}
          <div className="flex items-center">
            <Link to="/" className="-m-1.5 p-1.5 flex items-center space-x-2">
              <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-teal-600">
                <span className="text-sm font-bold text-white">CW</span>
              </div>
              <span className="text-xl font-heading font-bold text-stone-900">
                CredWise
              </span>
            </Link>
          </div>

          {/* Mobile menu button */}
          <div className="flex md:hidden">
            <button
              type="button"
              className="-m-2.5 inline-flex items-center justify-center rounded-md p-2.5 text-stone-700"
              onClick={() => setMobileMenuOpen(true)}
            >
              <span className="sr-only">Open main menu</span>
              <Menu className="h-6 w-6" aria-hidden="true" />
            </button>
          </div>

          {/* Desktop Navigation */}
          <div className="hidden md:flex md:items-center md:space-x-6">
            {isAuthenticated ? (
              <>
                <Link
                  to="/dashboard"
                  className="text-sm font-medium text-stone-600 hover:text-stone-900"
                >
                  Dashboard
                </Link>
                <Link to={user?.is_admin ? "/admin" : "/dashboard"}>
                  <Button size="sm">
                    {user?.is_admin ? "Admin Panel" : "Go to Dashboard"}
                  </Button>
                </Link>
              </>
            ) : (
              <>
                <Link
                  to="/auth"
                  className="text-sm font-medium text-stone-600 hover:text-stone-900"
                >
                  Sign In
                </Link>
                <Link to="/auth">
                  <Button size="sm">Get Started</Button>
                </Link>
              </>
            )}
          </div>
        </nav>

        {/* Mobile menu */}
        {mobileMenuOpen && (
          <div className="md:hidden">
            <div className="fixed inset-0 z-50" />
            <div className="fixed inset-y-0 right-0 z-50 w-full overflow-y-auto bg-white px-6 py-6 sm:max-w-sm sm:ring-1 sm:ring-stone-900/10">
              <div className="flex items-center justify-between">
                <Link
                  to="/"
                  className="-m-1.5 p-1.5 flex items-center space-x-2"
                >
                  <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-teal-600">
                    <span className="text-sm font-bold text-white">CW</span>
                  </div>
                  <span className="text-xl font-heading font-bold text-stone-900">
                    CredWise
                  </span>
                </Link>
                <button
                  type="button"
                  className="-m-2.5 rounded-md p-2.5 text-stone-700"
                  onClick={() => setMobileMenuOpen(false)}
                >
                  <span className="sr-only">Close menu</span>
                  <X className="h-6 w-6" aria-hidden="true" />
                </button>
              </div>
              <div className="mt-6 flow-root">
                <div className="-my-6 divide-y divide-stone-500/10">
                  <div className="space-y-2 py-6">
                    {isAuthenticated ? (
                      <>
                        <Link
                          to="/dashboard"
                          className="block rounded-lg px-3 py-2 text-base font-semibold leading-7 text-stone-900 hover:bg-stone-50"
                          onClick={() => setMobileMenuOpen(false)}
                        >
                          Dashboard
                        </Link>
                        <Link
                          to={user?.is_admin ? "/admin" : "/dashboard"}
                          className="block rounded-lg px-3 py-2 text-base font-semibold leading-7 text-white bg-teal-600 hover:bg-teal-700"
                          onClick={() => setMobileMenuOpen(false)}
                        >
                          {user?.is_admin ? "Admin Panel" : "Go to Dashboard"}
                        </Link>
                      </>
                    ) : (
                      <>
                        <Link
                          to="/auth"
                          className="block rounded-lg px-3 py-2 text-base font-semibold leading-7 text-stone-900 hover:bg-stone-50"
                          onClick={() => setMobileMenuOpen(false)}
                        >
                          Sign In
                        </Link>
                        <Link
                          to="/auth"
                          className="block rounded-lg px-3 py-2 text-base font-semibold leading-7 text-white bg-teal-600 hover:bg-teal-700"
                          onClick={() => setMobileMenuOpen(false)}
                        >
                          Get Started
                        </Link>
                      </>
                    )}
                  </div>
                </div>
              </div>
            </div>
          </div>
        )}

        {/* Click outside to close mobile menu */}
        {mobileMenuOpen && (
          <div
            className="fixed inset-0 z-40"
            onClick={() => setMobileMenuOpen(false)}
          />
        )}
      </header>
      {/* Hero Section */}
      <section className="relative overflow-hidden bg-gradient-to-br from-teal-50 to-stone-100 py-24 sm:py-32">
        <div className="mx-auto max-w-7xl px-6 lg:px-8">
          <div className="mx-auto max-w-2xl text-center">
            <div className="mb-8 flex justify-center">
              <div className="relative rounded-full px-3 py-1 text-sm leading-6 text-stone-600 ring-1 ring-stone-900/10 hover:ring-stone-900/20">
                Empowering financial decisions with AI transparency.{" "}
                <Link
                  to={
                    isAuthenticated
                      ? user?.is_admin
                        ? "/admin"
                        : "/dashboard"
                      : "/auth"
                  }
                  className="font-semibold text-primary"
                >
                  <span className="absolute inset-0" aria-hidden="true" />
                  {isAuthenticated ? "Go to Dashboard" : "Get started"}{" "}
                  <span aria-hidden="true">&rarr;</span>
                </Link>
              </div>
            </div>
            <h1 className="text-4xl font-heading font-bold tracking-tight text-stone-900 sm:text-6xl">
              Your AI-Powered <span className="text-primary">CredWise</span>
            </h1>
            <p className="mt-6 text-lg leading-8 text-stone-600">
              Make informed financial decisions with explainable AI. Understand
              your credit health, explore loan options, and get personalized
              guidance—all with complete transparency.
            </p>
            <div className="mt-10 flex items-center justify-center gap-x-6">
              <Link
                to={
                  isAuthenticated
                    ? user?.is_admin
                      ? "/admin"
                      : "/dashboard"
                    : "/auth"
                }
              >
                <Button size="lg" className="flex items-center space-x-2">
                  <span>
                    {isAuthenticated
                      ? user?.is_admin
                        ? "Admin Panel"
                        : "Go to Dashboard"
                      : "Start Your Journey"}
                  </span>
                  <ArrowRight className="h-4 w-4" />
                </Button>
              </Link>
              <Link to={isAuthenticated ? "/emi-calculator" : "/auth"}>
                <Button variant="outline" size="lg">
                  {isAuthenticated ? "EMI Calculator" : "Try EMI Calculator"}
                </Button>
              </Link>
            </div>
          </div>
        </div>

        {/* Background decoration */}
        <div className="absolute inset-x-0 top-[calc(100%-13rem)] -z-10 transform-gpu overflow-hidden blur-3xl sm:top-[calc(100%-30rem)]">
          <div className="relative left-[calc(50%+3rem)] aspect-[1155/678] w-[36.125rem] -translate-x-1/2 bg-gradient-to-tr from-primary to-secondary opacity-20 sm:left-[calc(50%+36rem)] sm:w-[72.1875rem]" />
        </div>
      </section>

      {/* Features Section */}
      <section className="py-24 sm:py-32">
        <div className="mx-auto max-w-7xl px-6 lg:px-8">
          <div className="mx-auto max-w-2xl text-center">
            <h2 className="text-3xl font-heading font-bold tracking-tight text-stone-900 sm:text-4xl">
              Everything you need for smart credit decisions
            </h2>
            <p className="mt-4 text-lg leading-8 text-stone-600">
              Our platform combines AI intelligence with human-friendly
              explanations to guide your financial journey.
            </p>
          </div>

          <div className="mx-auto mt-16 max-w-2xl sm:mt-20 lg:mt-24 lg:max-w-none">
            <dl className="grid max-w-xl grid-cols-1 gap-x-8 gap-y-16 lg:max-w-none lg:grid-cols-3">
              {features.map((feature) => {
                const Icon = feature.icon;
                return (
                  <div key={feature.title} className="flex flex-col">
                    <dt className="flex items-center gap-x-3 text-base font-semibold leading-7 text-stone-900">
                      <div
                        className={`flex h-10 w-10 items-center justify-center rounded-lg ${feature.color}`}
                      >
                        <Icon className="h-5 w-5" />
                      </div>
                      {feature.title}
                    </dt>
                    <dd className="mt-4 flex flex-auto flex-col text-base leading-7 text-stone-600">
                      <p className="flex-auto">{feature.description}</p>
                    </dd>
                  </div>
                );
              })}
            </dl>
          </div>
        </div>
      </section>

      {/* How It Works Section */}
      <section className="bg-stone-50 py-24 sm:py-32">
        <div className="mx-auto max-w-7xl px-6 lg:px-8">
          <div className="mx-auto max-w-2xl text-center">
            <h2 className="text-3xl font-heading font-bold tracking-tight text-stone-900 sm:text-4xl">
              How CredWise AI Works
            </h2>
            <p className="mt-4 text-lg leading-8 text-stone-600">
              Simple steps to understand and improve your credit health
            </p>
          </div>

          <div className="mx-auto mt-16 max-w-2xl sm:mt-20 lg:mt-24 lg:max-w-none">
            <div className="grid grid-cols-1 gap-8 lg:grid-cols-3">
              <Card className="text-center">
                <CardHeader>
                  <div className="mx-auto flex h-16 w-16 items-center justify-center rounded-full bg-primary/10">
                    <Users className="h-8 w-8 text-primary" />
                  </div>
                  <CardTitle>1. Create Your Profile</CardTitle>
                </CardHeader>
                <CardContent>
                  <CardDescription>
                    Share your financial information securely. We use simulated
                    data to protect your privacy while providing realistic
                    insights.
                  </CardDescription>
                </CardContent>
              </Card>

              <Card className="text-center">
                <CardHeader>
                  <div className="mx-auto flex h-16 w-16 items-center justify-center rounded-full bg-primary/10">
                    <Lightbulb className="h-8 w-8 text-primary" />
                  </div>
                  <CardTitle>2. Get AI Analysis</CardTitle>
                </CardHeader>
                <CardContent>
                  <CardDescription>
                    Our explainable AI analyzes your profile and provides clear,
                    understandable reasons for loan decisions and credit
                    recommendations.
                  </CardDescription>
                </CardContent>
              </Card>

              <Card className="text-center">
                <CardHeader>
                  <div className="mx-auto flex h-16 w-16 items-center justify-center rounded-full bg-primary/10">
                    <TrendingUp className="h-8 w-8 text-primary" />
                  </div>
                  <CardTitle>3. Improve & Track</CardTitle>
                </CardHeader>
                <CardContent>
                  <CardDescription>
                    Follow personalized recommendations, simulate different
                    scenarios, and track your progress toward better credit
                    health.
                  </CardDescription>
                </CardContent>
              </Card>
            </div>
          </div>
        </div>
      </section>

      {/* Testimonials Section */}
      <section className="py-24 sm:py-32">
        <div className="mx-auto max-w-7xl px-6 lg:px-8">
          <div className="mx-auto max-w-2xl text-center">
            <h2 className="text-3xl font-heading font-bold tracking-tight text-stone-900 sm:text-4xl">
              Trusted by thousands of users
            </h2>
            <p className="mt-4 text-lg leading-8 text-stone-600">
              See how CredWise AI has helped people make better financial
              decisions
            </p>
          </div>

          <div className="mx-auto mt-16 grid max-w-2xl grid-cols-1 gap-8 lg:mx-0 lg:max-w-none lg:grid-cols-3">
            {testimonials.map((testimonial, index) => (
              <Card key={index}>
                <CardHeader>
                  <div className="flex items-center space-x-1">
                    {[...Array(testimonial.rating)].map((_, i) => (
                      <Star
                        key={i}
                        className="h-4 w-4 fill-yellow-400 text-yellow-400"
                      />
                    ))}
                  </div>
                </CardHeader>
                <CardContent>
                  <blockquote className="text-stone-600 mb-4">
                    "{testimonial.content}"
                  </blockquote>
                  <div>
                    <div className="font-semibold text-stone-900">
                      {testimonial.name}
                    </div>
                    <div className="text-sm text-stone-500">
                      {testimonial.role}
                    </div>
                  </div>
                </CardContent>
              </Card>
            ))}
          </div>
        </div>
      </section>

      {/* CTA Section */}
      <section className="bg-primary py-24 sm:py-32">
        <div className="mx-auto max-w-7xl px-6 lg:px-8">
          <div className="mx-auto max-w-2xl text-center">
            <h2 className="text-3xl font-heading font-bold tracking-tight text-white sm:text-4xl">
              Ready to take control of your credit health?
            </h2>
            <p className="mx-auto mt-6 max-w-xl text-lg leading-8 text-teal-100">
              Join thousands of users who have improved their financial
              understanding with CredWise AI. Start your journey today—it's free
              and takes less than 5 minutes.
            </p>
            <div className="mt-10 flex items-center justify-center gap-x-6">
              <Link
                to={
                  isAuthenticated
                    ? user?.is_admin
                      ? "/admin"
                      : "/dashboard"
                    : "/auth"
                }
              >
                <Button
                  size="lg"
                  variant="secondary"
                  className="flex items-center space-x-2"
                >
                  <span>
                    {isAuthenticated
                      ? user?.is_admin
                        ? "Admin Panel"
                        : "Go to Dashboard"
                      : "Get Started Now"}
                  </span>
                  <ArrowRight className="h-4 w-4" />
                </Button>
              </Link>
              <Link
                to={isAuthenticated ? "/dashboard" : "/auth"}
                className="text-sm font-semibold leading-6 text-white hover:text-teal-100"
              >
                {isAuthenticated ? "Dashboard" : "Sign In"}{" "}
                <span aria-hidden="true">→</span>
              </Link>
            </div>
          </div>
        </div>
      </section>

      {/* Footer */}
      <footer className="bg-stone-900 text-white py-12">
        <div className="mx-auto max-w-7xl px-6 lg:px-8">
          <div className="grid grid-cols-1 md:grid-cols-4 gap-8">
            <div className="col-span-1 md:col-span-2">
              <div className="flex items-center space-x-2 mb-4">
                <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-teal-600">
                  <span className="text-sm font-bold text-white">CW</span>
                </div>
                <span className="text-xl font-heading font-bold">CredWise</span>
              </div>
              <p className="text-stone-400 max-w-md">
                Empowering financial decisions with transparent AI. Make
                informed choices about your credit health and loan options.
              </p>
            </div>

            <div>
              <h3 className="font-semibold mb-4">Product</h3>
              <ul className="space-y-2 text-stone-400">
                <li>
                  <Link
                    to={isAuthenticated ? "/emi-calculator" : "/auth"}
                    className="hover:text-white"
                  >
                    EMI Calculator
                  </Link>
                </li>
                <li>
                  <Link
                    to={isAuthenticated ? "/credit-tracker" : "/auth"}
                    className="hover:text-white"
                  >
                    Credit Tracker
                  </Link>
                </li>
                <li>
                  <Link
                    to={isAuthenticated ? "/what-if-simulator" : "/auth"}
                    className="hover:text-white"
                  >
                    What-If Simulator
                  </Link>
                </li>
                <li>
                  <Link
                    to={isAuthenticated ? "/eligibility-checker" : "/auth"}
                    className="hover:text-white"
                  >
                    Eligibility Checker
                  </Link>
                </li>
              </ul>
            </div>

            <div>
              <h3 className="font-semibold mb-4">Company</h3>
              <ul className="space-y-2 text-stone-400">
                <li>
                  <Link
                    to={
                      isAuthenticated
                        ? user?.is_admin
                          ? "/admin"
                          : "/dashboard"
                        : "/auth"
                    }
                    className="hover:text-white"
                  >
                    {isAuthenticated
                      ? user?.is_admin
                        ? "Admin Panel"
                        : "Dashboard"
                      : "Get Started"}
                  </Link>
                </li>
                {!isAuthenticated && (
                  <li>
                    <Link to="/auth" className="hover:text-white">
                      Sign In
                    </Link>
                  </li>
                )}
              </ul>
            </div>
          </div>

          <div className="border-t border-stone-800 mt-8 pt-8 text-center text-stone-400">
            <p>
              &copy; 2026 CredWise. All rights reserved. Built with transparency
              and fairness in mind.
            </p>
          </div>
        </div>
      </footer>
    </div>
  );
}
