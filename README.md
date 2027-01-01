<div align="center">

# CredWise

**AI-Powered Credit Health, Loan Eligibility & Financial Guidance Platform**

Explainable CIBIL (300–900) credit analysis, reducing-balance EMI tools, credit impact simulation, and a RAG-enabled financial assistant — built with React 19, FastAPI, scikit-learn, and LangGraph.

[![React](https://img.shields.io/badge/React-19-61DAFB?logo=react&logoColor=white)](https://react.dev/)
[![Vite](https://img.shields.io/badge/Vite-7-646CFF?logo=vite&logoColor=white)](https://vite.dev/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.115-009688?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![scikit-learn](https://img.shields.io/badge/scikit--learn-1.6.1-F7931E?logo=scikitlearn&logoColor=white)](https://scikit-learn.org/)
[![MongoDB](https://img.shields.io/badge/MongoDB-Atlas-47A248?logo=mongodb&logoColor=white)](https://www.mongodb.com/)
[![PRs Welcome](https://img.shields.io/badge/PRs-welcome-brightgreen.svg)](https://github.com/pratikbh0sa1e/HM075_LoremIpsum/pulls)

[Live Demo](https://credwise-hm075.vercel.app) · [API Docs](https://hm075-loremipsum.onrender.com/docs) · [Demo Video](#demo) · [Documentation](docs/)

</div>

---

## Table of Contents

- [Overview](#overview)
- [Demo](#demo)
- [Key Features](#key-features)
- [Architecture](#architecture)
- [Tech Stack](#tech-stack)
- [ML Models & Performance](#ml-models--performance)
- [Project Structure](#project-structure)
- [Getting Started](#getting-started)
- [Environment Variables](#environment-variables)
- [Demo Credentials](#demo-credentials)
- [Documentation](#documentation)
- [Security](#security)
- [Changelog](#changelog)
- [Contributing](#contributing)
- [Disclaimer](#disclaimer)

---

## Overview

CredWise helps individuals understand, simulate, and improve their credit health using transparent financial math and machine learning. Instead of black-box scores, every tool explains the underlying factors aligned to **Indian CIBIL (300–900)** norms and **RBI FOIR** industry benchmarks.

Built to support financial literacy and inclusion (**UN SDG 8 & SDG 10**), the platform runs cleanly on a self-contained JWT + `bcrypt` authentication stack with optional MongoDB Atlas persistence, Upstash Redis caching, and automatic in-memory fallback for local development.

---

## Demo

<div align="center">

![CredWise Walkthrough Preview](assets/credwise-preview.gif)

<br />

<sub>Auto-playing preview (~58s) — Full GSAP & 3D landing page scroll, login, Dashboard, EMI Calculator, Credit Impact Simulator, and AI Assistant.</sub>

**[Watch Full 1080p Video (`assets/credwise.mp4`)](assets/credwise.mp4)**

</div>

---

## Key Features

- **Credit Health Dashboard** — Tracks CIBIL score trends (300–900), utilization, FOIR/DTI ratios, and personalized action items.
- **Credit Impact Simulator** — Simulates how financial actions (repaying debt, reducing utilization, closing accounts, new inquiries) affect credit scores with recovery timelines and AI narrative advice.
- **Smart Eligibility Forecasting** — Predicts loan eligibility probability, max eligible amount, and estimated interest rate across 5 loan types and multiple time horizons.
- **EMI Calculator & Amortization** — True month-by-month reducing-balance amortization breakdown and exact 1-year tenure-reduction interest savings.
- **Eligibility Checker & What-If Simulator** — Real-time multi-factor affordability checks using reducing-balance EMI math.
- **AI Financial Assistant (F015)** — LangGraph agent powered by Gemini Flash (with automatic Groq fallback) supporting PDF upload and RAG-grounded Q&A, secured with per-user JWT isolation.
- **AI Loan Recommendations (F014) & Card Browser** — Matches users with loan and credit card products using scraped Indian banking data.
- **Loan Comparison & Credit Tracker** — Side-by-side lender comparison and historical score tracking.
- **Community Support** — Peer-to-peer discussion channels with real-time SSE updates (no email PII exposed publicly).
- **Interactive Landing Page** — Smooth GSAP ScrollTrigger storytelling with Three.js 3D credit card journey visuals and route-level code splitting.

---

## Architecture

```text
┌────────────────────────────────────────────────────────────────┐
│                  React 19 + Vite Frontend                      │
│  Lazy-loaded routes · Tailwind CSS · Recharts · Zustand        │
│  GSAP + Three.js landing page · JWT refresh interceptor        │
└─────────────────────────────┬──────────────────────────────────┘
                              │ HTTPS + Bearer JWT
                              ▼
┌────────────────────────────────────────────────────────────────┐
│                     FastAPI Backend                            │
│  Direct bcrypt + PyJWT (rotating refresh tokens)               │
│  AI/ML Services (credit scoring, forecasting, fraud, advisor)  │
│  LangGraph Agent → Gemini Flash (Groq fallback) + PDF RAG      │
│  Rate limiting · Pydantic v2 validation · Non-root Docker      │
└─────────────────────────────┬──────────────────────────────────┘
                              │
             ┌────────────────┴────────────────┐
             ▼                                 ▼
   ┌──────────────────┐              ┌──────────────────┐
   │  MongoDB Atlas   │              │  Upstash Redis   │
   │  (users, chats,  │              │  (optional cache │
   │   community,     │              │   & search;      │
   │   vector RAG)    │              │   fallback safe) │
   └──────────────────┘              └──────────────────┘
```

---

## Tech Stack

| Layer | Technologies |
| :--- | :--- |
| **Frontend** | React 19, Vite 7, Tailwind CSS, React Router v7, Zustand, Axios, Recharts, Framer Motion, GSAP, Three.js, Lucide React |
| **Backend** | FastAPI, Uvicorn, Pydantic v2, PyJWT, bcrypt, Motor (async MongoDB), Redis / Upstash |
| **AI & ML** | scikit-learn (`1.6.1`), NumPy, pandas, joblib, LangGraph, LangChain, Gemini (`GEMINI_MODEL`), Groq (fallback), `sentence-transformers` |
| **Security & Infra** | Rotating JWT refresh tokens, direct `bcrypt`, per-user RAG tenant isolation, reCAPTCHA v3 (client hook + server helper), Docker, Vercel, Render |

---

## ML Models & Performance

| Component | Details | Notes |
| :--- | :--- | :--- |
| **Credit Scoring** | Weighted CIBIL model + stratified `train_test_split` ensemble (`credit_scoring_model.py`) | Deterministic **300–900** CIBIL range |
| **Eligibility Forecasting** | Random Forest + Gradient Boosting + Linear Regression (`eligibility_forecasting.py`) | **73.5 MB** (down from 1.26 GB), 80/20 held-out test split, raw-feature explanations |
| **Held-Out Test Metrics** | Eligibility RF `R² = 0.981` (`MAE = 0.008`) · Amount GB `R² = 0.975` · Rate RF `R² = 0.993` (`MAE = 0.13%`) | Target saturation reduced from **57.1% → 8.9%** |
| **Fraud Detection** | Heuristic checks (`fraud_detection.py`) | Division-by-zero safe, SHA-256 hashing, local IPs excluded |
| **Frontend Bundle** | Route-level `React.lazy()` + Vite `manualChunks` | Split from a single ~2 MB bundle into per-route & vendor chunks |
| **Dependency Audit** | `npm audit`: **0 vulnerabilities** · `pip check`: **no broken requirements** | Security-critical packages upgraded |

> Note: Training data is synthetic for demonstration purposes and is not validated against proprietary bureau default datasets.

---

## Project Structure

```text
CredWise/
├── assets/
│   ├── credwise-preview.gif    # Auto-playing README preview GIF
│   └── credwise.mp4            # Full 1080p product walkthrough video
├── backend/
│   ├── ai_models/              # Credit scoring, forecasting, fraud, market intel, recommendations
│   ├── api/                    # v2 routers (loan recommendations, credit advisor)
│   ├── config/                 # Feature flags
│   ├── models/                 # Pydantic schemas
│   ├── modules/
│   │   └── llm_financial_agent/# F015 LangGraph agent, RAG pipeline, tools, JWT-secured routes
│   ├── services/               # LLM factory (Gemini/Groq), advisor clients, reCAPTCHA helper
│   ├── server.py               # FastAPI app, auth, core endpoints, lifespan startup
│   ├── cache_service.py        # Upstash / local Redis cache with graceful fallback
│   ├── community_service.py    # Channels, posts, votes, SSE broadcast
│   ├── Dockerfile              # Single-worker non-root production image
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── components/         # UI primitives, auth forms, credit advisor, 3D scene
│   │   ├── contexts/           # AuthContext with rotating JWT refresh
│   │   ├── features/           # F014 Loan Recommendations & F015 AI Assistant
│   │   ├── hooks/              # Onboarding, reCAPTCHA, reduced motion
│   │   ├── lib/                # Axios API client, validation parity, math utils
│   │   ├── pages/              # Lazy-loaded route pages
│   │   └── store/              # Zustand store
│   ├── vite.config.js          # Alias + vendor chunk splitting
│   └── package.json
├── docs/                       # Architecture, ML, security, simulator & audit docs
└── README.md
```

---

## Getting Started

### Prerequisites

- **Node.js** 18+ and npm
- **Python** 3.10+
- **Optional:** MongoDB Atlas & Upstash Redis (the backend runs with in-memory fallback if unavailable)
- **Optional:** Google AI Studio API key (`GEMINI_API_KEY`) and/or Groq API key (`GROQ_API_KEY`) for live LLM responses

### 1. Clone the repository

```bash
git clone https://github.com/pratikbh0sa1e/HM075_LoremIpsum.git
cd HM075_LoremIpsum
```

### 2. Run the backend

```bash
cd backend
python -m venv venv

# Windows (PowerShell)
.\venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .env.example .env
.\venv\Scripts\python.exe -m uvicorn server:app --host 127.0.0.1 --port 8000 --reload

# macOS / Linux
source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
uvicorn server:app --host 127.0.0.1 --port 8000 --reload
```

- Health check: `http://127.0.0.1:8000/api/health`
- Interactive API docs: `http://127.0.0.1:8000/docs`

### 3. Run the frontend

```bash
cd frontend
npm install
cp .env.example .env   # PowerShell: Copy-Item .env.example .env
npm run dev
```

- App URL: `http://localhost:3000`

### 4. Run backend with Docker (optional)

```bash
cd backend
docker build -t credwise-backend .
docker run -p 8080:8080 --env-file .env credwise-backend
```

---

## Environment Variables

### `backend/.env`

```env
MONGODB_URL=your_mongodb_atlas_url
DB_NAME=credwise
CORS_ORIGINS=http://localhost:3000,http://localhost:3001
JWT_SECRET_KEY=replace-with-a-strong-random-secret
ACCESS_TOKEN_EXPIRE_MINUTES=30
REFRESH_TOKEN_EXPIRE_DAYS=7
LLM_PROVIDER=gemini                          # "gemini" or "groq"
GEMINI_API_KEY=your_gemini_api_key
GEMINI_MODEL=gemini-3.1-flash-lite-preview
GROQ_API_KEY=your_groq_api_key
GROQ_MODEL=llama-3.3-70b-versatile
RECAPTCHA_SECRET_KEY=your_recaptcha_secret   # optional
UPSTASH_REDIS_REST_URL=your_upstash_url      # optional
UPSTASH_REDIS_REST_TOKEN=your_upstash_token  # optional
SEED_DEMO_USERS=false                        # set true only in dev/demo environments
```

### `frontend/.env`

```env
VITE_API_URL=http://127.0.0.1:8000/api
VITE_USE_MOCK_DATA=false
VITE_DEBUG_MODE=false
VITE_RECAPTCHA_SITE_KEY=your_recaptcha_site_key  # optional
```

---

## Demo Credentials

When demo user seeding is enabled in non-production environments:

| Role | Email | Password |
| :--- | :--- | :--- |
| **User** | `demo@credwise.com` | `demo123` |
| **Admin** | `admin@credwise.com` | `admin123` |

---

## Documentation

All detailed project documentation lives in [`docs/`](docs/):

| Document | Description |
| :--- | :--- |
| [Audit & Corrections](docs/AUDIT_AND_CORRECTIONS.md) | Full-stack audit findings, security/ML fixes, and verification results |
| [System Documentation](docs/CREDWISE_SYSTEM_DOCUMENTATION.md) | System architecture and user workflows |
| [Technical Documentation](docs/CREDWISE_TECHNICAL_DOCUMENTATION.md) | Backend, frontend, and API design details |
| [AI/ML Models](docs/CREDWISE_AI_ML_MODELS_DOCUMENTATION.md) | Credit scoring, forecasting, fraud, and recommendation models |
| [Security Documentation](docs/CREDWISE_SECURITY_DOCUMENTATION.md) | Authentication, JWT, validation, and hardening |
| [Credit Score Simulation](docs/CREDIT_SCORE_SIMULATION_DOCUMENTATION.md) | Score simulation engine specification |
| [Credit Impact Simulator](docs/CREDIT_IMPACT_SIMULATOR_DOCUMENTATION.md) | Action-based credit impact simulator documentation |
| [Pitch Deck](docs/PITCH.md) | Project overview and presentation summary |

---

## Security

- **Authentication**: Direct `bcrypt` hashing + HS256 JWT access tokens + rotating refresh tokens (revoked on password change).
- **Production fail-fast**: Backend refuses to start when `IS_PRODUCTION=true` without `JWT_SECRET_KEY`.
- **Tenant isolation**: All `/api/v2/ai-assistant/*` routes require JWT auth, enforce session ownership, cap PDF uploads at 10 MB, and overwrite tool `user_id` arguments to prevent prompt-injection IDOR.
- **XSS prevention**: Streamed AI advisor markdown renders via safe React elements (no `dangerouslySetInnerHTML`).
- **Reporting vulnerabilities**: Please open a private security report or contact the maintainer before publicly disclosing sensitive issues.

---

## Changelog

### v3.2.0 — Dependency Upgrades & Config Cleanup (December 2026)
- Removed all deprecated `gemini-1.5-flash` references (now driven by `GEMINI_MODEL`)
- Upgraded vulnerable frontend (`npm audit` → **0 vulnerabilities**) and backend security packages (`PyJWT`, `cryptography`, `python-multipart`, `requests`, `urllib3`, `certifi`, `python-dotenv`)
- Fixed Vite `process.env` leak in `mockData.js`; added `.playwright-cli/`, `.playwright/`, and `credwise.mp4` to `.gitignore`

### v3.1.0 — Security, ML & Performance Overhaul (December 2026)
- Removed Firebase Authentication, Firebase Performance Monitoring, and Google Analytics 4; standardized on direct `bcrypt` + rotating JWT auth
- Secured all AI Assistant (F015) routes and fixed prompt-injection IDOR, XSS, Rules of Hooks violations, duplicate router mounts, and token-refresh interceptor conflict
- Retrained `eligibility_forecasting_models.pkl` (**1.26 GB → 73.5 MB**), added 80/20 test split, fixed raw-feature explanations, and aligned credit scores to **CIBIL (300–900)**
- Fixed reducing-balance EMI amortization and simulator math; removed dead files; added `React.lazy()` code splitting and Vite vendor chunking
- Consolidated all documentation into `docs/`

### v2.x — Feature Releases (January 2026)
- Added Credit Impact Simulator (9 financial action types), Smart Forecasting, Community Support, and v2 AI features

---

## Contributing

Contributions are welcome!

1. Fork the repository
2. Create a feature branch (`git checkout -b feat/your-feature`)
3. Commit your changes with clear messages (`git commit -m "Add your feature"`)
4. Push to your branch (`git push origin feat/your-feature`)
5. Open a Pull Request describing your changes and how you tested them

Please keep PRs focused, follow existing code conventions, and never commit `.env` files, credentials, or large binary artifacts.

---

## Disclaimer

CredWise is built for **educational and financial literacy purposes**. Credit score projections, loan eligibility estimates, and AI-generated guidance are approximations — always verify terms and official credit reports directly with licensed financial institutions and credit bureaus (e.g., TransUnion CIBIL).

---

<div align="center">

If you found this project helpful, consider giving it a ⭐ on GitHub.

</div>
