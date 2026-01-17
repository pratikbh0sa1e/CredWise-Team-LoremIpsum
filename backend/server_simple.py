from fastapi import FastAPI, APIRouter, HTTPException, Depends, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel, Field, EmailStr
from typing import List, Optional, Dict
import uuid
from datetime import datetime, timezone, timedelta
import math
import hashlib
import jwt
from passlib.context import CryptContext

# Import AI models
from ai_models.credit_scoring_model import credit_model, initialize_credit_model
from ai_models.recommendation_engine import recommendation_engine
from ai_models.fraud_detection import fraud_detector
from ai_models.market_intelligence import market_intelligence

app = FastAPI(title="CredWise AI API", version="2.0.0", description="AI-Powered Credit Health & Loan Guidance Platform")
api_router = APIRouter(prefix="/api")

# Authentication configuration
SECRET_KEY = "credwise_secret_key_2024_secure_token"  # In production, use environment variable
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 30

# Password hashing
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
security = HTTPBearer()

# Initialize AI models
try:
    initialize_credit_model()
    print("✅ AI models initialized successfully")
except Exception as e:
    print(f"⚠️ Warning: Could not initialize AI models: {e}")

# In-memory storage for demo (in production, use proper database)
users_db = {}
user_profiles = {}
credit_scores = {}

# Demo users for testing
demo_users = {
    "demo@credwise.com": {
        "id": "demo-user-1",
        "email": "demo@credwise.com",
        "hashed_password": pwd_context.hash("demo123"),
        "full_name": "Demo User",
        "is_active": True,
        "created_at": datetime.now(timezone.utc)
    },
    "admin@credwise.com": {
        "id": "admin-user-1", 
        "email": "admin@credwise.com",
        "hashed_password": pwd_context.hash("admin123"),
        "full_name": "Admin User",
        "is_active": True,
        "created_at": datetime.now(timezone.utc)
    }
}

# Initialize demo users
users_db.update(demo_users)

# ==================== AUTHENTICATION MODELS ====================

class UserSignup(BaseModel):
    email: EmailStr
    password: str = Field(..., min_length=6)
    full_name: str = Field(..., min_length=2)

class UserLogin(BaseModel):
    email: EmailStr
    password: str

class Token(BaseModel):
    access_token: str
    token_type: str
    user: Dict

class User(BaseModel):
    id: str
    email: str
    full_name: str
    is_active: bool
    created_at: datetime

# ==================== MODELS ====================

