# CredWise — Audit & Corrections Summary

**Date:** 2026-12-27

This document records the full-stack audit and all fixes applied after removing Firebase and Google Analytics 4 (`8c533d5`).

---

## 1. Security & Authentication Fixes

- **AI Assistant (F015) routes secured** (`backend/modules/llm_financial_agent/router.py`):
  - Every endpoint (`/chat`, `/chat/stream`, `/session/{id}`, `/sessions`, `DELETE /session/{id}`, `PATCH /session/{id}/title`, `/upload`, `/documents`) now requires a valid JWT (`Depends(_require_current_user)`).
  - `user_id` is derived strictly from `current_user["id"]` (caller-supplied `user_id` query parameters removed).
  - Added session ownership checks, a 10 MB PDF upload limit, `finally:` cleanup for temp files, and generic error messages (no raw `str(e)` leaks).
- **Prompt-injection IDOR fixed** (`backend/modules/llm_financial_agent/nodes.py`): `tool_args["user_id"]` is now always overwritten with the authenticated user ID for `financial_rag_tool` and `list_docs`.
- **JWT & password hashing hardened** (`backend/server.py`, `backend/api/credit_advisor_router.py`, `backend/requirements.txt`):
  - Removed hardcoded and empty-string JWT secret fallbacks (fails fast when `IS_PRODUCTION=True`).
  - Migrated password hashing directly to `bcrypt` (removed unmaintained `passlib` and unused `python-jose`).
  - Added refresh token rotation on `/auth/refresh`, included `is_admin` consistently, revoked refresh tokens on `/auth/change-password`, and replaced deprecated `datetime.utcnow()` with `datetime.now(timezone.utc)`.
  - Guarded demo/admin user seeding behind non-production or `SEED_DEMO_USERS=true`.
- **Rate limiting, SSE, and PII hygiene**:
  - Fixed `credit_advisor_router.py` rate-limiter key to read `current_user["id"]`.
  - Removed global `socket.setdefaulttimeout(3)` leak in `backend/cache_service.py`.
  - Fixed `datetime` JSON serialization in `backend/community_service.py` SSE broadcast (`model_dump()` + `default=str`).
  - Removed user `email` PII exposure from public community responses and mention cache.
- **Frontend XSS & auth fixes**:
  - Replaced unsanitized `dangerouslySetInnerHTML` in `CreditAdvisorPanel.jsx` with safe React rendering.
  - Removed conflicting 401 redirect in `frontend/src/lib/api.js` so `AuthContext`'s refresh interceptor runs properly and persists rotated refresh tokens.
  - Called `fullResetStore()` on logout; fixed `AuthPage.jsx` redirect for already-authenticated users; fixed `LoginForm.jsx` timer leak and removed `action="javascript:void(0);"`.

---

## 2. Backend Routing & Startup Fixes

- Removed triple-mounted AI Assistant router (`/api/api/v2/ai-assistant/*`) and duplicate `app.include_router` / `integrate_v2_routers` registration in `backend/server.py`.
- Moved `logger = logging.getLogger(__name__)` above first usage and removed duplicate imports.
- Fixed `UnboundLocalError` for `loan_purpose` in `POST /api/ai/loan-product-recommendations`.
- Added non-root `appuser` to `backend/Dockerfile`.
- **Result**: Startup time dropped from **~70s** to **~18s** with all v2 routers mounted once.

---

## 3. ML Models & Financial Math Fixes

- **Smart Eligibility Forecasting** (`backend/ai_models/eligibility_forecasting.py`):
  - Removed import-time auto-loading (now loaded once by `server.py`).
  - Passed raw unscaled features (instead of z-scores) into `_calculate_confidence_score()` and `_identify_key_factors()`.
  - Fixed `ImprovementPath.current_value` lookup.
  - Rebalanced `income_score` cap (`2.0 → 1.0`), reducing target saturation at `1.0` from **57.14% → 8.89%**.
  - Added 80/20 `train_test_split` for honest held-out test metrics and constrained Random Forest depth (`n_estimators=50, max_depth=14, min_samples_leaf=5`).
  - **Retrained artifact**: `backend/eligibility_forecasting_models.pkl` shrunk from **1,264.96 MB → 73.53 MB** (−94.2%).
  - **Held-out test metrics**: Eligibility RF `R²=0.9811 (MAE=0.0078)`, Amount GB `R²=0.9749`, Rate RF `R²=0.9932 (MAE=0.1326%)`.
- **Credit Scoring** (`backend/ai_models/credit_scoring_model.py`): Standardized to Indian CIBIL (**300–900**), made `predict_credit_score()` deterministic (removed runtime random noise), and switched to an absolute model path.
- **Fraud Detection** (`backend/ai_models/fraud_detection.py`): Fixed `ZeroDivisionError` when `monthly_income <= 0`, replaced MD5 with SHA-256, and stopped flagging local/private IPs as suspicious.
- **Recommendation Engine & Market Intelligence**: Fixed 20-year SIP compound interest formula in `recommendation_engine.py`, normalized default `loan_type` to `'personal_loan'` in `market_intelligence.py`, and fixed `create_mock_models.py` feature count (`21 → 22`).
- **Frontend Financial Math**:
  - `EMICalculator.jsx`: Replaced flat linear interest approximation with month-by-month reducing-balance amortization and exact 1-year tenure savings.
  - `EligibilityChecker.jsx`: Uses actual reducing-balance EMI and user profile `credit_score`.
  - `CreditImpactSimulator.jsx`: Resets parameters when switching actions and uses `??` so `0` values are preserved.
  - `WhatIfSimulator.jsx`: Syncs `credit_score` and state from profile; supports `higherIsBetter` diff coloring.
  - `AdminPanel.jsx`: Fixed Rules of Hooks violation, `parseInt(..., 10)` + `Number.isNaN`, and CIBIL 300–900 range.
  - `Dashboard.jsx`: Fixed Rules of Hooks violation.
  - `ProfileSetup.jsx`: Replaced invalid `toast.warning()` with `toast()` and removed hardcoded `ip_address`.

---

## 4. Cleanup & Performance

- Deleted dead/duplicate files: root `checkpointer.py`, root `thread_store.py`, `backend/train_100k_simple.py`, `backend/modules/llm_financial_agent/checkpointer.py` (and removed unused export), `frontend/src/pages/LandingPage_backup.jsx`, `frontend/src/components/ThreeScene.jsx`, and `frontend/public/index.html`.
- Added `React.lazy()` + `<Suspense>` in `frontend/src/App.jsx` (removed unused `RealLoanBrowser` import) and `manualChunks` in `frontend/vite.config.js` (removed redundant HTML env plugin).
- Aligned `frontend/src/features/ai-assistant/api.js` fallback base URL to `http://127.0.0.1:8000/api` and dropped client-supplied `user_id` query param.

---

## 5. Verification

- `python -m py_compile` passed on all 12 edited backend files.
- ML checks passed: deterministic CIBIL score (`736.5`), zero-income fraud check returns no crash.
- Backend smoke test: `GET /api/health` → `200 OK`; unauthenticated `GET /api/v2/ai-assistant/sessions` → `403 Forbidden`.
- `npm --prefix frontend run build` succeeded in **8.57s** with clean route & vendor chunks.
