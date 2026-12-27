# **[HM075]**

# **CREDWISE - AI-Powered Credit Health & Financial Guidance Platform**

## **📌 Purpose of the Platform**

CredWise is an innovative web-based platform designed to democratize financial literacy and credit health management by providing AI-powered insights, personalized recommendations, and comprehensive loan guidance to help users make informed financial decisions.

### **How It Works?**

- **Users register** via email/password or Google Sign-In and complete a comprehensive financial profile
- **AI algorithms analyze** user data to provide personalized credit health insights and improvement recommendations
- **Interactive tools** help users simulate financial scenarios, calculate EMIs, and compare loan products
- **Credit Impact Simulator** allows users to predict how financial actions will affect their credit scores
- **Real-time dashboards** track credit score trends and provide actionable financial guidance
- **AI Financial Assistant** powered by Gemini Flash answers financial questions with RAG document support

### **How It Helps Address SDG Goals?**

**🎯 SDG 8 - Decent Work and Economic Growth:**

- Empowers users with financial literacy tools to make better economic decisions
- Provides loan eligibility insights that help users access credit for business growth
- Supports financial inclusion by guiding underserved populations toward better credit health

**🎯 SDG 10 - Reduced Inequalities:**

- Democratizes access to financial guidance traditionally available only to wealthy clients
- Provides transparent, explainable AI recommendations that eliminate bias in financial advice
- Offers simplified interfaces for users with varying financial literacy levels

---

## **🌟 Key Features**

✔ **AI-Powered Credit Analysis** - Advanced ML models with explainable recommendations

✔ **Credit Impact Simulator** - Predict how financial actions affect credit scores with recovery timelines

✔ **Comprehensive Loan Eligibility Checker** - Multi-factor analysis across various loan types

✔ **Interactive EMI Calculator** - Detailed payment breakdowns and optimization suggestions

✔ **What-If Financial Simulator** - Simulate different financial scenarios

✔ **Loan Comparison Dashboard** - Compare loan products across multiple lenders

✔ **Credit Score Tracking** - Monthly monitoring with trend visualization

✔ **AI Loan Recommendations** - Intelligent loan matching with behavioral insights

✔ **AI Financial Assistant** - Gemini-powered chatbot with document RAG support

✔ **Community Support** - Peer-to-peer financial discussion platform

✔ **Real Loan & Credit Card Browser** - Live scraped financial products

✔ **Smart Forecasting** - Eligibility forecasting with what-if scenarios

✔ **Secure Data Management** - JWT + bcrypt + reCAPTCHA v3 protection

---

## **🌍 Live Deployment**