class UserProfile(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    name: str
    email: str
    age: int
    monthly_income: float
    monthly_expenses: float
    existing_emis: float = 0
    employment_type: str
    credit_score: int = 650
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class UserProfileCreate(BaseModel):
    name: str
    email: str
    age: int
    monthly_income: float
    monthly_expenses: float
    existing_emis: float = 0
    employment_type: str

class UserProfileUpdate(BaseModel):
    name: Optional[str] = None
    monthly_income: Optional[float] = None
    monthly_expenses: Optional[float] = None
    existing_emis: Optional[float] = None
    employment_type: Optional[str] = None

class EMICalculation(BaseModel):
    loan_type: str
    principal: float
    interest_rate: float
    tenure_months: int
    monthly_emi: float
    total_interest: float
    total_payment: float

class EMIRequest(BaseModel):
    loan_type: str
    principal: float
    interest_rate: float
    tenure_months: int

class EligibilityResponse(BaseModel):
    status: str
    eligible: bool
    reasons: List[str]
    risk_factors: List[str]
    suggestions: List[str]
    max_eligible_amount: float
    recommended_tenure: int

class EligibilityRequest(BaseModel):
    monthly_income: float
    monthly_expenses: float
    existing_emis: float
    loan_amount: float
    tenure_months: int
    loan_type: str
    credit_score: int = 650
    age: int = 30
    employment_type: str = "salaried"
    name: str = "User"
    email: str = "user@example.com"

class AIAnalysisRequest(BaseModel):
    monthly_income: float
    monthly_expenses: float
    existing_emis: float = 0
    age: int = 30
    employment_type: str = "salaried"
    credit_score: int = 650
    loan_amount: Optional[float] = None
    loan_type: Optional[str] = "personal"
    name: str = "User"
    email: str = "user@example.com"

class FraudCheckRequest(BaseModel):
    monthly_income: float
    monthly_expenses: float
    existing_emis: float = 0
    age: int = 30
    employment_type: str = "salaried"
    name: str
    email: str
    loan_amount: Optional[float] = None

class WhatIfRequest(BaseModel):
    monthly_income: float
    monthly_expenses: float
    loan_amount: float
    tenure_months: int
    existing_emis: float
    credit_score: int = 650

class WhatIfResponse(BaseModel):
    monthly_emi: float
    emi_to_income_ratio: float
    eligibility_status: str
    credit_score_impact: int
    recommendations: List[str]

class CreditScoreEntry(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    user_id: str
    score: int
    month: str
    factors: Dict[str, str]
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

# ==================== AUTHENTICATION FUNCTIONS ====================

def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify a password against its hash"""
    return pwd_context.verify(plain_password, hashed_password)

def get_password_hash(password: str) -> str:
    """Hash a password"""
    return pwd_context.hash(password)

def get_user_by_email(email: str) -> Optional[Dict]:
    """Get user by email"""
    return users_db.get(email)

def authenticate_user(email: str, password: str) -> Optional[Dict]:
    """Authenticate user with email and password"""
    user = get_user_by_email(email)
    if not user:
        return None
    if not verify_password(password, user["hashed_password"]):
        return None
    return user

def create_access_token(data: dict, expires_delta: Optional[timedelta] = None):
    """Create JWT access token"""
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=15)
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt

async def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)):
    """Get current user from JWT token"""
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    
    try:
        payload = jwt.decode(credentials.credentials, SECRET_KEY, algorithms=[ALGORITHM])
        email: str = payload.get("sub")
        if email is None:
            raise credentials_exception
    except jwt.PyJWTError:
        raise credentials_exception
    
    user = get_user_by_email(email)
    if user is None:
        raise credentials_exception
    
    return user

# ==================== HELPER FUNCTIONS ====================

def calculate_emi(principal: float, annual_rate: float, tenure_months: int) -> dict:
    monthly_rate = annual_rate / (12 * 100)
    if monthly_rate == 0:
        emi = principal / tenure_months
    else:
        emi = principal * monthly_rate * (1 + monthly_rate) ** tenure_months / ((1 + monthly_rate) ** tenure_months - 1)
    
    total_payment = emi * tenure_months
    total_interest = total_payment - principal
    
    return {
        "monthly_emi": round(emi, 2),
        "total_interest": round(total_interest, 2),
        "total_payment": round(total_payment, 2)
    }

def check_eligibility(monthly_income: float, monthly_expenses: float, existing_emis: float, 
                     loan_amount: float, tenure_months: int, loan_type: str, credit_score: int = 650) -> dict:
    interest_rates = {
        "personal": 12.5,
        "education": 9.5,
        "home": 8.5
    }
    
    interest_rate = interest_rates.get(loan_type.lower(), 12.0)
    emi_calc = calculate_emi(loan_amount, interest_rate, tenure_months)
    monthly_emi = emi_calc["monthly_emi"]
    
    total_emi = monthly_emi + existing_emis
    emi_ratio = (total_emi / monthly_income) * 100
    expense_ratio = (monthly_expenses / monthly_income) * 100
    disposable_income = monthly_income - monthly_expenses - existing_emis
    
    reasons = []
    risk_factors = []
    suggestions = []
    eligible = True
    status = "Eligible"
    
    if emi_ratio > 50:
        eligible = False
        status = "Not Eligible"
        risk_factors.append(f"EMI to income ratio ({emi_ratio:.1f}%) exceeds safe limit of 50%")
        suggestions.append(f"Consider reducing loan amount by ₹{int((loan_amount * 0.3)):,} or extending tenure")
    elif emi_ratio > 40:
        status = "Partially Eligible"
        risk_factors.append(f"EMI to income ratio ({emi_ratio:.1f}%) is above recommended 40%")
        suggestions.append("Consider extending tenure by 6-12 months for comfortable repayment")
    else:
        reasons.append(f"EMI to income ratio ({emi_ratio:.1f}%) is within safe limits")
    
    if expense_ratio > 60:
        eligible = False
        status = "Not Eligible"
        risk_factors.append(f"Monthly expenses ({expense_ratio:.1f}% of income) are too high")
        suggestions.append(f"Reduce monthly expenses by ₹{int(monthly_expenses * 0.2):,} to improve eligibility")
    
    if credit_score < 600:
        eligible = False
        status = "Not Eligible"
        risk_factors.append(f"Credit score ({credit_score}) is below minimum requirement of 600")
        suggestions.append("Focus on improving credit score by paying existing EMIs on time")
    elif credit_score < 700:
        reasons.append(f"Credit score ({credit_score}) is fair but could be improved")
        suggestions.append("Build credit history for better loan terms in future")
    else:
        reasons.append(f"Excellent credit score ({credit_score})")
    
    if disposable_income < monthly_emi:
        if eligible:
            status = "Partially Eligible"
        risk_factors.append("Disposable income is insufficient to cover new EMI comfortably")
        suggestions.append(f"Increase income or reduce expenses by ₹{int(monthly_emi - disposable_income):,}")
    
    max_eligible = (monthly_income * 0.4 - existing_emis) * tenure_months / (1 + interest_rate * tenure_months / 1200)
    max_eligible_amount = max(0, max_eligible)
    
    recommended_tenure = tenure_months
    if emi_ratio > 40:
        recommended_tenure = int(tenure_months * 1.25)
    
    return {
        "status": status,
        "eligible": eligible,
        "reasons": reasons,
        "risk_factors": risk_factors,
        "suggestions": suggestions,
        "max_eligible_amount": round(max_eligible_amount, 2),
        "recommended_tenure": recommended_tenure
    }

# ==================== AUTHENTICATION ROUTES ====================

@api_router.post("/auth/signup", response_model=Token)
async def signup(user_data: UserSignup):
    """Register a new user"""
    # Check if user already exists
    if get_user_by_email(user_data.email):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email already registered"
        )
    
    # Create new user
    user_id = str(uuid.uuid4())
    hashed_password = get_password_hash(user_data.password)
    
    new_user = {
        "id": user_id,
        "email": user_data.email,
        "hashed_password": hashed_password,
        "full_name": user_data.full_name,
        "is_active": True,
        "created_at": datetime.now(timezone.utc)
    }
    
    # Store user
    users_db[user_data.email] = new_user
    
    # Create access token
    access_token_expires = timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = create_access_token(
        data={"sub": user_data.email}, expires_delta=access_token_expires
    )
    
    # Return user info (without password)
    user_info = {
        "id": new_user["id"],
        "email": new_user["email"],
        "full_name": new_user["full_name"],
        "is_active": new_user["is_active"],
        "created_at": new_user["created_at"]
    }
    
    return {
        "access_token": access_token,
        "token_type": "bearer",
        "user": user_info
    }

@api_router.post("/auth/login", response_model=Token)
async def login(user_credentials: UserLogin):
    """Login user and return access token"""
    user = authenticate_user(user_credentials.email, user_credentials.password)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    access_token_expires = timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = create_access_token(
        data={"sub": user["email"]}, expires_delta=access_token_expires
    )
    
    # Return user info (without password)
    user_info = {
        "id": user["id"],
        "email": user["email"],
        "full_name": user["full_name"],
        "is_active": user["is_active"],
        "created_at": user["created_at"]
    }
    
    return {
        "access_token": access_token,
        "token_type": "bearer",
        "user": user_info
    }

@api_router.get("/auth/me", response_model=User)
async def get_current_user_info(current_user: dict = Depends(get_current_user)):
    """Get current user information"""
    return {
        "id": current_user["id"],
        "email": current_user["email"],
        "full_name": current_user["full_name"],
        "is_active": current_user["is_active"],
        "created_at": current_user["created_at"]
    }

@api_router.post("/auth/logout")
async def logout():
    """Logout user (client should remove token)"""
    return {"message": "Successfully logged out"}

# ==================== ROUTES ====================

@api_router.get("/")
async def root():
    return {"message": "CredWise AI - API Ready"}

# User Profile Routes
@api_router.post("/user/profile", response_model=UserProfile)
async def create_profile(profile_data: UserProfileCreate, current_user: dict = Depends(get_current_user)):
    profile = UserProfile(**profile_data.model_dump())
    # Associate profile with authenticated user
    profile.id = current_user["id"]
    user_profiles[profile.id] = profile
    return profile

@api_router.get("/user/profile/{user_id}", response_model=UserProfile)
async def get_profile(user_id: str, current_user: dict = Depends(get_current_user)):
    # Users can only access their own profile
    if user_id != current_user["id"]:
        raise HTTPException(status_code=403, detail="Access denied")
    
    if user_id not in user_profiles:
        raise HTTPException(status_code=404, detail="Profile not found")
    return user_profiles[user_id]

@api_router.get("/user/profiles", response_model=List[UserProfile])
async def get_all_profiles(current_user: dict = Depends(get_current_user)):
    # Only return current user's profile
    user_profile = user_profiles.get(current_user["id"])
    return [user_profile] if user_profile else []

@api_router.put("/user/profile/{user_id}", response_model=UserProfile)
async def update_profile(user_id: str, updates: UserProfileUpdate, current_user: dict = Depends(get_current_user)):
    # Users can only update their own profile
    if user_id != current_user["id"]:
        raise HTTPException(status_code=403, detail="Access denied")
    
    if user_id not in user_profiles:
        raise HTTPException(status_code=404, detail="Profile not found")
    
    profile = user_profiles[user_id]
    update_data = {k: v for k, v in updates.model_dump().items() if v is not None}
    
    for key, value in update_data.items():
        setattr(profile, key, value)
    
    return profile

# EMI Calculator
@api_router.post("/emi/calculate", response_model=EMICalculation)
async def calculate_emi_route(request: EMIRequest, current_user: dict = Depends(get_current_user)):
    result = calculate_emi(request.principal, request.interest_rate, request.tenure_months)
    
    return EMICalculation(
        loan_type=request.loan_type,
        principal=request.principal,
        interest_rate=request.interest_rate,
        tenure_months=request.tenure_months,
        **result
    )

# Loan Eligibility
@api_router.post("/loan/eligibility", response_model=EligibilityResponse)
async def check_loan_eligibility(request: EligibilityRequest, current_user: dict = Depends(get_current_user)):
    result = check_eligibility(
        request.monthly_income,
        request.monthly_expenses,
        request.existing_emis,
        request.loan_amount,
        request.tenure_months,
        request.loan_type,
        request.credit_score
    )
    
    return EligibilityResponse(**result)

# What-If Simulator
@api_router.post("/simulate/whatif", response_model=WhatIfResponse)
async def simulate_whatif(request: WhatIfRequest, current_user: dict = Depends(get_current_user)):
    interest_rates = {
        "personal": 12.5,
        "education": 9.5,
        "home": 8.5
    }
    interest_rate = 12.0  # Default rate for simulation
    
    emi_calc = calculate_emi(request.loan_amount, interest_rate, request.tenure_months)
    monthly_emi = emi_calc["monthly_emi"]
    
    total_emi = monthly_emi + request.existing_emis
    emi_ratio = (total_emi / request.monthly_income) * 100
    
    disposable = request.monthly_income - request.monthly_expenses - request.existing_emis
    
    eligibility_status = "Eligible"
    if emi_ratio > 50:
        eligibility_status = "Not Eligible"
    elif emi_ratio > 40:
        eligibility_status = "Partially Eligible"
    
    credit_impact = 0
    if emi_ratio < 30:
        credit_impact = 10
    elif emi_ratio < 40:
        credit_impact = 5
    elif emi_ratio > 50:
        credit_impact = -15
    else:
        credit_impact = -5
    
    recommendations = []
    if emi_ratio > 40:
        recommendations.append(f"Reduce loan amount by ₹{int(request.loan_amount * 0.2):,} to improve eligibility")
    if disposable < monthly_emi:
        recommendations.append(f"Increase income or reduce expenses to create ₹{int(monthly_emi - disposable):,} buffer")
    if emi_ratio < 35:
        recommendations.append("Your financial position is strong for this loan")
    
    return WhatIfResponse(
        monthly_emi=monthly_emi,
        emi_to_income_ratio=round(emi_ratio, 2),
        eligibility_status=eligibility_status,
        credit_score_impact=credit_impact,
        recommendations=recommendations
    )

# Credit Score Tracking
@api_router.get("/credit/score/{user_id}", response_model=List[CreditScoreEntry])
async def get_credit_scores(user_id: str, current_user: dict = Depends(get_current_user)):
    # Users can only access their own credit scores
    if user_id != current_user["id"]:
        raise HTTPException(status_code=403, detail="Access denied")
    
    if user_id not in credit_scores:
        # Generate mock credit score data
        base_score = 650
        months = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun']
        mock_scores = []
        
        for i, month in enumerate(months):
            score_entry = CreditScoreEntry(
                user_id=user_id,
                score=base_score + (i * 5),
                month=month,
                factors={
                    "payment_history": "Good" if i > 2 else "Fair",
                    "credit_utilization": "Low",
                    "credit_age": "Moderate"
                }
            )
            mock_scores.append(score_entry)
        
        credit_scores[user_id] = mock_scores
    
    return credit_scores[user_id]

# ==================== AI-POWERED ROUTES ====================

@api_router.post("/ai/credit-analysis")
async def ai_credit_analysis(request: AIAnalysisRequest, current_user: dict = Depends(get_current_user)):
    """Advanced AI-powered credit analysis with explainable decisions"""
    try:
        # Prepare user data for AI analysis
        user_data = {
            'monthly_income': request.monthly_income,
            'monthly_expenses': request.monthly_expenses,
            'existing_emis': request.existing_emis,
            'age': request.age,
            'employment_stability': 2.5,  # Default value
            'credit_history_length': max(0, request.age - 20),
            'payment_history_score': min(100, request.credit_score / 8.5),
            'credit_utilization_ratio': 30,  # Default assumption
            'debt_to_income_ratio': (request.existing_emis / request.monthly_income) * 100,
            'loan_amount_ratio': (request.loan_amount or 500000) / (request.monthly_income * 12) * 100 if request.loan_amount else 200
        }
        
        # Get AI credit analysis
        credit_analysis = credit_model.explain_prediction(user_data)
        
        return {
            "ai_analysis": credit_analysis,
            "credit_score_prediction": {
                "predicted_score": int(650 + (credit_analysis['default_probability'] * -200)),
                "confidence": 0.85,
                "factors_analysis": credit_analysis['feature_importance']
            },
            "risk_assessment": {
                "risk_level": credit_analysis['risk_level'],
                "default_probability": credit_analysis['default_probability'],
                "explanations": credit_analysis['explanations']
            },
            "recommendations": credit_analysis['recommendations']
        }
        
    except Exception as e:
        return {
            "ai_analysis": {"error": f"AI analysis unavailable: {str(e)}"},
            "credit_score_prediction": {"predicted_score": request.credit_score, "confidence": 0.5},
            "risk_assessment": {"risk_level": "Medium", "default_probability": 0.3},
            "recommendations": ["Complete profile for better analysis"]
        }

@api_router.post("/ai/personalized-recommendations")
async def get_personalized_recommendations(request: AIAnalysisRequest, current_user: dict = Depends(get_current_user)):
    """Get AI-powered personalized financial recommendations"""
    try:
        user_profile = {
            'monthly_income': request.monthly_income,
            'monthly_expenses': request.monthly_expenses,
            'existing_emis': request.existing_emis,
            'age': request.age,
            'employment_type': request.employment_type,
            'credit_score': request.credit_score,
            'debt_to_income_ratio': (request.existing_emis / request.monthly_income) * 100,
            'has_life_insurance': False,  # Default assumption
            'has_retirement_plan': False,  # Default assumption
            'emergency_fund_months': 2,  # Default assumption
            'investment_ratio': 10  # Default assumption
        }
        
        loan_request = None
        if request.loan_amount:
            loan_request = {
                'loan_amount': request.loan_amount,
                'loan_type': request.loan_type,
                'tenure_months': 36,
                'monthly_emi': calculate_emi(request.loan_amount, 12.5, 36)
            }
        
        # Get AI recommendations
        recommendations = recommendation_engine.get_personalized_recommendations(
            user_profile, loan_request
        )
        
        return {
            "user_segments": recommendations['user_segments'],
            "total_recommendations": recommendations['total_recommendations'],
            "high_priority_count": recommendations['high_priority_count'],
            "recommendations_by_timeframe": {
                timeframe: [
                    {
                        "type": rec.type.value,
                        "title": rec.title,
                        "description": rec.description,
                        "priority": rec.priority,
                        "impact_score": rec.impact_score,
                        "timeframe": rec.timeframe,
                        "action_items": rec.action_items,
                        "expected_outcome": rec.expected_outcome
                    }
                    for rec in recs
                ]
                for timeframe, recs in recommendations['recommendations_by_timeframe'].items()
            },
            "top_recommendations": [
                {
                    "type": rec.type.value,
                    "title": rec.title,
                    "description": rec.description,
                    "priority": rec.priority,
                    "impact_score": rec.impact_score,
                    "action_items": rec.action_items,
                    "expected_outcome": rec.expected_outcome
                }
                for rec in recommendations['top_recommendations']
            ]
        }
        
    except Exception as e:
        return {
            "error": f"Recommendation engine unavailable: {str(e)}",
            "user_segments": ["general"],
            "total_recommendations": 0,
            "recommendations_by_timeframe": {"immediate": [], "short_term": [], "long_term": []},
            "top_recommendations": []
        }

@api_router.post("/ai/fraud-detection")
async def fraud_detection_check(request: FraudCheckRequest, current_user: dict = Depends(get_current_user)):
    """AI-powered fraud detection for loan applications"""
    try:
        user_data = {
            'monthly_income': request.monthly_income,
            'monthly_expenses': request.monthly_expenses,
            'existing_emis': request.existing_emis,
            'age': request.age,
            'employment_type': request.employment_type,
            'name': request.name,
            'email': request.email
        }
        
        application_metadata = {
            'ip_address': '127.0.0.1',  # Would be real IP in production
            'user_agent': 'CreditCoach-Web-App',
            'timestamp': datetime.now()
        }
        
        # Run fraud detection
        fraud_analysis = fraud_detector.comprehensive_fraud_check(user_data, application_metadata)
        
        return {
            "fraud_analysis": {
                "overall_risk_level": fraud_analysis['overall_risk_level'],
                "risk_score": fraud_analysis['risk_score'],
                "total_alerts": fraud_analysis['total_alerts'],
                "requires_manual_review": fraud_analysis['requires_manual_review'],
                "auto_approval_eligible": fraud_analysis['auto_approval_eligible']
            },
            "alerts": [
                {
                    "risk_level": alert.risk_level.value,
                    "confidence": alert.confidence,
                    "fraud_type": alert.fraud_type,
                    "description": alert.description,
                    "indicators": alert.indicators,
                    "recommended_actions": alert.recommended_actions
                }
                for alert in fraud_analysis['all_alerts']
            ],
            "recommendations": fraud_analysis['recommendations']
        }
        
    except Exception as e:
        return {
            "fraud_analysis": {
                "overall_risk_level": "medium",
                "risk_score": 0.3,
                "total_alerts": 0,
                "requires_manual_review": False,
                "auto_approval_eligible": True
            },
            "alerts": [],
            "recommendations": ["Standard processing acceptable"],
            "error": f"Fraud detection unavailable: {str(e)}"
        }

@api_router.get("/ai/market-intelligence")
async def get_market_intelligence(current_user: dict = Depends(get_current_user)):
    """Get AI-powered market intelligence and insights"""
    try:
        # Get market insights
        insights = market_intelligence.generate_market_insights()
        
        # Get interest rate forecasts
        forecasts = {}
        for loan_type in ['personal_loan', 'home_loan', 'education_loan']:
            try:
                forecasts[loan_type] = market_intelligence.get_interest_rate_forecast(loan_type)
            except:
                forecasts[loan_type] = {"error": "Forecast unavailable"}
        
        # Get competitive positioning
        competitive_analysis = {}
        for loan_type in ['personal_loan', 'home_loan', 'education_loan']:
            try:
                competitive_analysis[loan_type] = market_intelligence.get_competitive_positioning(loan_type)
            except:
                competitive_analysis[loan_type] = {"error": "Analysis unavailable"}
        
        return {
            "market_insights": [
                {
                    "category": insight.category,
                    "insight": insight.insight,
                    "confidence": insight.confidence,
                    "impact": insight.impact,
                    "timeframe": insight.timeframe,
                    "data_points": insight.data_points
                }
                for insight in insights
            ],
            "interest_rate_forecasts": forecasts,
            "competitive_analysis": competitive_analysis,
            "last_updated": datetime.now().isoformat()
        }
        
    except Exception as e:
        return {
            "market_insights": [],
            "interest_rate_forecasts": {},
            "competitive_analysis": {},
            "error": f"Market intelligence unavailable: {str(e)}",
            "last_updated": datetime.now().isoformat()
        }

@api_router.post("/ai/loan-product-recommendations")
async def get_loan_product_recommendations(request: AIAnalysisRequest, current_user: dict = Depends(get_current_user)):
    """Get AI-powered loan product recommendations"""
    try:
        user_profile = {
            'monthly_income': request.monthly_income,
            'credit_score': request.credit_score,
            'employment_type': request.employment_type,
            'age': request.age
        }
        
        loan_purpose = request.loan_type or 'personal'
        
        # Get product recommendations
        products = recommendation_engine.get_loan_product_recommendations(user_profile, loan_purpose)
        
        return {
            "recommended_products": products,
            "user_profile_summary": {
                "income_bracket": "high" if request.monthly_income > 100000 else "medium" if request.monthly_income > 50000 else "standard",
                "credit_category": "excellent" if request.credit_score > 750 else "good" if request.credit_score > 650 else "fair",
                "employment_stability": request.employment_type
            },
            "personalization_factors": [
                f"Income level: ₹{request.monthly_income:,}",
                f"Credit score: {request.credit_score}",
                f"Employment: {request.employment_type}",
                f"Age group: {request.age}"
            ]
        }
        
    except Exception as e:
        return {
            "recommended_products": [],
            "error": f"Product recommendation unavailable: {str(e)}",
            "user_profile_summary": {},
            "personalization_factors": []
        }

@api_router.post("/ai/market-opportunity-analysis")
async def analyze_market_opportunity(request: AIAnalysisRequest, current_user: dict = Depends(get_current_user)):
    """Analyze market opportunity for specific user and loan request"""
    try:
        user_profile = {
            'monthly_income': request.monthly_income,
            'age': request.age,
            'employment_type': request.employment_type,
            'credit_score': request.credit_score,
            'debt_to_income_ratio': (request.existing_emis / request.monthly_income) * 100,
            'credit_history_length': max(0, request.age - 20)
        }
        
        loan_request = {
            'loan_type': request.loan_type or 'personal',
            'loan_amount': request.loan_amount or 500000,
            'tenure_months': 36
        }
        
        # Get market opportunity analysis
        opportunity = market_intelligence.analyze_market_opportunity(user_profile, loan_request)
        
        return {
            "opportunity_analysis": opportunity,
            "market_timing": {
                "current_month": datetime.now().strftime("%B"),
                "seasonal_factor": opportunity.get('seasonal_factor', 'Normal Season'),
                "timing_recommendation": "Good time to apply" if opportunity['opportunity_score'] > 0.6 else "Consider waiting for better conditions"
            },
            "user_segment_insights": {
                "segment": opportunity['user_segment'],
                "market_position": "Underserved" if opportunity['user_segment'] in ['first_time_borrowers', 'gig_economy_workers'] else "Mainstream"
            }
        }
        
    except Exception as e:
        return {
            "opportunity_analysis": {"opportunity_score": 0.5, "market_attractiveness": "Moderate"},
            "error": f"Market opportunity analysis unavailable: {str(e)}",
            "market_timing": {},
            "user_segment_insights": {}
        }

app.include_router(api_router)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)