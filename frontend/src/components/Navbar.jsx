import React, { useState } from "react";
import { Link, useLocation } from "react-router-dom";
import {
  Menu,
  X,
  Brain,
  User,
  Calculator,
  CheckCircle,
  TrendingUp,
  BarChart3,
  GitCompare,
  LogOut,
  Settings,
} from "lucide-react";
import { Button } from "./ui/button";
import { cn } from "../lib/utils";
import { useAuth } from "../contexts/AuthContext";

const navigation = [
  {
    name: "Dashboard",
    shortName: "Dashboard",
    href: "/dashboard",
    icon: BarChart3,
  },
  {
    name: "EMI Calculator",
    shortName: "EMI Calc",
    href: "/emi-calculator",
    icon: Calculator,
  },
  {
    name: "Eligibility Check",
    shortName: "Eligibility",
    href: "/eligibility-checker",
    icon: CheckCircle,
  },
  {
    name: "What-If Simulator",
    shortName: "What-If",
    href: "/what-if-simulator",
    icon: TrendingUp,
  },
  {
    name: "Credit Tracker",
    shortName: "Credit",
    href: "/credit-tracker",
    icon: BarChart3,
  },
  {
    name: "Loan Comparison",
    shortName: "Compare",
    href: "/loan-comparison",
    icon: GitCompare,
  },
  {
    name: "Admin Panel",
    shortName: "Admin",
    href: "/admin",
    icon: Settings,
  },
];

