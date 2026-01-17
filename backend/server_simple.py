from fastapi import FastAPI, APIRouter, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from typing import List, Optional, Dict
import uuid
from datetime import datetime, timezone
import math

app = FastAPI(title="CreditCoach AI API", version="1.0.0")
api_router = APIRouter(prefix="/api")

# In-memory storage for demo
user_profiles = {}
credit_scores = {}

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

# ==================== ROUTES ====================

@api_router.get("/")
async def root():
    return {"message": "CreditCoach AI - API Ready"}

# User Profile Routes
@api_router.post("/user/profile", response_model=UserProfile)
async def create_profile(profile_data: UserProfileCreate):
    profile = UserProfile(**profile_data.model_dump())
    user_profiles[profile.id] = profile
    return profile

@api_router.get("/user/profile/{user_id}", response_model=UserProfile)
async def get_profile(user_id: str):
    if user_id not in user_profiles:
        raise HTTPException(status_code=404, detail="Profile not found")
    return user_profiles[user_id]

@api_router.get("/user/profiles", response_model=List[UserProfile])
async def get_all_profiles():
    return list(user_profiles.values())

@api_router.put("/user/profile/{user_id}", response_model=UserProfile)
async def update_profile(user_id: str, updates: UserProfileUpdate):
    if user_id not in user_profiles:
        raise HTTPException(status_code=404, detail="Profile not found")
    
    profile = user_profiles[user_id]
    update_data = {k: v for k, v in updates.model_dump().items() if v is not None}
    
    for key, value in update_data.items():
        setattr(profile, key, value)
    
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
async def simulate_whatif(request: WhatIfRequest):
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
async def get_credit_scores(user_id: str):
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