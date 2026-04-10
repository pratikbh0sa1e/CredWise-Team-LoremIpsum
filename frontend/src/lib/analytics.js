/**
 * CredWise Analytics — Google Analytics 4
 * Wraps gtag() with typed events for all key user actions.
 * Safe to call even if GA4 is not loaded (no-ops gracefully).
 */

const isEnabled = () =>
  typeof window !== "undefined" &&
  typeof window.gtag === "function" &&
  import.meta.env.VITE_GA_MEASUREMENT_ID;

// ─── Core ────────────────────────────────────────────────────────────────────

/** Track a page view — call on every route change */
export function trackPageView(path, title) {
  if (!isEnabled()) return;
  window.gtag("event", "page_view", {
    page_path: path,
    page_title: title || document.title,
  });
}

/** Generic event tracker */
export function trackEvent(eventName, params = {}) {
  if (!isEnabled()) return;
  window.gtag("event", eventName, params);
}

// ─── Auth Events ─────────────────────────────────────────────────────────────

export function trackLogin(method = "email") {
  trackEvent("login", { method });
}

export function trackSignup(method = "email") {
  trackEvent("sign_up", { method });
}

export function trackLogout() {
  trackEvent("logout");
}

// ─── AI Assistant ─────────────────────────────────────────────────────────────

export function trackAIMessage(sessionId) {
  trackEvent("ai_message_sent", { session_id: sessionId });
}

export function trackAIDocumentUpload(filename) {
  trackEvent("ai_document_uploaded", { filename });
}

// ─── Financial Tools ──────────────────────────────────────────────────────────

export function trackEMICalculation(loanAmount, tenure) {
  trackEvent("emi_calculated", {
    loan_amount_range: getLoanRange(loanAmount),
    tenure_months: tenure,
  });
}

export function trackEligibilityCheck(loanType) {
  trackEvent("eligibility_checked", { loan_type: loanType });
}

export function trackLoanComparison(loanCount) {
  trackEvent("loans_compared", { loan_count: loanCount });
}

export function trackCreditScoreView(score) {
  trackEvent("credit_score_viewed", {
    score_range: getScoreRange(score),
  });
}

export function trackSmartForecast(loanType) {
  trackEvent("smart_forecast_run", { loan_type: loanType });
}

export function trackCreditImpactSimulation() {
  trackEvent("credit_impact_simulated");
}

export function trackLoanRecommendation() {
  trackEvent("loan_recommendation_viewed");
}

// ─── Community ────────────────────────────────────────────────────────────────

export function trackCommunityPost() {
  trackEvent("community_post_created");
}

export function trackCommunityVote(voteType) {
  trackEvent("community_vote", { vote_type: voteType });
}

// ─── Helpers ──────────────────────────────────────────────────────────────────

function getLoanRange(amount) {
  if (amount < 100000) return "under_1L";
  if (amount < 500000) return "1L_5L";
  if (amount < 2000000) return "5L_20L";
  if (amount < 10000000) return "20L_1Cr";
  return "above_1Cr";
}

function getScoreRange(score) {
  if (score >= 750) return "excellent";
  if (score >= 700) return "good";
  if (score >= 650) return "fair";
  return "poor";
}