export default function Navbar() {
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);
  const [userMenuOpen, setUserMenuOpen] = useState(false);
  const location = useLocation();
  const { user, logout } = useAuth();

  const handleLogout = () => {
    logout();
    setUserMenuOpen(false);
    setMobileMenuOpen(false);
  };

  return (
    <header className="bg-white/95 backdrop-blur-md border-b border-stone-200 sticky top-0 z-50">
      <nav
        className="mx-auto flex max-w-7xl items-center p-4 lg:px-6 xl:px-8"
        aria-label="Global"
      >
        {/* Logo - Extreme Left */}
        <div className="flex items-center flex-shrink-0">
          <Link to="/" className="-m-1.5 p-1.5 flex items-center space-x-2">
            <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-teal-600">
              <span className="text-sm font-bold text-white">CW</span>
            </div>
            <span className="text-xl font-heading font-bold text-stone-900">
              CredWise
            </span>
          </Link>
        </div>

        {/* Navigation Links - Center */}
        <div className="flex-1 flex justify-center">
          <div className="hidden lg:flex lg:gap-x-4 xl:gap-x-6">
            {navigation.map((item) => {
              const Icon = item.icon;

              // Hide admin panel for non-admin users
              if (item.href === "/admin" && !user?.is_admin) {
                return null;
              }

              return (
                <Link
                  key={item.name}
                  to={item.href}
                  className={cn(
                    "flex items-center space-x-2 text-sm font-medium leading-6 px-2 xl:px-3 py-2 rounded-lg transition-colors whitespace-nowrap",
                    location.pathname === item.href
                      ? "text-teal-600 bg-teal-50"
                      : "text-stone-600 hover:text-stone-900 hover:bg-stone-50",
                  )}
                >
                  <Icon className="h-4 w-4 flex-shrink-0" />
                  <span className="hidden xl:block">{item.name}</span>
                  <span className="xl:hidden text-xs">{item.shortName}</span>
                </Link>
              );
            })}
          </div>
        </div>

        {/* Profile Menu - Extreme Right */}
        <div className="flex items-center flex-shrink-0">
          {/* Mobile menu button */}
          <div className="flex md:hidden mr-2">
            <button
              type="button"
              className="-m-2.5 inline-flex items-center justify-center rounded-md p-2.5 text-stone-700"
              onClick={() => setMobileMenuOpen(true)}
            >
              <span className="sr-only">Open main menu</span>
              <Menu className="h-6 w-6" aria-hidden="true" />
            </button>
          </div>

          {user && (
            <div className="relative">
              <button
                onClick={() => setUserMenuOpen(!userMenuOpen)}
                className="flex items-center space-x-2 text-sm font-medium text-stone-700 hover:text-stone-900 px-3 py-2 rounded-lg hover:bg-stone-50 transition-colors"
              >
                <div className="w-8 h-8 bg-teal-600 rounded-full flex items-center justify-center flex-shrink-0">
                  <span className="text-white text-sm font-medium">
                    {user.full_name?.charAt(0)?.toUpperCase() || "U"}
                  </span>
                </div>
                <span className="hidden sm:block truncate max-w-32">
                  {user.full_name}
                </span>
              </button>

              {userMenuOpen && (
                <div className="absolute right-0 mt-2 w-48 bg-white rounded-lg shadow-lg border border-stone-200 py-1 z-50">
                  <div className="px-4 py-2 border-b border-stone-100">
                    <p className="text-sm font-medium text-stone-900 truncate">
                      {user.full_name}
                    </p>
                    <p className="text-xs text-stone-500 truncate">
                      {user.email}
                    </p>
                  </div>
                  <Link
                    to="/profile-setup"
                    className="flex items-center space-x-2 px-4 py-2 text-sm text-stone-700 hover:bg-stone-50"
                    onClick={() => setUserMenuOpen(false)}
                  >
                    <Settings className="h-4 w-4" />
                    <span>Profile Settings</span>
                  </Link>
                  <button
                    onClick={handleLogout}
                    className="flex items-center space-x-2 w-full px-4 py-2 text-sm text-red-600 hover:bg-red-50"
                  >
                    <LogOut className="h-4 w-4" />
                    <span>Sign Out</span>
                  </button>
                </div>
              )}
            </div>
          )}
        </div>
      </nav>

      {/* Mobile menu */}
      {mobileMenuOpen && (
        <div className="md:hidden">
          <div className="fixed inset-0 z-50" />
          <div className="fixed inset-y-0 right-0 z-50 w-full overflow-y-auto bg-white px-6 py-6 sm:max-w-sm sm:ring-1 sm:ring-stone-900/10">
            <div className="flex items-center justify-between">
              <Link to="/" className="-m-1.5 p-1.5 flex items-center space-x-2">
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
                {user && (
                  <div className="py-6">
                    <div className="flex items-center space-x-3 px-3 py-2">
                      <div className="w-10 h-10 bg-teal-600 rounded-full flex items-center justify-center flex-shrink-0">
                        <span className="text-white font-medium">
                          {user.full_name?.charAt(0)?.toUpperCase() || "U"}
                        </span>
                      </div>
                      <div className="min-w-0 flex-1">
                        <p className="text-sm font-medium text-stone-900 truncate">
                          {user.full_name}
                        </p>
                        <p className="text-xs text-stone-500 truncate">
                          {user.email}
                        </p>
                      </div>
                    </div>
                  </div>
                )}

                <div className="space-y-2 py-6">
                  {navigation.map((item) => {
                    const Icon = item.icon;

                    // Hide admin panel for non-admin users
                    if (item.href === "/admin" && !user?.is_admin) {
                      return null;
                    }

                    return (
                      <Link
                        key={item.name}
                        to={item.href}
                        className={cn(
                          "flex items-center space-x-3 rounded-lg px-3 py-2 text-base font-semibold leading-7",
                          location.pathname === item.href
                            ? "text-teal-600 bg-teal-50"
                            : "text-stone-900 hover:bg-stone-50",
                        )}
                        onClick={() => setMobileMenuOpen(false)}
                      >
                        <Icon className="h-5 w-5" />
                        <span>{item.name}</span>
                      </Link>
                    );
                  })}
                </div>

                <div className="py-6 space-y-2">
                  <Link
                    to="/profile-setup"
                    className="flex items-center space-x-3 rounded-lg px-3 py-2 text-base font-semibold leading-7 text-stone-900 hover:bg-stone-50"
                    onClick={() => setMobileMenuOpen(false)}
                  >
                    <Settings className="h-5 w-5" />
                    <span>Profile Settings</span>
                  </Link>
                  <button
                    onClick={handleLogout}
                    className="flex items-center space-x-3 rounded-lg px-3 py-2 text-base font-semibold leading-7 text-red-600 hover:bg-red-50 w-full text-left"
                  >
                    <LogOut className="h-5 w-5" />
                    <span>Sign Out</span>
                  </button>
                </div>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Click outside to close user menu */}
      {userMenuOpen && (
        <div
          className="fixed inset-0 z-40"
          onClick={() => setUserMenuOpen(false)}
        />
      )}
    </header>
  );
}
