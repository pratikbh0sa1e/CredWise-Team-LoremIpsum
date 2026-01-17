from fastapi import FastAPI, APIRouter, HTTPException
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import logging
from pathlib import Path
from pydantic import BaseModel, Field, ConfigDict
from typing import List, Optional, Dict
import uuid
from datetime import datetime, timezone

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

app = FastAPI()
api_router = APIRouter(prefix="/api")

# ==================== MODELS ====================

class UserProfile(BaseModel):
    model_config = ConfigDict(extra="ignore")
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
    user_id: str
    loan_amount: float
    tenure_months: int
    loan_type: str

class WhatIfRequest(BaseModel):
    current_income: float
    current_expenses: float
    loan_amount: float
    tenure_months: int
    existing_emis: float
    interest_rate: float

class WhatIfResponse(BaseModel):
    monthly_emi: float
    emi_to_income_ratio: float
    eligibility_status: str
    credit_score_impact: int
    recommendations: List[str]

class CreditScoreEntry(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    user_id: str
    score: int
    month: str
    factors: Dict[str, str]
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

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

def check_eligibility(profile: UserProfile, loan_amount: float, tenure_months: int, loan_type: str) -> dict:
    interest_rates = {
        "personal": 12.5,
        "education": 9.5,
        "home": 8.5
    }
    
    interest_rate = interest_rates.get(loan_type.lower(), 12.0)
    emi_calc = calculate_emi(loan_amount, interest_rate, tenure_months)
    monthly_emi = emi_calc["monthly_emi"]
    
    total_emi = monthly_emi + profile.existing_emis
    emi_ratio = (total_emi / profile.monthly_income) * 100
    expense_ratio = (profile.monthly_expenses / profile.monthly_income) * 100
    disposable_income = profile.monthly_income - profile.monthly_expenses - profile.existing_emis
    
    reasons = []
    risk_factors = []
    suggestions = []
    eligible = True
    status = "Eligible"
    
    if emi_ratio > 50:
        eligible = False
        status = "Not Eligible"
        reasons.append(f"EMI to income ratio ({emi_ratio:.1f}%) exceeds safe limit of 50%")
        risk_factors.append("High EMI burden")
        suggestions.append(f"Consider reducing loan amount by ₹{int((loan_amount * 0.3)):,} or extending tenure")
    elif emi_ratio > 40:
        status = "Partially Eligible"
        reasons.append(f"EMI to income ratio ({emi_ratio:.1f}%) is above recommended 40%")
        risk_factors.append("Moderate EMI burden")
        suggestions.append("Consider extending tenure by 6-12 months for comfortable repayment")
    else:
        reasons.append(f"EMI to income ratio ({emi_ratio:.1f}%) is within safe limits")
    
    if expense_ratio > 60:
        eligible = False
        status = "Not Eligible"
        reasons.append(f"Monthly expenses ({expense_ratio:.1f}% of income) are too high")
        risk_factors.append("High expense ratio")
        suggestions.append(f"Reduce monthly expenses by ₹{int(profile.monthly_expenses * 0.2):,} to improve eligibility")
    
    if profile.credit_score < 600:
        eligible = False
        status = "Not Eligible"
        reasons.append(f"Credit score ({profile.credit_score}) is below minimum requirement of 600")
        risk_factors.append("Low credit score")
        suggestions.append("Focus on improving credit score by paying existing EMIs on time")
    elif profile.credit_score < 700:
        reasons.append(f"Credit score ({profile.credit_score}) is fair but could be improved")
        suggestions.append("Build credit history for better loan terms in future")
    else:
        reasons.append(f"Excellent credit score ({profile.credit_score})")
    
    if disposable_income < monthly_emi:
        if eligible:
            status = "Partially Eligible"
        reasons.append("Disposable income is insufficient to cover new EMI comfortably")
        suggestions.append(f"Increase income or reduce expenses by ₹{int(monthly_emi - disposable_income):,}")
    
    max_eligible = (profile.monthly_income * 0.4 - profile.existing_emis) * tenure_months / (1 + interest_rate * tenure_months / 1200)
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

# ==================== ROUTES ====================

@api_router.get("/")
async def root():
    return {"message": "CreditCoach AI - API Ready"}

# User Profile Routes
@api_router.post("/profile", response_model=UserProfile)
async def create_profile(profile_data: UserProfileCreate):
    profile = UserProfile(**profile_data.model_dump())
    doc = profile.model_dump()
    doc['created_at'] = doc['created_at'].isoformat()
    
    await db.user_profiles.insert_one(doc)
    return profile

@api_router.get("/profile/{user_id}", response_model=UserProfile)
async def get_profile(user_id: str):
    profile = await db.user_profiles.find_one({"id": user_id}, {"_id": 0})
    if not profile:
        raise HTTPException(status_code=404, detail="Profile not found")
    
    if isinstance(profile.get('created_at'), str):
        profile['created_at'] = datetime.fromisoformat(profile['created_at'])
    
    return profile

@api_router.get("/profiles", response_model=List[UserProfile])
async def get_all_profiles():
    profiles = await db.user_profiles.find({}, {"_id": 0}).to_list(100)
    
    for profile in profiles:
        if isinstance(profile.get('created_at'), str):
            profile['created_at'] = datetime.fromisoformat(profile['created_at'])
    
    return profiles

@api_router.put("/profile/{user_id}", response_model=UserProfile)
async def update_profile(user_id: str, updates: UserProfileUpdate):
    profile = await db.user_profiles.find_one({"id": user_id}, {"_id": 0})
    if not profile:
        raise HTTPException(status_code=404, detail="Profile not found")
    
    update_data = {k: v for k, v in updates.model_dump().items() if v is not None}
    
    if update_data:
        await db.user_profiles.update_one({"id": user_id}, {"$set": update_data})
        profile.update(update_data)
    
    if isinstance(profile.get('created_at'), str):
        profile['created_at'] = datetime.fromisoformat(profile['created_at'])
    
    return profile

# EMI Calculator
@api_router.post("/emi/calculate", response_model=EMICalculation)
async def calculate_emi_route(request: EMIRequest):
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
async def check_loan_eligibility(request: EligibilityRequest):
    profile = await db.user_profiles.find_one({"id": request.user_id}, {"_id": 0})
    if not profile:
        raise HTTPException(status_code=404, detail="User profile not found")
    
    if isinstance(profile.get('created_at'), str):
        profile['created_at'] = datetime.fromisoformat(profile['created_at'])
    
    user_profile = UserProfile(**profile)
    result = check_eligibility(user_profile, request.loan_amount, request.tenure_months, request.loan_type)
    
    return EligibilityResponse(**result)

# What-If Simulator
@api_router.post("/simulate/whatif", response_model=WhatIfResponse)
async def simulate_whatif(request: WhatIfRequest):
    emi_calc = calculate_emi(request.loan_amount, request.interest_rate, request.tenure_months)
    monthly_emi = emi_calc["monthly_emi"]
    
    total_emi = monthly_emi + request.existing_emis
    emi_ratio = (total_emi / request.current_income) * 100
    
    disposable = request.current_income - request.current_expenses - request.existing_emis
    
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
async def get_credit_scores(user_id: str):
    scores = await db.credit_scores.find({"user_id": user_id}, {"_id": 0}).to_list(100)
    
    for score in scores:
        if isinstance(score.get('timestamp'), str):
            score['timestamp'] = datetime.fromisoformat(score['timestamp'])
    
    if not scores:
        profile = await db.user_profiles.find_one({"id": user_id}, {"_id": 0})
        if profile:
            mock_scores = []
            base_score = profile.get('credit_score', 650)
            months = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun']
            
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
                doc = score_entry.model_dump()
                doc['timestamp'] = doc['timestamp'].isoformat()
                await db.credit_scores.insert_one(doc)
                mock_scores.append(score_entry)
            
            return mock_scores
    
    return scores

app.include_router(api_router)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=os.environ.get('CORS_ORIGINS', '*').split(','),
    allow_methods=["*"],
    allow_headers=["*"],
)

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()