🔗 **[Access the Live Platform](https://credwise-hm075.vercel.app)**

🔗 **[API Documentation](https://hm075-loremipsum.onrender.com/docs)**

🔗 **[Backend API](https://hm075-loremipsum.onrender.com/api)**

### **🎯 Demo Credentials**

```
Primary Demo Account:
Email: demo@credwise.com
Password: demo123

Admin Account:
Email: admin@credwise.com
Password: admin123
```

> Use the demo credentials above or create a new account.

---

## **🎥 Demo Video**

📽️ **[Watch the Complete Demo](https://drive.google.com/file/d/1k4MT1a0mZ7u020FvPz6cWfM9Yed4e9eV/view?usp=sharing)**

> A local 1080p walkthrough video (`credwise.mp4`, ~48s) can be generated with Playwright CLI + FFmpeg (gitignored).

---

## **🛠️ Tech Stack & Architecture**

### **Frontend**

| Technology           | Purpose                                   |
| -------------------- | ----------------------------------------- |
| React 19             | Component-based UI framework              |
| Vite                 | Build tool with hot module replacement    |
| Tailwind CSS         | Utility-first responsive styling          |
| Recharts             | Credit score charts and analytics         |
| Zustand              | Lightweight state management              |
| React Router v7      | Client-side routing with protected routes |
| Framer Motion + GSAP | Animations and 3D landing page            |
| Three.js             | 3D credit card journey scene              |
| Lucide React         | Icon library                              |

### **Backend & AI**

| Technology            | Purpose                              |
| --------------------- | ------------------------------------ |
| FastAPI               | High-performance async Python API    |
| scikit-learn          | Credit scoring and prediction models |
| LangGraph             | AI agent graph with tool calling     |
| LangChain             | LLM orchestration and RAG pipeline   |
| sentence-transformers | Document embeddings for RAG          |
| Motor                 | Async MongoDB driver                 |
| Pydantic              | Data validation and API schemas      |
| Uvicorn               | ASGI production server               |

### **Database & Deployment**

| Service       | Purpose                                      |
| ------------- | -------------------------------------------- |
| MongoDB Atlas | Primary database (users, profiles, sessions) |
| Upstash Redis | Caching and rate limiting                    |
| Render        | Backend deployment                           |
| Vercel        | Frontend deployment                          |

---

## **☁️ Google Technologies Integrated**

CredWise uses a suite of free Google technologies for AI, analytics, and security.

### **🤖 Google Gemini Flash (AI Assistant)**

- **What it does**: Powers the CredWise AI Financial Assistant chatbot
- **Model**: Configurable via `GEMINI_MODEL` (default: `gemini-3.1-flash-lite-preview`)
- **Integration**: LangChain `ChatGoogleGenerativeAI` inside a LangGraph agent
- **Fallback**: Groq LLaMA is kept as automatic fallback if Gemini quota is hit
- **Switch**: Set `LLM_PROVIDER=groq` in `backend/.env` to use Groq instead
- **Free tier**: 15 RPM, 1M tokens/day via Google AI Studio

### **🛡️ Google reCAPTCHA v3**

- **What it does**: Invisible bot protection on login and signup forms
- **How**: Generates a risk score (0.0 = bot, 1.0 = human) without user interaction
- **Frontend**: `react-google-recaptcha-v3` wraps the app; `useRecaptcha` hook generates tokens
- **Backend**: `services/recaptcha.py` verifies tokens server-side before processing auth
- **Threshold**: Score ≥ 0.5 required (configurable via `RECAPTCHA_MIN_SCORE`)
- **Fail-safe**: Fails open on network errors so legitimate users are never blocked
- **Free tier**: Completely free

### **🎨 Google Fonts**

- **Fonts used**: Inter, Manrope, JetBrains Mono
- **Loaded via**: `<link>` in `index.html` with `preconnect` for performance
- **Free tier**: Completely free forever

### **Summary Table**

| Google Technology | Category | Free Tier              | Status        |
| ----------------- | -------- | ---------------------- | ------------- |
| Gemini Flash      | AI/LLM   | 15 RPM / 1M tokens/day | ✅ Integrated |
| reCAPTCHA v3      | Security | Free forever           | ✅ Integrated |
| Google Fonts      | UI       | Free forever           | ✅ Integrated |

---

## **🏗️ System Architecture**

```
┌──────────────────────────────────────────────────────────────┐
│                     React Frontend (Vercel)                   │
│  Email/Password Auth → JWT Access + Refresh Tokens           │
│  reCAPTCHA v3 → Bot Protection on Auth Forms                 │
└──────────────────────┬───────────────────────────────────────┘
                       │ Credentials + reCAPTCHA Token
                       ▼
┌──────────────────────────────────────────────────────────────┐
│                   FastAPI Backend (Render)                    │
│  bcrypt + JWT Auth → Verify & Issue Access/Refresh Tokens    │
│  reCAPTCHA Verify → Score Check                              │
│  JWT Issue → CredWise Access + Refresh Tokens                │
│  LangGraph Agent → Gemini Flash (Groq fallback)              │
│  scikit-learn → Credit Scoring & Forecasting Models          │
└──────────────────────┬───────────────────────────────────────┘
                       │
          ┌────────────┴────────────┐
          ▼                         ▼
┌─────────────────┐       ┌─────────────────┐
│  MongoDB Atlas  │       │  Upstash Redis  │
│  Users/Profiles │       │  Cache/Sessions │
│  Chat Sessions  │       └─────────────────┘
│  Community Data │
└─────────────────┘
```

---

## **🤖 AI/ML Models**

| Model                   | Purpose                                     | Technology                                              |
| ----------------------- | ------------------------------------------- | ------------------------------------------------------- |
| Credit Scoring          | Predict credit score from financial profile | Random Forest + Gradient Boosting + Logistic Regression |
| Eligibility Forecasting | Forecast loan eligibility over time         | scikit-learn ensemble                                   |
| Fraud Detection         | Detect suspicious activity patterns         | Isolation Forest                                        |
| Market Intelligence     | Competitive rate analysis                   | Rule-based + ML                                         |
| AI Financial Assistant  | Natural language financial Q&A              | Gemini Flash via LangGraph                              |
| RAG Pipeline            | Document-grounded answers                   | sentence-transformers + MongoDB vector search           |

---

## **📖 Installation & Setup**

### **Prerequisites**

- Node.js 18+ and npm
- Python 3.10+ with pip
- MongoDB Atlas account
- Google AI Studio API key (for Gemini)

### **Quick Start**

**1. Clone the Repository**

```bash
git clone https://github.com/pratikbh0sa1e/HM075_LoremIpsum.git
cd HM075_LoremIpsum
```

**2. Backend Setup**

```bash
cd backend
pip install -r requirements.txt
cp .env.example .env
# Fill in: MONGODB_URL, JWT_SECRET_KEY, GEMINI_API_KEY, GROQ_API_KEY
python regenerate_models.py
uvicorn server:app --host 127.0.0.1 --port 8000 --reload
```

**3. Frontend Setup**

```bash
cd frontend
npm install
cp .env.example .env
# Fill in: VITE_RECAPTCHA_SITE_KEY
npm run dev
```

**4. Access Application**

- Frontend: http://localhost:3000
- Backend API: http://127.0.0.1:8000/api
- API Docs: http://127.0.0.1:8000/docs

### **Environment Variables**

**`backend/.env`**

```env
MONGODB_URL=your_mongodb_atlas_url
JWT_SECRET_KEY=your_jwt_secret
GROQ_API_KEY=your_groq_key
LLM_PROVIDER=gemini          # or "groq"
GEMINI_API_KEY=your_gemini_key
GEMINI_MODEL=gemini-3.1-flash-lite-preview
RECAPTCHA_SECRET_KEY=your_recaptcha_secret
UPSTASH_REDIS_REST_URL=your_upstash_url
UPSTASH_REDIS_REST_TOKEN=your_upstash_token
```

**`frontend/.env`**

```env
VITE_API_URL=http://127.0.0.1:8000/api
VITE_RECAPTCHA_SITE_KEY=your_recaptcha_site_key
```

---

## **📊 Performance Metrics**

- **API Success Rate**: 100% (all endpoints operational)
- **ML Model Accuracy**: 87%+ AUC for credit scoring
- **AI Response Time**: <2s average (Gemini Flash)
- **Auth**: JWT-based email/password authentication with bcrypt hashing
- **Security**: reCAPTCHA v3 + bcrypt + JWT

---

## **🚀 Future Enhancements**

🔹 **Gemini Embeddings** — Replace sentence-transformers with Gemini embeddings for RAG

🔹 **Deep Learning Models** — Neural networks for complex credit pattern recognition

🔹 **Mobile App** — React Native with offline support

🔹 **Blockchain** — Immutable credit history with smart contract lending

---

## **📚 Documentation**

All detailed documentation lives in [`docs/`](docs/):

| Document | Description |
| --- | --- |
| [Audit & Corrections](docs/AUDIT_AND_CORRECTIONS.md) | Full-stack audit findings, security/ML fixes, and verification results |
| [System Documentation](docs/CREDWISE_SYSTEM_DOCUMENTATION.md) | High-level system architecture and workflows |
| [Technical Documentation](docs/CREDWISE_TECHNICAL_DOCUMENTATION.md) | Detailed backend, frontend, and API design |
| [AI/ML Models](docs/CREDWISE_AI_ML_MODELS_DOCUMENTATION.md) | Credit scoring, forecasting, fraud, and recommendation models |
| [Security Documentation](docs/CREDWISE_SECURITY_DOCUMENTATION.md) | Auth, JWT, validation, and hardening details |
| [Credit Score Simulation](docs/CREDIT_SCORE_SIMULATION_DOCUMENTATION.md) | Score simulation engine specification |
| [Credit Impact Simulator](docs/CREDIT_IMPACT_SIMULATOR_DOCUMENTATION.md) | Action-based credit impact simulator docs |
| [Pitch Deck](docs/PITCH.md) | Project overview and presentation summary |

---

## **📝 Changelog**

### Version 3.1.0 — Security, ML & Cleanup Overhaul (December 2026)

- Removed Firebase Authentication, Firebase Performance Monitoring, and Google Analytics 4; restored clean JWT + direct `bcrypt` authentication with refresh token rotation
- Secured all AI Assistant (F015) routes with JWT auth, session ownership checks, 10 MB upload limit, and prompt-injection IDOR protection
- Fixed duplicate/triple router mounting, Rules of Hooks violations, XSS in `CreditAdvisorPanel.jsx`, and token refresh interceptor conflict
- Fixed & retrained `eligibility_forecasting_models.pkl` (**1.26 GB → 73.5 MB**, held-out 80/20 test metrics, target saturation **57.1% → 8.9%**, raw-feature explanations)
- Standardized credit scoring to Indian **CIBIL (300–900)** and fixed reducing-balance EMI / amortization calculations
- Added route-level `React.lazy()` code splitting and vendor chunking in Vite; consolidated all docs into `docs/`

### Version 3.0.0 — Google Technologies Integration (April 2026)

#### 🔐 Firebase Authentication

- Replaced custom bcrypt auth with Firebase Auth (email/password + Google Sign-In)
- Backend now verifies Firebase ID tokens via Firebase Admin SDK and issues CredWise JWTs
- `AuthContext.jsx` updated to use Firebase SDK for all auth operations
- Google Sign-In button added to `LoginForm.jsx`

#### 🤖 Gemini AI Integration

- Added `services/llm_factory.py` — LLM provider factory with Gemini primary, Groq fallback
- `LLM_PROVIDER` env var switches between providers (`gemini` / `groq`)
- Auto-fallback to Groq on Gemini quota/rate limit errors
- `nodes.py` updated to use factory instead of hardcoded Groq

#### 📊 Google Analytics 4

- GA4 script added to `index.html` via Vite HTML env replacement plugin
- `analytics.js` utility with typed events for all key user actions
- `RouteTracker` component auto-tracks page views on every route change
- Auth events (login method, signup, logout) tracked automatically

#### ⚡ Firebase Performance Monitoring

- Firebase Performance SDK initialized in production builds
- Custom traces: `ai_chat_response`, `ai_document_upload`
- Auto-instruments FCP, FID, page load, and network requests
- `usePerformanceTrace` hook for measuring any operation

#### 🛡️ reCAPTCHA v3

- `react-google-recaptcha-v3` integrated in `main.jsx`
- `useRecaptcha` hook generates tokens for login and signup actions
- `services/recaptcha.py` verifies tokens server-side with configurable score threshold
- Fails open on network errors to avoid blocking legitimate users

### Version 2.2.0 — Credit Impact Simulator (January 2026)

- Credit Impact Simulator with 9 financial action types
- Professional teal design system across all components
- Enhanced credit scoring algorithm (minimum 500 baseline)
- Fixed month formatting in credit score graph
- Fixed MongoDB ObjectId serialization

### Version 2.1.0 — Credit Score Simulation Fix (January 2026)

- Fixed month formatting consistency
- Resolved ObjectId serialization issues
- Enhanced data consistency for credit score tracking

---

🚀 **Thank You for Exploring CredWise!**

_Empowering financial inclusion through AI-driven transparency and personalized guidance._

**#FinTech #AI #Gemini #GoogleCloud #MachineLearning #FinancialInclusion #SDG**
