from fastapi import FastAPI, APIRouter, HTTPException, Depends, status, Request
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials, OAuth2PasswordBearer, OAuth2PasswordRequestForm
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field, EmailStr, field_validator
from typing import List, Optional, Dict, Union
import uuid
import time
import json
from datetime import datetime, timezone, timedelta
import math
import hashlib
import jwt
from passlib.context import CryptContext
import re
import os
from motor.motor_asyncio import AsyncIOMotorClient
import logging
from pathlib import Path
from dotenv import load_dotenv
from fastapi.middleware.cors import CORSMiddleware
# Load environment variables (try both methods for compatibility)
ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')  # Load from .env file
load_dotenv()  # Load from system environment

# Production environment detection
IS_PRODUCTION = os.environ.get('RENDER') == 'true'

# Debug environment variables
print(f"🔧 Environment Debug:")
print(f"   IS_PRODUCTION: {IS_PRODUCTION}")
print(f"   RENDER: {os.environ.get('RENDER', 'NOT SET')}")
print(f"   CORS_ORIGINS: {os.environ.get('CORS_ORIGINS', 'NOT SET')}")
print(f"   PORT: {os.environ.get('PORT', 'NOT SET')}")
print(f"   JWT_SECRET_KEY: {'SET' if os.environ.get('JWT_SECRET_KEY') else 'NOT SET'}")
print("=" * 50)

# Import AI models
try:
    import sys
    import os
    sys.path.append(os.path.dirname(os.path.abspath(__file__)))
    
    from ai_models.credit_scoring_model import credit_model, initialize_credit_model
    from ai_models.recommendation_engine import recommendation_engine
    from ai_models.fraud_detection import fraud_detector
    from ai_models.market_intelligence import market_intelligence
    from ai_models.eligibility_forecasting import eligibility_forecaster, initialize_eligibility_forecaster, LoanType, ForecastHorizon, LoanType, ForecastHorizon
    AI_MODELS_AVAILABLE = True
    if IS_PRODUCTION:
        print("SUCCESS: AI models initialized successfully")
except ImportError as e:
    AI_MODELS_AVAILABLE = False
    print(f"WARNING: AI models not available - running in basic mode: {e}")
    print(f"Current working directory: {os.getcwd()}")
    print(f"Python path: {sys.path}")



# Import Community Service Models
try:
    from community_models import (
        SendMessageRequest, ReplyMessageRequest, VoteMessageRequest, 
        VoteType, ChannelResponse, MessageResponse
    )
    from community_service import get_community_service
except ImportError as e:
    print(f"WARNING: Community service modules not found: {e}")

# Import cache service
try:
    from cache_service import init_cache_service, get_cache_service
    CACHE_AVAILABLE = True
except ImportError as e:
    print(f"WARNING: Cache service not available: {e}")
    CACHE_AVAILABLE = False
    def get_cache_service():
        return None

# Database setup with production handling
try:
    mongo_url = os.environ.get('MONGODB_URL') or os.environ.get('MONGO_URL')
    client = AsyncIOMotorClient(mongo_url, serverSelectionTimeoutMS=5000)
    db = client[os.environ.get('DB_NAME', 'credwise')]
    # Temporarily disable database for SSL issues
    # DATABASE_AVAILABLE = False
    # print("INFO: Database temporarily disabled due to SSL connection issues")
    DATABASE_AVAILABLE = True
    if IS_PRODUCTION:
        print("SUCCESS: Database connection established")
except Exception as e:
    print(f"WARNING: Database not available: {e} - using in-memory storage")
    DATABASE_AVAILABLE = False

from contextlib import asynccontextmanager

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    logger.info("CredWise API starting up...")
    logger.info(f"Database: {'Available' if DATABASE_AVAILABLE else 'In-memory fallback'}")
    logger.info(f"AI Models: {'Available' if AI_MODELS_AVAILABLE else 'Basic mode'}")
    
    # Initialize cache service
    if CACHE_AVAILABLE:
        init_cache_service()
        logger.info("Cache service initialized")
    
    # Initialize community service
    if DATABASE_AVAILABLE:
        from community_service import CommunityService
        global community_service
        community_service = CommunityService(db)
        
        # Initialize default channels
        await community_service.initialize_default_channels()
        logger.info("Community service initialized with default channels")
        
        # Set global service instance
        import community_service as cs
        cs.community_service = community_service

    
    # Initialize demo users in database if available
    if DATABASE_AVAILABLE:
        try:
            for email, user_data in demo_users.items():
                existing_user = await db.users.find_one({"email": email})
                if not existing_user:
                    doc = user_data.copy()
                    doc['created_at'] = doc['created_at'].isoformat() if isinstance(doc['created_at'], datetime) else doc['created_at']
                    await db.users.insert_one(doc)
                    logger.info(f"SUCCESS: Demo user {email} created in database")
                else:
                    logger.info(f"INFO: Demo user {email} already exists in database")
        except Exception as e:
            logger.warning(f"WARNING: Could not initialize demo users in database: {e}")
    
    # Initialize Firebase Auth
    try:
        from services.firebase_auth import init_firebase
        firebase_ok = init_firebase()
        if firebase_ok:
            logger.info("Firebase Auth initialized")
        else:
            logger.warning("Firebase Auth not available — falling back to local auth only")
    except Exception as e:
        logger.warning(f"Firebase init skipped: {e}")

    # Warm up LLM for faster first responses
    try:
        from modules.llm_financial_agent import warmup_llm
        await warmup_llm()
        logger.info("LLM pre-warming completed")
    except Exception as e:
        logger.warning(f"LLM warmup skipped: {e}")
    
    yield
    
    # Shutdown
    if DATABASE_AVAILABLE:
        client.close()
    logger.info("CredWise API shutting down...")

# FastAPI app setup with lifespan
app = FastAPI(
    title="CredWise AI API", 
    version="2.0.0", 
    description="AI-Powered Credit Health & Loan Guidance Platform with Enhanced Authentication",
    lifespan=lifespan
)

# CORS Configuration
cors_origins_str = os.environ.get('CORS_ORIGINS', 'http://localhost:3000,http://localhost:3001')
cors_origins = [origin.strip() for origin in cors_origins_str.split(',')]

app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ... (imports)
try:
    from modules.llm_financial_agent.router import router as ai_agent_router
    AI_ROUTER_AVAILABLE = True
except ImportError as e:
    logger.warning(f"AI Assistant router not available: {e}")
    AI_ROUTER_AVAILABLE = False

api_router = APIRouter(prefix="/api")

if AI_ROUTER_AVAILABLE:
    api_router.include_router(ai_agent_router)


# Authentication configuration
SECRET_KEY = os.environ.get('JWT_SECRET_KEY', 'credwise_secret_key_2024_secure_token_change_in_production')
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = int(os.environ.get('ACCESS_TOKEN_EXPIRE_MINUTES', '30'))
REFRESH_TOKEN_EXPIRE_DAYS = int(os.environ.get('REFRESH_TOKEN_EXPIRE_DAYS', '7'))

# Password hashing
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
security = HTTPBearer()
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/auth/token")

# Initialize AI models if available
if AI_MODELS_AVAILABLE:
    try:
        initialize_credit_model()
        print("SUCCESS: Credit scoring model initialized")
        
        # Initialize forecasting models
        initialize_eligibility_forecaster()
        print("SUCCESS: Eligibility forecasting model initialized")
        
        print("SUCCESS: All AI models initialized successfully")
    except Exception as e:
        print(f"WARNING: Could not initialize AI models: {e}")
        AI_MODELS_AVAILABLE = False

# In-memory storage for demo (fallback when database is not available)
users_db = {}
user_profiles = {}
credit_scores = {}
refresh_tokens = {}

# Demo users for testing (using pre-computed hashes)
demo_users = {
    "demo@credwise.com": {
        "id": "demo-user-1",
        "email": "demo@credwise.com",
        "hashed_password": "$2b$12$QxoVAyrdjZLJ7D8B929BqubSbUp8NWq8qI1EpDzKP4rQ.1iw0k3KO",
        "full_name": "Demo User",
        "is_active": True,
        "is_verified": True,
        "created_at": datetime.now(timezone.utc),
        "last_login": None,
        "login_attempts": 0,
        "locked_until": None
    },
    "admin@credwise.com": {
        "id": "admin-user-1", 
        "email": "admin@credwise.com",
        "hashed_password": "$2b$12$LkE4sG92SDkPP4S7Q.9tcuf2pUzIeDSz4uIzck5JKc.zMXt8UCgI2",
        "full_name": "Admin User",
        "is_active": True,
        "is_verified": True,
        "is_admin": True,  # Admin role flag
        "created_at": datetime.now(timezone.utc),
        "last_login": None,
        "login_attempts": 0,
        "locked_until": None
    }
}

# Initialize demo users
users_db = {}
users_db.update(demo_users)

# ==================== VALIDATION MODELS ====================

class PasswordValidator:
    @staticmethod
    def validate_password(password: str) -> Dict[str, Union[bool, List[str]]]:
        """Comprehensive password validation"""
        errors = []
        
        if len(password) < 8:
            errors.append("Password must be at least 8 characters long")
        if len(password) > 128:
            errors.append("Password must be less than 128 characters")
        if not re.search(r"[a-z]", password):
            errors.append("Password must contain at least one lowercase letter")
        if not re.search(r"[A-Z]", password):
            errors.append("Password must contain at least one uppercase letter")
        if not re.search(r"\d", password):
            errors.append("Password must contain at least one number")
        if not re.search(r"[!@#$%^&*(),.?\":{}|<>]", password):
            errors.append("Password must contain at least one special character")
        if re.search(r"\s", password):
            errors.append("Password cannot contain spaces")
        
        # Common password patterns
        common_patterns = [
            r"123456", r"password", r"qwerty", r"abc123", 
            r"admin", r"letmein", r"welcome", r"monkey"
        ]
        for pattern in common_patterns:
            if re.search(pattern, password.lower()):
                errors.append("Password contains common patterns and is not secure")
                break
        
        return {
            "is_valid": len(errors) == 0,
            "errors": errors,
            "strength": "strong" if len(errors) == 0 else "weak"
        }

class EmailValidator:
    @staticmethod
    def validate_email(email: str) -> Dict[str, Union[bool, List[str]]]:
        """Enhanced email validation"""
        errors = []
        
        # Basic format check
        email_pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
        if not re.match(email_pattern, email):
            errors.append("Invalid email format")
        
        # Length check
        if len(email) > 254:
            errors.append("Email address is too long")
        
        # Domain validation
        if '@' in email:
            local, domain = email.rsplit('@', 1)
            if len(local) > 64:
                errors.append("Email local part is too long")
            if len(domain) > 253:
                errors.append("Email domain is too long")
        
        return {
            "is_valid": len(errors) == 0,
            "errors": errors
        }

# ==================== AUTHENTICATION MODELS ====================

class UserSignup(BaseModel):
    email: EmailStr
    password: str = Field(..., min_length=8, max_length=128)
    full_name: str = Field(..., min_length=2, max_length=100)
    confirm_password: str
    
    @field_validator('email')
    @classmethod
    def validate_email_format(cls, v):
        validation = EmailValidator.validate_email(v)
        if not validation['is_valid']:
            raise ValueError('; '.join(validation['errors']))
        return v.lower()
    
    @field_validator('password')
    @classmethod
    def validate_password_strength(cls, v):
        validation = PasswordValidator.validate_password(v)
        if not validation['is_valid']:
            raise ValueError('; '.join(validation['errors']))
        return v
    
    @field_validator('confirm_password')
    @classmethod
    def passwords_match(cls, v, info):
        if 'password' in info.data and v != info.data['password']:
            raise ValueError('Passwords do not match')
        return v
    
    @field_validator('full_name')
    @classmethod
    def validate_full_name(cls, v):
        if not re.match(r'^[a-zA-Z\s\-\.\']+$', v):
            raise ValueError('Full name can only contain letters, spaces, hyphens, dots, and apostrophes')
        return v.strip()

class UserLogin(BaseModel):
    email: EmailStr
    password: str
    remember_me: bool = False
    
    @field_validator('email')
    @classmethod
    def validate_email_format(cls, v):
        return v.lower()

class PasswordReset(BaseModel):
    email: EmailStr
    
class PasswordResetConfirm(BaseModel):
    token: str
    new_password: str = Field(..., min_length=8, max_length=128)
    confirm_password: str
    
    @field_validator('new_password')
    @classmethod
    def validate_password_strength(cls, v):
        validation = PasswordValidator.validate_password(v)
        if not validation['is_valid']:
            raise ValueError('; '.join(validation['errors']))
        return v
    
    @field_validator('confirm_password')
    @classmethod
    def passwords_match(cls, v, info):
        if 'new_password' in info.data and v != info.data['new_password']:
            raise ValueError('Passwords do not match')
        return v

class ChangePassword(BaseModel):
    current_password: str
    new_password: str = Field(..., min_length=8, max_length=128)
    confirm_password: str
    
    @field_validator('new_password')
    @classmethod
    def validate_password_strength(cls, v):
        validation = PasswordValidator.validate_password(v)
        if not validation['is_valid']:
            raise ValueError('; '.join(validation['errors']))
        return v
    
    @field_validator('confirm_password')
    @classmethod
    def passwords_match(cls, v, info):
        if 'new_password' in info.data and v != info.data['new_password']:
            raise ValueError('Passwords do not match')
        return v

class Token(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str
    expires_in: int
    user: Dict

class RefreshTokenRequest(BaseModel):
    refresh_token: str

class User(BaseModel):
    id: str
    email: str
    full_name: str
    is_active: bool
    is_verified: bool
    is_admin: bool = False  # Admin role flag
    created_at: datetime
    last_login: Optional[datetime] = None

# ==================== BUSINESS MODELS ====================

class UserProfile(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    user_id: str
    name: str
    email: str
    age: int = Field(..., ge=18, le=100)
    monthly_income: float = Field(..., gt=0)
    monthly_expenses: float = Field(..., ge=0)
    existing_emis: float = Field(default=0, ge=0)
    employment_type: str
    credit_score: int = Field(default=650, ge=300, le=850)
    # Credit profile fields
    employment_stability: Optional[float] = None
    credit_history_length: Optional[float] = None
    payment_history_score: Optional[float] = None
    credit_utilization_ratio: Optional[float] = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class UserProfileCreate(BaseModel):
    name: str = Field(..., min_length=2, max_length=100)
    age: int = Field(..., ge=18, le=100)
    monthly_income: float = Field(..., gt=0, le=10000000)
    monthly_expenses: float = Field(..., ge=0)
    existing_emis: float = Field(default=0, ge=0)
    employment_type: str = Field(..., pattern="^(salaried|self_employed|business_owner|freelancer|student|retired)$")
    # Credit profile fields — optional, used for accurate credit score calculation
    employment_stability: Optional[float] = Field(default=None, ge=0, le=50)
    credit_history_length: Optional[float] = Field(default=None, ge=0, le=50)
    payment_history_score: Optional[float] = Field(default=None, ge=0, le=100)
    credit_utilization_ratio: Optional[float] = Field(default=None, ge=0, le=100)
    
    @field_validator('monthly_expenses')
    @classmethod
    def expenses_not_exceed_income(cls, v, info):
        if 'monthly_income' in info.data and v > info.data['monthly_income']:
            raise ValueError('Monthly expenses cannot exceed monthly income')
        return v
    
    @field_validator('existing_emis')
    @classmethod
    def emis_reasonable(cls, v, info):
        if 'monthly_income' in info.data and v > info.data['monthly_income'] * 0.8:
            raise ValueError('Existing EMIs seem unreasonably high compared to income')
        return v

class UserProfileUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=2, max_length=100)
    monthly_income: Optional[float] = Field(None, gt=0, le=10000000)
    monthly_expenses: Optional[float] = Field(None, ge=0)
    existing_emis: Optional[float] = Field(None, ge=0)
    employment_type: Optional[str] = Field(None, pattern="^(salaried|self_employed|business_owner|freelancer|student|retired)$")

# ==================== FORECASTING MODELS ====================

class EligibilityForecastRequest(BaseModel):
    user_profile: Dict
    loan_types: Optional[List[str]] = Field(default=None, description="List of loan types: personal_loan, home_loan, education_loan, business_loan, car_loan")
    horizons: Optional[List[int]] = Field(default=None, description="Forecast horizons in months: 1, 3, 6, 12")

class OptimalTimingRequest(BaseModel):
    user_profile: Dict
    loan_types: Optional[List[str]] = Field(default=None, description="List of loan types to analyze")

class ImprovementPathRequest(BaseModel):
    user_profile: Dict
    target_loan_type: str = Field(..., description="Target loan type: personal_loan, home_loan, education_loan, business_loan, car_loan")
    target_horizon: int = Field(default=6, ge=1, le=12, description="Target timeline in months")

class WhatIfScenarioRequest(BaseModel):
    user_profile: Dict
    scenarios: List[Dict] = Field(..., description="List of scenarios with name and changes")

class ForecastingAnalysisRequest(BaseModel):
    user_profile: Dict
    analysis_type: str = Field(..., pattern="^(comprehensive|quick|targeted)$")
    focus_areas: Optional[List[str]] = Field(default=None, description="Specific areas to focus on")

# ==================== AUTHENTICATION FUNCTIONS ====================

def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify a password against its hash"""
    return pwd_context.verify(plain_password, hashed_password)

def get_password_hash(password: str) -> str:
    """Hash a password"""
    return pwd_context.hash(password)

async def get_user_by_email(email: str) -> Optional[Dict]:
    """Get user by email from database or memory"""
    if DATABASE_AVAILABLE:
        try:
            user = await db.users.find_one({"email": email}, {"_id": 0})
            if user:
                return user
        except Exception:
            pass
    
    return users_db.get(email)

async def get_user_by_id(user_id: str) -> Optional[Dict]:
    """Get user by ID from database or memory"""
    if DATABASE_AVAILABLE:
        try:
            user = await db.users.find_one({"id": user_id}, {"_id": 0})
            return user
        except Exception:
            pass
    
    for user in users_db.values():
        if user["id"] == user_id:
            return user
    return None

async def create_user(user_data: dict) -> Dict:
    """Create a new user"""
    if DATABASE_AVAILABLE:
        try:
            doc = user_data.copy()
            doc['created_at'] = doc['created_at'].isoformat() if isinstance(doc['created_at'], datetime) else doc['created_at']
            await db.users.insert_one(doc)
            return user_data
        except Exception:
            pass
    
    users_db[user_data["email"]] = user_data
    return user_data

async def update_user(email: str, updates: dict) -> bool:
    """Update user data"""
    if DATABASE_AVAILABLE:
        try:
            result = await db.users.update_one({"email": email}, {"$set": updates})
            return result.modified_count > 0
        except Exception:
            pass
    
    if email in users_db:
        users_db[email].update(updates)
        return True
    return False

def create_access_token(data: dict, expires_delta: Optional[timedelta] = None):
    """Create JWT access token"""
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    to_encode.update({"exp": expire, "type": "access"})
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt

def create_refresh_token(data: dict) -> str:
    """Create JWT refresh token"""
    to_encode = data.copy()
    expire = datetime.utcnow() + timedelta(days=REFRESH_TOKEN_EXPIRE_DAYS)
    to_encode.update({"exp": expire, "type": "refresh"})
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt

async def authenticate_user(email: str, password: str, request: Request) -> Optional[Dict]:
    """Authenticate user with enhanced security"""
    user = await get_user_by_email(email)
    if not user:
        return None
    
    # Check if account is locked
    locked_until = user.get("locked_until")
    if locked_until:
        # Ensure both datetimes are timezone-aware for comparison
        current_time = datetime.now(timezone.utc)
        if isinstance(locked_until, datetime):
            # If locked_until is timezone-naive, make it timezone-aware
            if locked_until.tzinfo is None:
                locked_until = locked_until.replace(tzinfo=timezone.utc)
            
            if current_time < locked_until:
                raise HTTPException(
                    status_code=status.HTTP_423_LOCKED,
                    detail="Account is temporarily locked due to multiple failed login attempts"
                )
    
    # Check if account is active
    if not user.get("is_active", True):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Account is deactivated"
        )
    
    # Verify password
    if not verify_password(password, user["hashed_password"]):
        # Increment login attempts
        attempts = user.get("login_attempts", 0) + 1
        updates = {"login_attempts": attempts}
        
        # Lock account after 5 failed attempts
        if attempts >= 5:
            updates["locked_until"] = datetime.now(timezone.utc) + timedelta(minutes=30)
        
        await update_user(email, updates)
        return None
    
    # Reset login attempts on successful login
    await update_user(email, {
        "login_attempts": 0,
        "locked_until": None,
        "last_login": datetime.now(timezone.utc)
    })
    
    return user

async def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)):
    """Get current user from JWT token with enhanced validation"""
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    
    try:
        payload = jwt.decode(credentials.credentials, SECRET_KEY, algorithms=[ALGORITHM])
        email: str = payload.get("sub")
        token_type: str = payload.get("type")
        
        if email is None or token_type != "access":
            raise credentials_exception
            
    except jwt.ExpiredSignatureError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token has expired",
            headers={"WWW-Authenticate": "Bearer"},
        )
    except jwt.PyJWTError:
        raise credentials_exception
    
    user = await get_user_by_email(email)
    if user is None:
        raise credentials_exception
    
    # Check if user is still active
    if not user.get("is_active", True):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User account is deactivated"
        )
    
    return user

async def get_admin_user(current_user: dict = Depends(get_current_user)):
    """Get current user and verify admin privileges"""
    if not current_user.get("is_admin", False):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin privileges required"
        )
    return current_user

# ==================== FORECASTING ENDPOINTS ====================

def enhance_user_profile(user_profile: Dict) -> Dict:
    """Add robust defaults to user profile for AI models"""
    profile = user_profile.copy()
    
    # Financial growth & trends
    profile.setdefault('income_growth_rate', 0.08)      # 8% annual increase
    profile.setdefault('expense_trend', 0.05)           # 5% annual increase 
    profile.setdefault('emi_reduction_timeline', 0)     # No planned payoff
    profile.setdefault('credit_score_trend', 2)         # +2 points/month default
    
    # Market & Stability
    profile.setdefault('market_rate_trend', -0.1)       # Rates slightly decreasing
    profile.setdefault('seasonal_factor', 0)            # No seasonal impact
    profile.setdefault('employment_stability', 2)       # Moderate stability
    
    # Core fields safety
    profile.setdefault('existing_emis', 0)
    profile.setdefault('monthly_expenses', profile.get('monthly_income', 0) * 0.5)
    
    return profile

@api_router.post("/ai/eligibility-forecast")
async def get_eligibility_forecast(
    request: EligibilityForecastRequest,
    current_user: Dict = Depends(get_current_user)
):
    """Generate eligibility forecasts"""
    if not AI_MODELS_AVAILABLE:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="AI forecast models not available"
        )
    
    try:
        user_profile = enhance_user_profile(request.user_profile)
        
        # Convert enums
        loan_types = None
        if request.loan_types:
            loan_types = [LoanType(lt) for lt in request.loan_types]
            
        horizons = None
        if request.horizons:
            horizons = [ForecastHorizon(h) for h in request.horizons]
            
        forecasts = eligibility_forecaster.predict_eligibility_forecast(
            user_profile, loan_types, horizons
        )
        
        # Serialize response
        return {
            "success": True,
            "forecasts": [
                {
                    "loan_type": f.loan_type.value,
                    "horizon_months": f.horizon_months,
                    "eligibility_probability": f.eligibility_probability,
                    "eligibility_status": f.eligibility_status.value,
                    "max_loan_amount": f.max_loan_amount,
                    "estimated_interest_rate": f.estimated_interest_rate,
                    "confidence_score": f.confidence_score,
                    "key_factors": f.key_factors,
                    "improvement_potential": f.improvement_potential
                }
                for f in forecasts
            ]
        }
    except Exception as e:
        logger.error(f"Error in eligibility forecast: {e}")
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))

@api_router.post("/ai/optimal-timing")
async def get_optimal_timing(
    request: OptimalTimingRequest,
    current_user: Dict = Depends(get_current_user)
):
    """Get optimal timing recommendations"""
    if not AI_MODELS_AVAILABLE:
        raise HTTPException(status_code=503, detail="AI models unavailable")
        
    try:
        user_profile = enhance_user_profile(request.user_profile)
        
        loan_types = None
        if request.loan_types:
            loan_types = [LoanType(lt) for lt in request.loan_types]
            
        timings = eligibility_forecaster.find_optimal_timing(
            user_profile, loan_types
        )
        
        return {
            "success": True,
            "optimal_timings": [
                {
                    "loan_type": t.loan_type.value,
                    "optimal_month": t.optimal_month,
                    "optimal_date": t.optimal_date.isoformat(),
                    "probability_improvement": t.probability_improvement,
                    "reasons": t.reasons,
                    "expected_benefits": t.expected_benefits
                }
                for t in timings
            ]
        }
    except Exception as e:
        logger.error(f"Error in optimal timing: {e}")
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))

@api_router.post("/ai/improvement-paths")
async def get_improvement_paths(
    request: ImprovementPathRequest,
    current_user: Dict = Depends(get_current_user)
):
    """Generate improvement paths"""
    if not AI_MODELS_AVAILABLE:
        raise HTTPException(status_code=503, detail="AI models unavailable")
        
    try:
        user_profile = enhance_user_profile(request.user_profile)
        
        paths = eligibility_forecaster.generate_improvement_paths(
            user_profile,
            LoanType(request.target_loan_type),
            request.target_horizon
        )
        
        return {
            "success": True,
            "improvement_paths": [
                {
                    "factor": p.factor,
                    "current_value": p.current_value,
                    "target_value": p.target_value,
                    "timeline_months": p.timeline_months,
                    "impact_on_eligibility": p.impact_on_eligibility,
                    "action_items": p.action_items
                }
                for p in paths
            ]
        }
    except Exception as e:
        logger.error(f"Error generating improvement paths: {e}")
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))

@api_router.post("/ai/what-if-scenarios")
async def analyze_what_if_scenarios(
    request: WhatIfScenarioRequest,
    current_user: Dict = Depends(get_current_user)
):
    """Analyze what-if scenarios"""
    if not AI_MODELS_AVAILABLE:
        raise HTTPException(status_code=503, detail="AI models unavailable")
        
    try:
        user_profile = enhance_user_profile(request.user_profile)
        
        results = eligibility_forecaster.analyze_what_if_scenarios(
            user_profile, request.scenarios
        )
        
        return {
            "success": True,
            "scenarios": [
                {
                    "scenario_name": s.scenario_name,
                    "changes": s.changes,
                    "improvement_summary": s.improvement_summary,
                    "forecasts": [
                        {
                            "loan_type": f.loan_type.value,
                            "horizon_months": f.horizon_months,
                            "eligibility_probability": f.eligibility_probability,
                            "eligibility_status": f.eligibility_status.value,
                            "max_loan_amount": f.max_loan_amount
                        }
                        for f in s.forecasts
                    ]
                }
                for s in results
            ]
        }
    except Exception as e:
        logger.error(f"Error analyzing scenarios: {e}")
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))

# ==================== HELPER FUNCTIONS ====================

def calculate_emi(principal: float, annual_rate: float, tenure_months: int) -> dict:
    """Calculate EMI with validation"""
    if principal <= 0 or annual_rate < 0 or tenure_months <= 0:
        raise ValueError("Invalid input parameters for EMI calculation")
    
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

# ==================== AUTHENTICATION ROUTES ====================

@api_router.post("/auth/signup", response_model=Token)
async def signup(user_data: UserSignup, request: Request):
    """Register a new user with comprehensive validation"""
    # Check if user already exists
    existing_user = await get_user_by_email(user_data.email)
    if existing_user:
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
        "is_verified": False,  # Email verification required
        "created_at": datetime.now(timezone.utc),
        "last_login": None,
        "login_attempts": 0,
        "locked_until": None
    }
    
    # Store user
    await create_user(new_user)
    
    # Create tokens
    access_token_expires = timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = create_access_token(
        data={"sub": user_data.email}, expires_delta=access_token_expires
    )
    refresh_token = create_refresh_token(data={"sub": user_data.email})
    
    # Store refresh token
    refresh_tokens[refresh_token] = {
        "user_email": user_data.email,
        "created_at": datetime.utcnow(),
        "expires_at": datetime.utcnow() + timedelta(days=REFRESH_TOKEN_EXPIRE_DAYS)
    }
    
    # Return user info (without password)
    user_info = {
        "id": new_user["id"],
        "email": new_user["email"],
        "full_name": new_user["full_name"],
        "is_active": new_user["is_active"],
        "is_verified": new_user["is_verified"],
        "created_at": new_user["created_at"]
    }
    
    return {
        "access_token": access_token,
        "refresh_token": refresh_token,
        "token_type": "bearer",
        "expires_in": ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        "user": user_info
    }

@api_router.post("/auth/login", response_model=Token)
async def login(user_credentials: UserLogin, request: Request):
    """Login user with enhanced security"""
    user = await authenticate_user(user_credentials.email, user_credentials.password, request)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    # Create tokens
    token_expires = timedelta(days=7) if user_credentials.remember_me else timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = create_access_token(
        data={"sub": user["email"]}, expires_delta=token_expires
    )
    refresh_token = create_refresh_token(data={"sub": user["email"]})
    
    # Store refresh token
    refresh_tokens[refresh_token] = {
        "user_email": user["email"],
        "created_at": datetime.utcnow(),
        "expires_at": datetime.utcnow() + timedelta(days=REFRESH_TOKEN_EXPIRE_DAYS)
    }
    
    # Return user info (without password)
    user_info = {
        "id": user["id"],
        "email": user["email"],
        "full_name": user["full_name"],
        "is_active": user["is_active"],
        "is_verified": user.get("is_verified", False),
        "is_admin": user.get("is_admin", False),  # Include admin flag
        "created_at": user["created_at"],
        "last_login": user.get("last_login")
    }
    
    expires_in = (7 * 24 * 60 * 60) if user_credentials.remember_me else (ACCESS_TOKEN_EXPIRE_MINUTES * 60)
    
    return {
        "access_token": access_token,
        "refresh_token": refresh_token,
        "token_type": "bearer",
        "expires_in": expires_in,
        "user": user_info
    }

@api_router.post("/auth/refresh", response_model=Token)
async def refresh_access_token(token_request: RefreshTokenRequest):
    """Refresh access token using refresh token"""
    refresh_token = token_request.refresh_token
    
    # Check if refresh token exists and is valid
    if refresh_token not in refresh_tokens:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid refresh token"
        )
    
    token_data = refresh_tokens[refresh_token]
    
    # Check if refresh token has expired
    if datetime.utcnow() > token_data["expires_at"]:
        del refresh_tokens[refresh_token]
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Refresh token has expired"
        )
    
    try:
        payload = jwt.decode(refresh_token, SECRET_KEY, algorithms=[ALGORITHM])
        email: str = payload.get("sub")
        token_type: str = payload.get("type")
        
        if email is None or token_type != "refresh":
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid refresh token"
            )
            
    except jwt.PyJWTError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid refresh token"
        )
    
    # Get user
    user = await get_user_by_email(email)
    if not user or not user.get("is_active", True):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found or inactive"
        )
    
    # Create new access token
    access_token_expires = timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = create_access_token(
        data={"sub": email}, expires_delta=access_token_expires
    )
    
    user_info = {
        "id": user["id"],
        "email": user["email"],
        "full_name": user["full_name"],
        "is_active": user["is_active"],
        "is_verified": user.get("is_verified", False),
        "created_at": user["created_at"],
        "last_login": user.get("last_login")
    }
    
    return {
        "access_token": access_token,
        "refresh_token": refresh_token,  # Keep the same refresh token
        "token_type": "bearer",
        "expires_in": ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        "user": user_info
    }

# ==================== FIREBASE AUTH ENDPOINT ====================

class FirebaseTokenRequest(BaseModel):
    id_token: str
    recaptcha_token: Optional[str] = None

@api_router.post("/auth/firebase-verify", response_model=Token)
async def firebase_verify(request: FirebaseTokenRequest):
    """
    Verify a Firebase ID token and return a CredWise JWT.
    Supports both email/password and Google Sign-In via Firebase.
    """
    from services.firebase_auth import verify_firebase_token, get_or_create_firebase_user
    from services.recaptcha import verify_recaptcha

    # Verify reCAPTCHA token if provided
    if request.recaptcha_token:
        recap = verify_recaptcha(request.recaptcha_token, action="login")
        if not recap.get("success") and not recap.get("fail_open"):
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Bot activity detected. Please try again."
            )

    decoded = verify_firebase_token(request.id_token)
    if not decoded:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired Firebase token"
        )

    firebase_user = get_or_create_firebase_user(decoded)
    email = firebase_user["email"]

    if not email:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Firebase token missing email"
        )

    # Get or create user in CredWise DB
    user = await get_user_by_email(email)
    if not user:
        # Auto-create user from Firebase profile
        user_id = str(uuid.uuid4())
        user = {
            "id": user_id,
            "email": email,
            "full_name": firebase_user["full_name"],
            "hashed_password": "",  # No password — Firebase manages auth
            "is_active": True,
            "is_verified": firebase_user["is_verified"],
            "is_admin": False,
            "firebase_uid": firebase_user["firebase_uid"],
            "provider": firebase_user["provider"],
            "picture": firebase_user.get("picture", ""),
            "created_at": datetime.now(timezone.utc),
            "last_login": datetime.now(timezone.utc),
            "login_attempts": 0,
            "locked_until": None,
        }
        await create_user(user)
        logger.info(f"New user created via Firebase: {email}")
    else:
        # Update last login and firebase uid
        await update_user(email, {
            "last_login": datetime.now(timezone.utc),
            "firebase_uid": firebase_user["firebase_uid"],
            "provider": firebase_user["provider"],
        })

    # Issue CredWise JWT (same as regular login)
    access_token = create_access_token(data={"sub": email})
    refresh_token_val = create_refresh_token(data={"sub": email})
    refresh_tokens[refresh_token_val] = email

    return {
        "access_token": access_token,
        "refresh_token": refresh_token_val,
        "token_type": "bearer",
        "expires_in": ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        "user": {
            "id": user["id"],
            "email": user["email"],
            "full_name": user["full_name"],
            "is_active": user["is_active"],
            "is_verified": user.get("is_verified", False),
            "is_admin": user.get("is_admin", False),
        }
    }


@api_router.get("/auth/me", response_model=User)
async def get_current_user_info(current_user: dict = Depends(get_current_user)):
    """Get current user information"""
    return User(
        id=current_user["id"],
        email=current_user["email"],
        full_name=current_user["full_name"],
        is_active=current_user["is_active"],
        is_verified=current_user.get("is_verified", False),
        is_admin=current_user.get("is_admin", False),  # Include admin flag
        created_at=current_user["created_at"],
        last_login=current_user.get("last_login")
    )

@api_router.post("/auth/change-password")
async def change_password(password_data: ChangePassword, current_user: dict = Depends(get_current_user)):
    """Change user password"""
    # Verify current password
    if not verify_password(password_data.current_password, current_user["hashed_password"]):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Current password is incorrect"
        )
    
    # Hash new password
    new_hashed_password = get_password_hash(password_data.new_password)
    
    # Update password
    await update_user(current_user["email"], {"hashed_password": new_hashed_password})
    
    return {"message": "Password changed successfully"}

@api_router.post("/auth/logout")
async def logout(token_request: RefreshTokenRequest):
    """Logout user by invalidating refresh token"""
    refresh_token = token_request.refresh_token
    
    # Remove refresh token
    if refresh_token in refresh_tokens:
        del refresh_tokens[refresh_token]
    
    return {"message": "Successfully logged out"}

@api_router.get("/auth/validate-email/{email}")
async def validate_email_endpoint(email: str):
    """Validate email format and availability"""
    # Validate format
    validation = EmailValidator.validate_email(email)
    if not validation['is_valid']:
        return {
            "valid": False,
            "available": False,
            "errors": validation['errors']
        }
    
    # Check availability
    existing_user = await get_user_by_email(email.lower())
    available = existing_user is None
    
    return {
        "valid": True,
        "available": available,
        "errors": [] if available else ["Email is already registered"]
    }

@api_router.post("/auth/validate-password")
async def validate_password_endpoint(password: dict):
    """Validate password strength"""
    validation = PasswordValidator.validate_password(password.get("password", ""))
    return validation

# Simple test route to verify router is working
@api_router.get("/debug-test")
async def debug_test():
    """Debug test route"""
    return {"message": "Debug test working!", "timestamp": datetime.now(timezone.utc).isoformat()}

# User Profile Management Routes
@api_router.post("/user/profile", response_model=dict)
async def create_user_profile(profile_data: UserProfileCreate, current_user: dict = Depends(get_current_user)):
    """Create user profile with AI-generated credit score"""
    try:
        # Create profile with user_id
        profile_dict = profile_data.model_dump()
        profile_dict['user_id'] = current_user['id']
        profile_dict['email'] = current_user['email']  # Always use authenticated user's email
        profile_dict['id'] = f"profile-{current_user['id']}-{int(time.time())}"
        profile_dict['created_at'] = datetime.now(timezone.utc).isoformat()
        profile_dict['updated_at'] = datetime.now(timezone.utc).isoformat()
        
        # Generate AI-based credit score
        if AI_MODELS_AVAILABLE:
            try:
                from ai_models.credit_scoring_model import credit_model
                
                # Prepare data for credit scoring
                credit_data = {
                    'monthly_income': profile_dict.get('monthly_income', 50000),
                    'monthly_expenses': profile_dict.get('monthly_expenses', 25000),
                    'existing_emis': profile_dict.get('existing_emis', 0),
                    'age': profile_dict.get('age', 30),
                    # Use user-provided values if available, otherwise derive sensible defaults
                    'employment_stability': profile_dict.get('employment_stability') or (3 if profile_dict.get('employment_type') == 'salaried' else 2),
                    'credit_history_length': profile_dict.get('credit_history_length') or max(1, (profile_dict.get('age', 30) - 18) // 2),
                    'payment_history_score': profile_dict.get('payment_history_score') or 75,
                    'credit_utilization_ratio': profile_dict.get('credit_utilization_ratio') or 30,
                    'debt_to_income_ratio': (profile_dict.get('existing_emis', 0) / max(profile_dict.get('monthly_income', 50000), 1)) * 100,
                    'loan_amount_ratio': 50
                }
                
                # Get AI prediction
                prediction = credit_model.predict_credit_score(credit_data)
                ai_credit_score = int(prediction.get('predicted_score', 650))
                
                # Ensure score is within valid range
                profile_dict['credit_score'] = max(300, min(850, ai_credit_score))  # Minimum 500 instead of 300
                
                logger.info(f"AI-generated credit score: {profile_dict['credit_score']} for user {current_user['id']}")
                
            except Exception as e:
                logger.warning(f"AI credit scoring failed, using default: {e}")
                # Fallback to improved rule-based scoring
                monthly_income = profile_dict.get('monthly_income', 50000)
                existing_emis = profile_dict.get('existing_emis', 0)
                age = profile_dict.get('age', 30)
                
                # Ensure we have valid values
                if monthly_income <= 0:
                    monthly_income = 50000  # Default to reasonable income
                if existing_emis < 0:
                    existing_emis = 0
                    
                # Income score: 0-100 based on income level
                # More generous scoring for lower incomes
                if monthly_income >= 100000:
                    income_score = 100
                elif monthly_income >= 75000:
                    income_score = 85
                elif monthly_income >= 50000:
                    income_score = 70
                elif monthly_income >= 30000:
                    income_score = 55
                elif monthly_income >= 20000:
                    income_score = 40
                else:
                    income_score = 25  # Minimum reasonable score
                
                # Age bonus: 0-25 points for age stability
                age_bonus = min(25, max(0, age - 21)) if age >= 21 else 0
                
                # Debt penalty: based on debt-to-income ratio
                debt_ratio = (existing_emis / monthly_income) * 100 if monthly_income > 0 else 0
                if debt_ratio <= 20:
                    debt_penalty = 0
                elif debt_ratio <= 40:
                    debt_penalty = (debt_ratio - 20) * 1.5  # Gradual penalty
                else:
                    debt_penalty = 30 + (debt_ratio - 40) * 2  # Higher penalty for high debt
                
                # Base score calculation with better range
                base_score = 550  # Higher base score
                calculated_score = base_score + income_score + age_bonus - debt_penalty
                
                # Ensure minimum reasonable score for new users
                profile_dict['credit_score'] = max(300, min(850, int(calculated_score)))  # Minimum 500 instead of 300
        else:
            # Simple rule-based credit score calculation with improved logic
            monthly_income = profile_dict.get('monthly_income', 50000)
            existing_emis = profile_dict.get('existing_emis', 0)
            age = profile_dict.get('age', 30)
            
            # Ensure we have valid values
            if monthly_income <= 0:
                monthly_income = 50000  # Default to reasonable income
            if existing_emis < 0:
                existing_emis = 0
                
            # Income score: 0-100 based on income level
            # More generous scoring for lower incomes
            if monthly_income >= 100000:
                income_score = 100
            elif monthly_income >= 75000:
                income_score = 85
            elif monthly_income >= 50000:
                income_score = 70
            elif monthly_income >= 30000:
                income_score = 55
            elif monthly_income >= 20000:
                income_score = 40
            else:
                income_score = 25  # Minimum reasonable score
            
            # Age bonus: 0-25 points for age stability
            age_bonus = min(25, max(0, age - 21)) if age >= 21 else 0
            
            # Debt penalty: based on debt-to-income ratio
            debt_ratio = (existing_emis / monthly_income) * 100 if monthly_income > 0 else 0
            if debt_ratio <= 20:
                debt_penalty = 0
            elif debt_ratio <= 40:
                debt_penalty = (debt_ratio - 20) * 1.5  # Gradual penalty
            else:
                debt_penalty = 30 + (debt_ratio - 40) * 2  # Higher penalty for high debt
            
            # Base score calculation with better range
            base_score = 550  # Higher base score
            calculated_score = base_score + income_score + age_bonus - debt_penalty
            
            # Ensure minimum reasonable score for new users
            final_score = max(300, min(850, int(calculated_score)))  # Minimum 500 instead of 300
            profile_dict['credit_score'] = final_score
        
        # Store in persistent storage (database or file-based fallback)
        if DATABASE_AVAILABLE:
            try:
                # Store in database - use upsert to allow updates
                await db.user_profiles.update_one(
                    {"user_id": current_user['id']},  # Filter by user_id
                    {"$set": profile_dict},  # Update with new data
                    upsert=True  # Create if doesn't exist
                )
                logger.info(f"Profile stored/updated in database for user {current_user['id']}")
            except Exception as e:
                logger.warning(f"Database storage failed, using file fallback: {e}")
                # Fallback to file storage
                import json
                profiles_file = ROOT_DIR / 'user_profiles.json'
                try:
                    if profiles_file.exists():
                        with open(profiles_file, 'r') as f:
                            profiles_data = json.load(f)
                    else:
                        profiles_data = {}
                    
                    profiles_data[current_user['id']] = profile_dict
                    
                    with open(profiles_file, 'w') as f:
                        json.dump(profiles_data, f, indent=2, default=str)
                    logger.info(f"Profile stored in file for user {current_user['id']}")
                except Exception as file_error:
                    logger.error(f"File storage also failed: {file_error}")
        else:
            # Use file-based storage as fallback
            import json
            profiles_file = ROOT_DIR / 'user_profiles.json'
            try:
                if profiles_file.exists():
                    with open(profiles_file, 'r') as f:
                        profiles_data = json.load(f)
                else:
                    profiles_data = {}
                
                profiles_data[current_user['id']] = profile_dict
                
                with open(profiles_file, 'w') as f:
                    json.dump(profiles_data, f, indent=2, default=str)
                logger.info(f"Profile stored in file for user {current_user['id']}")
            except Exception as e:
                logger.error(f"File storage failed: {e}")
        
        # Also store credit score history
        current_date = datetime.now(timezone.utc)
        credit_entry = {
            'id': str(uuid.uuid4()),
            'user_id': current_user['id'],
            'score': profile_dict['credit_score'],
            'month': current_date.strftime("%b"),  # Add month field
            'date': current_date.isoformat(),
            'factors': {
                'income_level': 'good' if profile_dict.get('monthly_income', 0) > 50000 else 'moderate',
                'debt_burden': 'low' if (profile_dict.get('existing_emis', 0) / profile_dict.get('monthly_income', 1)) < 0.3 else 'moderate',
                'employment_type': profile_dict.get('employment_type', 'salaried')
            }
        }
        
        if DATABASE_AVAILABLE:
            try:
                await db.credit_scores.insert_one(credit_entry)
            except Exception:
                # Fallback to file storage
                import json
                scores_file = ROOT_DIR / 'credit_scores.json'
                try:
                    if scores_file.exists():
                        with open(scores_file, 'r') as f:
                            scores_data = json.load(f)
                    else:
                        scores_data = {}
                    
                    if current_user['id'] not in scores_data:
                        scores_data[current_user['id']] = []
                    scores_data[current_user['id']].append(credit_entry)
                    
                    with open(scores_file, 'w') as f:
                        json.dump(scores_data, f, indent=2, default=str)
                except Exception as e:
                    logger.error(f"Credit score file storage failed: {e}")
        else:
            # File-based storage for credit scores
            import json
            scores_file = ROOT_DIR / 'credit_scores.json'
            try:
                if scores_file.exists():
                    with open(scores_file, 'r') as f:
                        scores_data = json.load(f)
                else:
                    scores_data = {}
                
                if current_user['id'] not in scores_data:
                    scores_data[current_user['id']] = []
                scores_data[current_user['id']].append(credit_entry)
                
                with open(scores_file, 'w') as f:
                    json.dump(scores_data, f, indent=2, default=str)
            except Exception as e:
                logger.error(f"Credit score file storage failed: {e}")
        
        # Remove MongoDB ObjectId before returning
        return_dict = profile_dict.copy()
        if '_id' in return_dict:
            del return_dict['_id']
        
        return {
            "message": "Profile created successfully with AI-generated credit score",
            "data": return_dict
        }
    except Exception as e:
        logger.error(f"Error creating profile: {e}")
        raise HTTPException(status_code=500, detail="Failed to create profile")

@api_router.put("/user/profile/{profile_id}", response_model=dict)
async def update_user_profile(profile_id: str, profile_data: UserProfileCreate, current_user: dict = Depends(get_current_user)):
    """Update existing user profile"""
    try:
        # Create updated profile dict
        profile_dict = profile_data.model_dump()
        profile_dict['user_id'] = current_user['id']
        profile_dict['email'] = current_user['email']
        profile_dict['id'] = profile_id
        profile_dict['updated_at'] = datetime.now(timezone.utc).isoformat()
        
        # Recalculate credit score based on updated data
        if AI_MODELS_AVAILABLE:
            try:
                from ai_models.credit_scoring_model import credit_model
                
                credit_data = {
                    'monthly_income': profile_dict.get('monthly_income', 50000),
                    'monthly_expenses': profile_dict.get('monthly_expenses', 25000),
                    'existing_emis': profile_dict.get('existing_emis', 0),
                    'age': profile_dict.get('age', 30),
                    'employment_stability': profile_dict.get('employment_stability') or (3 if profile_dict.get('employment_type') == 'salaried' else 2),
                    'credit_history_length': profile_dict.get('credit_history_length') or max(1, (profile_dict.get('age', 30) - 18) // 2),
                    'payment_history_score': profile_dict.get('payment_history_score') or 75,
                    'credit_utilization_ratio': profile_dict.get('credit_utilization_ratio') or 30,
                    'debt_to_income_ratio': (profile_dict.get('existing_emis', 0) / max(profile_dict.get('monthly_income', 50000), 1)) * 100,
                    'loan_amount_ratio': 50
                }
                
                prediction = credit_model.predict_credit_score(credit_data)
                ai_credit_score = int(prediction.get('predicted_score', 650))
                profile_dict['credit_score'] = max(300, min(850, ai_credit_score))  # Minimum 500 instead of 300
                logger.info(f"AI-generated credit score for update: {profile_dict['credit_score']} for user {current_user['id']}")
                
            except Exception as e:
                logger.warning(f"AI credit scoring failed during update: {e}")
                # Improved rule-based scoring for profile updates
                monthly_income = profile_dict.get('monthly_income', 50000)
                existing_emis = profile_dict.get('existing_emis', 0)
                age = profile_dict.get('age', 30)
                
                # Ensure we have valid values
                if monthly_income <= 0:
                    monthly_income = 50000  # Default to reasonable income
                if existing_emis < 0:
                    existing_emis = 0
                    
                # Income score: 0-100 based on income level
                # More generous scoring for lower incomes
                if monthly_income >= 100000:
                    income_score = 100
                elif monthly_income >= 75000:
                    income_score = 85
                elif monthly_income >= 50000:
                    income_score = 70
                elif monthly_income >= 30000:
                    income_score = 55
                elif monthly_income >= 20000:
                    income_score = 40
                else:
                    income_score = 25  # Minimum reasonable score
                
                # Age bonus: 0-25 points for age stability
                age_bonus = min(25, max(0, age - 21)) if age >= 21 else 0
                
                # Debt penalty: based on debt-to-income ratio
                debt_ratio = (existing_emis / monthly_income) * 100 if monthly_income > 0 else 0
                if debt_ratio <= 20:
                    debt_penalty = 0
                elif debt_ratio <= 40:
                    debt_penalty = (debt_ratio - 20) * 1.5  # Gradual penalty
                else:
                    debt_penalty = 30 + (debt_ratio - 40) * 2  # Higher penalty for high debt
                
                # Base score calculation with better range
                base_score = 550  # Higher base score
                calculated_score = base_score + income_score + age_bonus - debt_penalty
                
                # Ensure minimum reasonable score for updates
                profile_dict['credit_score'] = max(300, min(850, int(calculated_score)))  # Minimum 500 instead of 300
        else:
            # Improved rule-based credit score for profile updates
            monthly_income = profile_dict.get('monthly_income', 50000)
            existing_emis = profile_dict.get('existing_emis', 0)
            age = profile_dict.get('age', 30)
            
            # Ensure we have valid values
            if monthly_income <= 0:
                monthly_income = 50000  # Default to reasonable income
            if existing_emis < 0:
                existing_emis = 0
                
            # Income score: 0-100 based on income level
            # More generous scoring for lower incomes
            if monthly_income >= 100000:
                income_score = 100
            elif monthly_income >= 75000:
                income_score = 85
            elif monthly_income >= 50000:
                income_score = 70
            elif monthly_income >= 30000:
                income_score = 55
            elif monthly_income >= 20000:
                income_score = 40
            else:
                income_score = 25  # Minimum reasonable score
            
            # Age bonus: 0-25 points for age stability
            age_bonus = min(25, max(0, age - 21)) if age >= 21 else 0
            
            # Debt penalty: based on debt-to-income ratio
            debt_ratio = (existing_emis / monthly_income) * 100 if monthly_income > 0 else 0
            if debt_ratio <= 20:
                debt_penalty = 0
            elif debt_ratio <= 40:
                debt_penalty = (debt_ratio - 20) * 1.5  # Gradual penalty
            else:
                debt_penalty = 30 + (debt_ratio - 40) * 2  # Higher penalty for high debt
            
            # Base score calculation with better range
            base_score = 550  # Higher base score
            calculated_score = base_score + income_score + age_bonus - debt_penalty
            
            # Ensure minimum reasonable score for updates
            profile_dict['credit_score'] = max(300, min(850, int(calculated_score)))  # Minimum 500 instead of 300
        
        # Update in database
        if DATABASE_AVAILABLE:
            try:
                result = await db.user_profiles.update_one(
                    {"user_id": current_user['id']},
                    {"$set": profile_dict},
                    upsert=True
                )
                logger.info(f"Profile updated in database for user {current_user['id']}, matched: {result.matched_count}, modified: {result.modified_count}")
            except Exception as e:
                logger.warning(f"Database update failed, using file fallback: {e}")
                # Fallback to file storage
                import json
                profiles_file = ROOT_DIR / 'user_profiles.json'
                try:
                    if profiles_file.exists():
                        with open(profiles_file, 'r') as f:
                            profiles_data = json.load(f)
                    else:
                        profiles_data = {}
                    
                    profiles_data[current_user['id']] = profile_dict
                    
                    with open(profiles_file, 'w') as f:
                        json.dump(profiles_data, f, indent=2, default=str)
                    logger.info(f"Profile updated in file for user {current_user['id']}")
                except Exception as file_error:
                    logger.error(f"File storage also failed: {file_error}")
        else:
            # Use file-based storage
            import json
            profiles_file = ROOT_DIR / 'user_profiles.json'
            try:
                if profiles_file.exists():
                    with open(profiles_file, 'r') as f:
                        profiles_data = json.load(f)
                else:
                    profiles_data = {}
                
                profiles_data[current_user['id']] = profile_dict
                
                with open(profiles_file, 'w') as f:
                    json.dump(profiles_data, f, indent=2, default=str)
                logger.info(f"Profile updated in file for user {current_user['id']}")
            except Exception as e:
                logger.error(f"File storage failed: {e}")
        
        return {
            "message": "Profile updated successfully",
            "data": profile_dict
        }
    except Exception as e:
        logger.error(f"Error updating profile: {e}")
        raise HTTPException(status_code=500, detail="Failed to update profile")

@api_router.get("/user/profiles", response_model=list)
async def get_user_profiles(current_user: dict = Depends(get_current_user)):
    """Get all profiles for current user"""
    try:
        profiles = []
        
        # Try database first
        if DATABASE_AVAILABLE:
            try:
                db_profiles = await db.user_profiles.find({"user_id": current_user['id']}, {"_id": 0}).to_list(length=None)
                if db_profiles:
                    profiles = db_profiles
                    logger.info(f"Loaded {len(profiles)} profiles from database for user {current_user['id']}")
            except Exception as e:
                logger.warning(f"Database read failed: {e}")
        
        # If no profiles from database, try file storage
        if not profiles:
            import json
            profiles_file = ROOT_DIR / 'user_profiles.json'
            try:
                if profiles_file.exists():
                    with open(profiles_file, 'r') as f:
                        profiles_data = json.load(f)
                    
                    if current_user['id'] in profiles_data:
                        profiles = [profiles_data[current_user['id']]]
                        logger.info(f"Loaded profile from file for user {current_user['id']}")
            except Exception as e:
                logger.warning(f"File read failed: {e}")
        
        # Filter out None values
        profiles = [p for p in profiles if p is not None]
        
        return profiles
    except Exception as e:
        logger.error(f"Error getting profiles: {e}")
        raise HTTPException(status_code=500, detail="Failed to get profiles")

@api_router.get("/credit/score/{user_id}", response_model=list)
async def get_credit_score(user_id: str, current_user: dict = Depends(get_current_user)):
    """Get credit score history for user"""
    # FEATURE DISABLED - Credit Score Tracker
    raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="This feature is currently disabled.")
    try:
        scores = []
        
        # Try database first
        if DATABASE_AVAILABLE:
            try:
                db_scores = await db.credit_scores.find({"user_id": current_user['id']}, {"_id": 0}).to_list(length=None)
                if db_scores:
                    scores = db_scores
                    logger.info(f"Loaded {len(scores)} credit scores from database for user {current_user['id']}")
            except Exception as e:
                logger.warning(f"Database read failed: {e}")
        
        # If no scores from database, try file storage
        if not scores:
            import json
            scores_file = ROOT_DIR / 'credit_scores.json'
            try:
                if scores_file.exists():
                    with open(scores_file, 'r') as f:
                        scores_data = json.load(f)
                    
                    if current_user['id'] in scores_data:
                        scores = scores_data[current_user['id']]
                        logger.info(f"Loaded credit scores from file for user {current_user['id']}")
            except Exception as e:
                logger.warning(f"File read failed: {e}")
        
        # If still no scores, return mock data
        if not scores:
            # Generate more realistic mock data with proper month names
            current_date = datetime.now(timezone.utc)
            mock_scores = []
            
            for i in range(6):
                # Calculate date for each month going backwards
                month_date = current_date - timedelta(days=(5-i) * 30)
                month_name = month_date.strftime("%b")  # Jan, Feb, Mar, etc.
                
                mock_scores.append({
                    "id": f"score-{i}",
                    "user_id": user_id,
                    "score": 650 + (i * 10),
                    "month": month_name,
                    "date": month_date.isoformat(),
                    "factors": {
                        "payment_history": "Good" if 650 + (i * 10) > 680 else "Fair",
                        "credit_utilization": "Low" if 650 + (i * 10) > 700 else "Medium",
                        "credit_age": "Moderate",
                        "account_mix": "Good",
                        "new_credit": "Low"
                    },
                    "timestamp": month_date.isoformat()
                })
            
            scores = mock_scores
        
        return scores
    except Exception as e:
        logger.error(f"Error getting credit score: {e}")
        raise HTTPException(status_code=500, detail="Failed to get credit score")

# ==================== AI ENDPOINTS ====================

@api_router.post("/ai/personalized-recommendations", response_model=dict)
async def get_personalized_recommendations(request_data: dict, current_user: dict = Depends(get_current_user)):
    """Get AI-powered personalized recommendations"""
    try:
        from ai_models.recommendation_engine import recommendation_engine
        
        # Extract user profile from request
        user_profile = request_data.get('user_profile', {})
        loan_request = request_data.get('loan_request')
        credit_analysis = request_data.get('credit_analysis')
        
        # Add some default values if missing
        if 'credit_score' not in user_profile:
            user_profile['credit_score'] = 720
        if 'debt_to_income_ratio' not in user_profile:
            existing_emis = user_profile.get('existing_emis', 0)
            monthly_income = user_profile.get('monthly_income', 50000)
            user_profile['debt_to_income_ratio'] = (existing_emis / monthly_income) * 100 if monthly_income > 0 else 0
        
        # Generate recommendations
        recommendations = recommendation_engine.get_personalized_recommendations(
            user_profile=user_profile,
            loan_request=loan_request,
            credit_analysis=credit_analysis
        )
        
        # Convert recommendations to serializable format
        serializable_recommendations = {
            'user_segments': recommendations['user_segments'],
            'total_recommendations': recommendations['total_recommendations'],
            'high_priority_count': recommendations['high_priority_count'],
            'recommendations': []
        }
        
        # Convert top recommendations to dict format
        for rec in recommendations['top_recommendations']:
            serializable_recommendations['recommendations'].append({
                'type': rec.type.value,
                'title': rec.title,
                'description': rec.description,
                'priority': rec.priority,
                'impact_score': rec.impact_score,
                'timeframe': rec.timeframe,
                'action_items': rec.action_items,
                'expected_outcome': rec.expected_outcome
            })
        
        return serializable_recommendations
        
    except Exception as e:
        logger.error(f"Error generating recommendations: {e}")
        # Return fallback recommendations
        return {
            'user_segments': ['general'],
            'total_recommendations': 3,
            'high_priority_count': 2,
            'recommendations': [
                {
                    'type': 'credit_improvement',
                    'title': 'Maintain Good Payment History',
                    'description': 'Continue making all payments on time to maintain your good credit score',
                    'priority': 4,
                    'impact_score': 0.8,
                    'timeframe': 'immediate',
                    'action_items': ['Set up automatic payments', 'Monitor due dates'],
                    'expected_outcome': 'Maintain or improve credit score'
                },
                {
                    'type': 'financial_planning',
                    'title': 'Build Emergency Fund',
                    'description': 'Having 6 months of expenses saved provides financial security',
                    'priority': 4,
                    'impact_score': 0.9,
                    'timeframe': 'short_term',
                    'action_items': ['Save 10% of income monthly', 'Keep in liquid account'],
                    'expected_outcome': 'Financial peace of mind'
                },
                {
                    'type': 'loan_optimization',
                    'title': 'Optimize EMI Structure',
                    'description': 'Your current EMI ratio is healthy, consider investment opportunities',
                    'priority': 3,
                    'impact_score': 0.6,
                    'timeframe': 'long_term',
                    'action_items': ['Start SIP investments', 'Review loan terms annually'],
                    'expected_outcome': 'Better financial growth'
                }
            ]
        }

@api_router.post("/ai/credit-analysis", response_model=dict)
async def get_credit_analysis(request_data: dict, current_user: dict = Depends(get_current_user)):
    """Get AI-powered credit analysis"""
    try:
        from ai_models.credit_scoring_model import credit_model
        
        user_profile = request_data.get('user_profile', {})
        
        # Get credit score from profile - use explicit value or default to 700
        credit_score = user_profile.get('credit_score')
        if credit_score is None or credit_score < 500:  # Updated minimum to 500
            credit_score = 700  # Sensible default
        
        logger.info(f"Credit analysis for user - credit_score: {credit_score}, profile: {user_profile.get('name', 'unknown')}")
        
        # Prepare data for credit analysis
        monthly_income = user_profile.get('monthly_income', 50000)
        existing_emis = user_profile.get('existing_emis', 0)
        monthly_expenses = user_profile.get('monthly_expenses', 25000)
        
        # Calculate debt-to-income ratio safely
        debt_to_income = (existing_emis / monthly_income * 100) if monthly_income > 0 else 0
        
        analysis_data = {
            'monthly_income': monthly_income,
            'monthly_expenses': monthly_expenses,
            'existing_emis': existing_emis,
            'age': user_profile.get('age', 30),
            'employment_stability': 3,
            'credit_history_length': 5,
            'payment_history_score': 85,
            'credit_utilization_ratio': 25,
            'debt_to_income_ratio': debt_to_income,
            'loan_amount_ratio': 100
        }
        
        # Get credit analysis
        if AI_MODELS_AVAILABLE:
            try:
                prediction = credit_model.predict_default_probability(analysis_data)
                ensemble_score = prediction.get('ensemble', 0.05)
            except Exception as e:
                logger.warning(f"AI model prediction failed: {e}")
                ensemble_score = 0.05
            
            risk_level = "Low" if ensemble_score < 0.1 else "Medium" if ensemble_score < 0.3 else "High"
            
            # Calculate predicted score - more conservative adjustment
            if risk_level == "High":
                score_adjustment = -30
            elif risk_level == "Medium":
                score_adjustment = -10
            else:
                score_adjustment = 15
            
            predicted_score = min(850, max(300, credit_score + score_adjustment))
        else:
            ensemble_score = 0.05
            risk_level = "Low"
            predicted_score = min(850, credit_score + 10)
        
        logger.info(f"Credit analysis result - risk: {risk_level}, predicted_score: {predicted_score}")
        
        return {
            'risk_score': ensemble_score,
            'risk_level': risk_level,
            'predicted_score': predicted_score,
            'credit_score': credit_score,
            'credit_factors': {
                'payment_history': 'Good',
                'credit_utilization': 'Low' if analysis_data['credit_utilization_ratio'] < 30 else 'Medium',
                'debt_to_income': 'Good' if debt_to_income < 30 else 'Fair' if debt_to_income < 50 else 'Poor',
                'employment_stability': 'Stable'
            },
            'recommendations': [
                'Maintain current payment patterns',
                'Keep credit utilization below 30%',
                'Monitor credit report regularly'
            ]
        }
        
    except Exception as e:
        logger.error(f"Error in credit analysis: {e}")
        # Fallback with sensible defaults
        credit_score = request_data.get('user_profile', {}).get('credit_score', 700)
        if credit_score is None or credit_score < 500:  # Updated minimum to 500
            credit_score = 700
        return {
            'risk_score': 0.05,
            'risk_level': 'Low',
            'predicted_score': credit_score,
            'credit_score': credit_score,
            'credit_factors': {
                'payment_history': 'Good',
                'credit_utilization': 'Low',
                'debt_to_income': 'Good',
                'employment_stability': 'Stable'
            },
            'recommendations': [
                'Continue maintaining good financial habits',
                'Regular monitoring of credit health'
            ]
        }

@api_router.post("/ai/loan-product-recommendations", response_model=dict)
async def get_loan_product_recommendations(request_data: dict, current_user: dict = Depends(get_current_user)):
    """Get AI-powered loan product recommendations"""
    try:
        from ai_models.recommendation_engine import recommendation_engine
        
        user_profile = request_data.get('user_profile', {})
        loan_purpose = request_data.get('loan_purpose', 'personal')
        
        # Get loan product recommendations
        products = recommendation_engine.get_loan_product_recommendations(user_profile, loan_purpose)
        
        return {
            'loan_purpose': loan_purpose,
            'recommended_products': products,
            'total_products': len(products)
        }
        
    except Exception as e:
        logger.error(f"Error getting loan recommendations: {e}")
        return {
            'loan_purpose': loan_purpose,
            'recommended_products': [
                {
                    'type': 'Personal Loan',
                    'interest_rate_range': '12% - 16%',
                    'max_amount': 1000000,
                    'tenure_range': '12 - 60 months',
                    'features': ['Quick approval', 'No collateral required'],
                    'eligibility_score': 0.8
                }
            ],
            'total_products': 1
        }

@api_router.get("/ai/market-intelligence", response_model=dict)
async def get_market_intelligence(current_user: dict = Depends(get_current_user)):
    """Get AI-powered market intelligence"""
    try:
        # Check cache first
        cache = get_cache_service()
        if cache:
            cached_data = await cache.get_market_data()
            if cached_data:
                cached_data['cached'] = True
                return cached_data
        
        from ai_models.market_intelligence import MarketIntelligenceEngine
        
        # This would typically fetch real market data
        result = {
            'market_trends': {
                'interest_rates': {
                    'personal_loans': {'current': 14.5, 'trend': 'stable', 'forecast': 'slight_increase'},
                    'home_loans': {'current': 8.8, 'trend': 'decreasing', 'forecast': 'stable'},
                    'education_loans': {'current': 10.2, 'trend': 'stable', 'forecast': 'stable'}
                },
                'credit_market': {
                    'approval_rates': 'improving',
                    'competition': 'high',
                    'new_products': ['digital_loans', 'instant_approval']
                }
            },
            'recommendations': [
                'Good time to apply for home loans due to decreasing rates',
                'Personal loan rates expected to increase slightly',
                'Digital loan products offering faster approval'
            ],
            'last_updated': datetime.now(timezone.utc).isoformat(),
            'cached': False
        }
        
        # Cache the result
        if cache:
            await cache.cache_market_data(result)
        
        return result
        
    except Exception as e:
        logger.error(f"Error getting market intelligence: {e}")
        return {
            'market_trends': {
                'interest_rates': {
                    'personal_loans': {'current': 14.5, 'trend': 'stable'},
                    'home_loans': {'current': 8.8, 'trend': 'stable'}
                }
            },
            'recommendations': ['Monitor market conditions regularly'],
            'last_updated': datetime.now(timezone.utc).isoformat()
        }

@api_router.post("/ai/fraud-detection", response_model=dict)
async def detect_fraud(request_data: dict, current_user: dict = Depends(get_current_user)):
    """AI-powered fraud detection for user applications"""
    try:
        if not AI_MODELS_AVAILABLE:
            return {
                'overall_risk_level': 'low',
                'risk_score': 0.1,
                'total_alerts': 0,
                'alerts_by_type': {},
                'high_risk_alerts': [],
                'all_alerts': [],
                'recommendations': ['Standard processing acceptable'],
                'requires_manual_review': False,
                'auto_approval_eligible': True
            }
        
        from ai_models.fraud_detection import fraud_detector
        
        user_data = request_data.get('user_data', {})
        application_metadata = request_data.get('application_metadata', {
            'ip_address': '127.0.0.1',
            'user_agent': 'Unknown',
            'timestamp': datetime.now().isoformat()
        })
        
        # Run comprehensive fraud check
        fraud_result = fraud_detector.comprehensive_fraud_check(user_data, application_metadata)
        
        # Convert FraudAlert objects to dictionaries for JSON serialization
        serializable_alerts = []
        for alert in fraud_result.get('all_alerts', []):
            serializable_alerts.append({
                'risk_level': alert.risk_level.value,
                'confidence': alert.confidence,
                'fraud_type': alert.fraud_type,
                'description': alert.description,
                'indicators': alert.indicators,
                'recommended_actions': alert.recommended_actions
            })
        
        high_risk_alerts = []
        for alert in fraud_result.get('high_risk_alerts', []):
            high_risk_alerts.append({
                'risk_level': alert.risk_level.value,
                'confidence': alert.confidence,
                'fraud_type': alert.fraud_type,
                'description': alert.description,
                'indicators': alert.indicators,
                'recommended_actions': alert.recommended_actions
            })
        
        return {
            'overall_risk_level': fraud_result['overall_risk_level'],
            'risk_score': fraud_result['risk_score'],
            'total_alerts': fraud_result['total_alerts'],
            'alerts_by_type': fraud_result['alerts_by_type'],
            'high_risk_alerts': high_risk_alerts,
            'all_alerts': serializable_alerts,
            'recommendations': fraud_result['recommendations'],
            'requires_manual_review': fraud_result['requires_manual_review'],
            'auto_approval_eligible': fraud_result['auto_approval_eligible']
        }
        
    except Exception as e:
        logger.error(f"Error in fraud detection: {e}")
        return {
            'overall_risk_level': 'low',
            'risk_score': 0.1,
            'total_alerts': 0,
            'alerts_by_type': {},
            'high_risk_alerts': [],
            'all_alerts': [],
                'recommendations': ['Manual review recommended due to system error'],
                'requires_manual_review': True,
                'auto_approval_eligible': False
            }

# ==================== REAL LOAN BROWSER ENDPOINTS ====================

@api_router.get("/loans/browse")
async def browse_loans(
    category: Optional[str] = None,
    min_amount: Optional[float] = None,
    max_amount: Optional[float] = None,
    current_user: Dict = Depends(get_current_user)
):
    """Browse real loan products from scraped data"""
    try:
        json_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'scraped_loans.json')
        if not os.path.exists(json_path):
            return {"success": True, "loans": [], "total_count": 0, "message": "No loan data found"}
            
        with open(json_path, 'r') as f:
            loans = json.load(f)
            
        # Filter by category/loan_type if provided
        if category and category.lower() != "all":
            # Map frontend category to backend loan_type
            category_map = {
                "personal_loan": "personal",
                "home_loan": "home",
                "car_loan": "car",
                "education_loan": "education",
                "business_loan": "business"
            }
            target_type = category_map.get(category, category).lower()
            loans = [l for l in loans if l.get("loan_type", "").lower() == target_type]
            
        # Filter by amount if provided
        if min_amount:
            loans = [l for l in loans if l.get("max_amount", float('inf')) >= min_amount]
            
        if max_amount:
            loans = [l for l in loans if l.get("min_amount", 0) <= max_amount]
            
        # Add IDs if missing (for frontend keys)
        for idx, loan in enumerate(loans):
            if "id" not in loan:
                loan["id"] = f"loan_{idx}"
                
        return {
            "success": True,
            "loans": loans,
            "total_loans": len(loans)
        }
    except Exception as e:
        logger.error(f"Error browsing loans: {e}")
        return {"success": False, "error": str(e)}

class LoanAIAnalysisRequest(BaseModel):
    user_profile: Dict

@api_router.post("/loans/ai-analysis")
async def analyze_loans_with_ai(
    request: LoanAIAnalysisRequest,
    current_user: Dict = Depends(get_current_user)
):
    """AI-powered loan analysis based on user profile"""
    try:
        # Load loans
        json_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'scraped_loans.json')
        if not os.path.exists(json_path):
            return {"success": False, "error": "No loan data available"}
            
        with open(json_path, 'r') as f:
            loans = json.load(f)
        
        user_profile = request.user_profile
        monthly_income = user_profile.get('monthly_income', 50000)
        credit_score = user_profile.get('credit_score', 650)
        age = user_profile.get('age', 30)
        existing_emis = user_profile.get('existing_emis', 0)
        
        # Analyze each loan for the user
        analyses = []
        for loan in loans[:5]:  # Analyze top 5 loans
            min_income = loan.get('min_income', 0)
            min_credit = loan.get('min_credit_score', 0)
            min_age = loan.get('min_age', 18)
            max_age = loan.get('max_age', 65)
            
            # Calculate eligibility probability
            income_factor = min(1.0, monthly_income / max(min_income, 1))
            credit_factor = min(1.0, credit_score / max(min_credit, 1)) if min_credit > 0 else 1.0
            age_factor = 1.0 if min_age <= age <= max_age else 0.5
            
            eligibility_prob = (income_factor * 0.4 + credit_factor * 0.4 + age_factor * 0.2)
            eligibility_prob = min(0.95, max(0.1, eligibility_prob))
            
            # Determine eligibility level
            if eligibility_prob >= 0.8:
                eligibility_level = "high"
            elif eligibility_prob >= 0.6:
                eligibility_level = "medium"
            elif eligibility_prob >= 0.4:
                eligibility_level = "low"
            else:
                eligibility_level = "very_low"
            
            # Determine optimal timing
            if eligibility_prob >= 0.7:
                optimal_timing = "apply_now"
            elif eligibility_prob >= 0.5:
                optimal_timing = "wait_3_months"
            else:
                optimal_timing = "wait_6_months"
            
            # Calculate estimated approval amount
            max_amount = loan.get('max_amount', 1000000)
            estimated_amount = int(max_amount * eligibility_prob * 0.8)
            
            # Generate pros and cons
            pros = []
            cons = []
            
            if monthly_income >= min_income:
                pros.append("Income meets minimum requirement")
            else:
                cons.append(f"Income below minimum (₹{min_income:,} required)")
                
            if credit_score >= min_credit:
                pros.append("Credit score meets requirement")
            else:
                cons.append(f"Credit score below minimum ({min_credit} required)")
            
            if loan.get('special_features'):
                pros.extend(loan['special_features'][:2])
            
            analyses.append({
                "loan_id": loan.get('id', f"loan_{loans.index(loan)}"),
                "product_name": loan.get('product_name', 'Loan'),
                "bank_name": loan.get('bank_name', 'Bank'),
                "loan_type": loan.get('loan_type', 'personal'),
                "eligibility_probability": round(eligibility_prob, 2),
                "eligibility_level": eligibility_level,
                "optimal_timing": optimal_timing,
                "estimated_approval_amount": estimated_amount,
                "recommendation_score": int(eligibility_prob * 100),
                "confidence_score": 0.85,
                "probability_in_6_months": min(0.95, eligibility_prob + 0.1),
                "pros": pros,
                "cons": cons
            })
        
        # Sort by recommendation score
        analyses.sort(key=lambda x: x['recommendation_score'], reverse=True)
        
        # Generate overall recommendation
        top_loan = analyses[0] if analyses else None
        recommendation = {
            "overall_strategy": f"Based on your profile (₹{monthly_income:,} income, {credit_score} credit score), "
                               f"we recommend focusing on {top_loan['loan_type'] if top_loan else 'personal'} loans with competitive rates.",
            "key_insights": [
                f"Your income qualifies you for loans up to ₹{int(monthly_income * 20):,}",
                f"Your credit score of {credit_score} gives you access to {'premium' if credit_score >= 750 else 'standard'} loan products",
                f"Current EMI commitments: ₹{existing_emis:,}/month"
            ],
            "next_steps": [
                "Compare interest rates from top 3 recommended lenders",
                "Gather required documents (ID proof, income proof, address proof)",
                "Apply with the lender offering best terms for your profile"
            ]
        }
        
        return {
            "success": True,
            "analyses": analyses,
            "recommendation": recommendation
        }
        
    except Exception as e:
        logger.error(f"Error in loan AI analysis: {e}")
        return {"success": False, "error": str(e)}

# ==================== COMMUNITY SUPPORT ENDPOINTS ====================

@api_router.get("/community/channels")
async def get_channels(current_user: Dict = Depends(get_current_user)):
    """Get all community channels"""
    try:
        service = get_community_service()
        channels = await service.get_all_channels()
        return channels
    except Exception as e:
        logger.error(f"Error fetching channels: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@api_router.get("/community/channels/{channel_id}/messages")
async def get_channel_messages(
    channel_id: str,
    limit: int = 50,
    before: Optional[str] = None,
    current_user: Dict = Depends(get_current_user)
):
    """Get messages for a channel"""
    try:
        service = get_community_service()
        messages = await service.get_channel_messages(
            channel_id=channel_id,
            limit=limit,
            before=before,
            current_user_id=current_user["id"]
        )
        return messages
    except Exception as e:
        logger.error(f"Error fetching messages: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@api_router.post("/community/channels/{channel_id}/messages")
async def send_message(
    channel_id: str,
    request: SendMessageRequest,
    current_user: Dict = Depends(get_current_user)
):
    """Send a message to a channel"""
    try:
        service = get_community_service()
        message = await service.send_message(
            channel_id=channel_id,
            user_id=current_user["id"],
            request=request
        )
        return message
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Error sending message: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@api_router.post("/community/messages/{parent_message_id}/reply")
async def reply_to_message(
    parent_message_id: str,
    request: ReplyMessageRequest,
    current_user: Dict = Depends(get_current_user)
):
    """Reply to a message"""
    try:
        service = get_community_service()
        # Adapt ReplyMessageRequest to SendMessageRequest
        send_request = SendMessageRequest(
            content=request.content,
            parent_message_id=parent_message_id,
            mentions=request.mentions
        )
        
        # We need to find the channel_id from the parent message
        # For now, let the service handle validation
        # Ideally, we'd look up the parent message first
        parent_thread = await service.get_message_thread(parent_message_id) # Getting parent to find channel_id
        if not parent_thread:
             raise HTTPException(status_code=404, detail="Parent message not found")
             
        message = await service.send_message(
            channel_id=parent_thread.parent_message.channel_id,
            user_id=current_user["id"],
            request=send_request
        )
        return message
    except Exception as e:
        logger.error(f"Error replying to message: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@api_router.post("/community/messages/{message_id}/vote")
async def vote_message(
    message_id: str,
    request: VoteMessageRequest,
    current_user: Dict = Depends(get_current_user)
):
    """Vote on a message"""
    try:
        service = get_community_service()
        message = await service.vote_message(
            message_id=message_id,
            user_id=current_user["id"],
            vote_type=request.vote_type
        )
        return message
    except Exception as e:
        logger.error(f"Error voting on message: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@api_router.post("/ai/eligibility-forecast", response_model=dict)
async def get_eligibility_forecast(request_data: dict, current_user: dict = Depends(get_current_user)):
    """Get AI-powered eligibility forecasting"""
    # FEATURE DISABLED - Smart Forecasting
    raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="This feature is currently disabled.")
    try:
        if not AI_MODELS_AVAILABLE:
            # Return mock forecast data
            return {
                'success': True,
                'forecasts': [
                    {
                        'loan_type': 'personal_loan',
                        'horizon_months': 1,
                        'eligibility_status': 'likely_eligible',
                        'eligibility_probability': 0.85,
                        'confidence_score': 0.9,
                        'key_factors': ['Good credit score', 'Stable income'],
                        'recommendations': ['Apply within next month for best rates']
                    },
                    {
                        'loan_type': 'home_loan',
                        'horizon_months': 6,
                        'eligibility_status': 'eligible',
                        'eligibility_probability': 0.92,
                        'confidence_score': 0.88,
                        'key_factors': ['Excellent payment history', 'Low debt ratio'],
                        'recommendations': ['Consider applying in 6 months for optimal terms']
                    }
                ],
                'total_forecasts': 2,
                'analysis_timestamp': datetime.now(timezone.utc).isoformat()
            }
        
        from ai_models.eligibility_forecasting import eligibility_forecaster
        
        user_profile = request_data.get('user_profile', {})
        loan_types = request_data.get('loan_types', ['personal_loan', 'home_loan', 'education_loan'])
        horizons = request_data.get('horizons', [1, 3, 6, 12])
        
        logger.info(f"Eligibility forecast request for user {current_user['id']}: {len(loan_types)} loan types, {len(horizons)} horizons")
        logger.info(f"User profile received: {user_profile}")
        
        # Add default temporal features if missing (but keep user's actual data)
        user_profile.setdefault('income_growth_rate', 0.08)  # 8% annual growth
        user_profile.setdefault('expense_trend', 0.05)       # 5% annual growth
        user_profile.setdefault('emi_reduction_timeline', 0) # No EMI reduction planned
        user_profile.setdefault('credit_score_trend', 2)     # 2 points improvement per month
        user_profile.setdefault('market_rate_trend', -0.1)   # Slight rate decline
        user_profile.setdefault('seasonal_factor', 0)        # No seasonal impact
        user_profile.setdefault('employment_stability', 2)   # Moderate stability
        
        # Ensure all base features have defaults (but keep user's actual data)
        user_profile.setdefault('monthly_income', 50000)
        user_profile.setdefault('monthly_expenses', 25000)
        user_profile.setdefault('existing_emis', 0)
        user_profile.setdefault('age', 30)
        user_profile.setdefault('credit_history_length', 5)
        user_profile.setdefault('payment_history_score', 85)
        user_profile.setdefault('credit_utilization_ratio', 30)
        user_profile.setdefault('credit_score', 650)
        
        # Calculate debt_to_income_ratio if not provided
        if 'debt_to_income_ratio' not in user_profile:
            monthly_income = user_profile['monthly_income']
            existing_emis = user_profile['existing_emis']
            user_profile['debt_to_income_ratio'] = (existing_emis / monthly_income * 100) if monthly_income > 0 else 0
        
        logger.info(f"Final user profile after defaults: {user_profile}")
        
        # Convert string loan types to LoanType enums
        loan_type_enums = []
        for lt in loan_types:
            try:
                loan_type_enums.append(LoanType(lt))
            except ValueError:
                logger.warning(f"Invalid loan type: {lt}")
        
        # Convert integer horizons to ForecastHorizon enums
        horizon_enums = []
        for h in horizons:
            try:
                horizon_enums.append(ForecastHorizon(h))
            except ValueError:
                logger.warning(f"Invalid horizon: {h}")
        
        # Get eligibility forecasts
        forecasts = eligibility_forecaster.predict_eligibility_forecast(
            user_profile=user_profile,
            loan_types=loan_type_enums if loan_type_enums else None,
            horizons=horizon_enums if horizon_enums else None
        )
        
        # Convert to serializable format
        serializable_forecasts = []
        for forecast in forecasts:
            serializable_forecasts.append({
                'loan_type': forecast.loan_type.value,
                'horizon_months': forecast.horizon_months,
                'eligibility_status': forecast.eligibility_status.value,
                'eligibility_probability': round(forecast.eligibility_probability, 3),
                'confidence_score': round(forecast.confidence_score, 3),
                'key_factors': forecast.key_factors,
                'max_loan_amount': round(forecast.max_loan_amount, 2),
                'estimated_interest_rate': round(forecast.estimated_interest_rate, 2),
                'improvement_potential': round(forecast.improvement_potential, 3)
            })
        
        return {
            'success': True,
            'forecasts': serializable_forecasts,
            'total_forecasts': len(serializable_forecasts),
            'analysis_timestamp': datetime.now(timezone.utc).isoformat()
        }
        
    except Exception as e:
        logger.error(f"Error in eligibility forecasting: {e}")
        return {
            'success': False,
            'error': str(e),
            'forecasts': [],
            'total_forecasts': 0
        }

@api_router.post("/ai/optimal-timing", response_model=dict)
async def get_optimal_timing(request_data: dict, current_user: dict = Depends(get_current_user)):
    """Get optimal timing recommendations for loan applications"""
    # FEATURE DISABLED - Smart Forecasting
    raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="This feature is currently disabled.")
    try:
        user_profile = request_data.get('user_profile', {})
        loan_types = request_data.get('loan_types', ['personal_loan', 'home_loan', 'education_loan'])
        
        logger.info(f"Optimal timing request for user {current_user['id']}: {len(loan_types)} loan types")
        logger.info(f"User profile received: {user_profile}")
        
        # Add default values like in eligibility forecast
        user_profile.setdefault('income_growth_rate', 0.08)
        user_profile.setdefault('expense_trend', 0.05)
        user_profile.setdefault('emi_reduction_timeline', 0)
        user_profile.setdefault('credit_score_trend', 2)
        user_profile.setdefault('market_rate_trend', -0.1)
        user_profile.setdefault('seasonal_factor', 0)
        user_profile.setdefault('employment_stability', 2)
        user_profile.setdefault('monthly_income', 50000)
        user_profile.setdefault('monthly_expenses', 25000)
        user_profile.setdefault('existing_emis', 0)
        user_profile.setdefault('age', 30)
        user_profile.setdefault('credit_history_length', 5)
        user_profile.setdefault('payment_history_score', 85)
        user_profile.setdefault('credit_utilization_ratio', 30)
        user_profile.setdefault('credit_score', 650)
        
        if 'debt_to_income_ratio' not in user_profile:
            monthly_income = user_profile['monthly_income']
            existing_emis = user_profile['existing_emis']
            user_profile['debt_to_income_ratio'] = (existing_emis / monthly_income * 100) if monthly_income > 0 else 0
        
        if not AI_MODELS_AVAILABLE:
            return {
                'success': True,
                'optimal_timings': [
                    {
                        'loan_type': 'personal_loan',
                        'optimal_month': 3,
                        'optimal_date': (datetime.now() + timedelta(days=90)).isoformat(),
                        'probability_improvement': 0.15,
                        'reasons': ['Credit score improvement expected', 'Income growth anticipated'],
                        'expected_benefits': ['Better interest rates', 'Higher loan amount eligibility']
                    },
                    {
                        'loan_type': 'home_loan',
                        'optimal_month': 6,
                        'optimal_date': (datetime.now() + timedelta(days=180)).isoformat(),
                        'probability_improvement': 0.22,
                        'reasons': ['Market rates declining', 'Debt reduction timeline'],
                        'expected_benefits': ['Lower EMI', 'Better loan terms']
                    }
                ],
                'total_recommendations': 2,
                'analysis_timestamp': datetime.now(timezone.utc).isoformat()
            }
        
        from ai_models.eligibility_forecasting import eligibility_forecaster
        
        # Convert loan types to enums
        loan_type_enums = []
        for lt in loan_types:
            try:
                loan_type_enums.append(LoanType(lt))
            except ValueError:
                logger.warning(f"Invalid loan type: {lt}")
        
        # Get optimal timing recommendations
        optimal_timings = eligibility_forecaster.find_optimal_timing(
            user_profile=user_profile,
            loan_types=loan_type_enums if loan_type_enums else None
        )
        
        # Convert to serializable format
        serializable_timings = []
        for timing in optimal_timings:
            serializable_timings.append({
                'loan_type': timing.loan_type.value,
                'optimal_month': timing.optimal_month,
                'optimal_date': timing.optimal_date.isoformat(),
                'probability_improvement': round(timing.probability_improvement, 3),
                'reasons': timing.reasons,
                'expected_benefits': timing.expected_benefits
            })
        
        return {
            'success': True,
            'optimal_timings': serializable_timings,
            'total_recommendations': len(serializable_timings),
            'analysis_timestamp': datetime.now(timezone.utc).isoformat()
        }
        
    except Exception as e:
        logger.error(f"Error in optimal timing: {e}")
        return {
            'success': False,
            'error': str(e),
            'optimal_timings': [],
            'total_recommendations': 0
        }

@api_router.post("/ai/improvement-paths", response_model=dict)
async def get_improvement_paths(request_data: dict, current_user: dict = Depends(get_current_user)):
    """Get improvement paths for better loan eligibility"""
    # FEATURE DISABLED - Smart Forecasting
    raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="This feature is currently disabled.")
    try:
        user_profile = request_data.get('user_profile', {})
        target_loan_type = request_data.get('target_loan_type', 'personal_loan')
        target_horizon = request_data.get('target_horizon', 6)
        
        logger.info(f"Improvement paths request for user {current_user['id']}: {target_loan_type}, {target_horizon} months")
        
        # Add default values
        user_profile.setdefault('income_growth_rate', 0.08)
        user_profile.setdefault('expense_trend', 0.05)
        user_profile.setdefault('emi_reduction_timeline', 0)
        user_profile.setdefault('credit_score_trend', 2)
        user_profile.setdefault('market_rate_trend', -0.1)
        user_profile.setdefault('seasonal_factor', 0)
        user_profile.setdefault('employment_stability', 2)
        user_profile.setdefault('monthly_income', 50000)
        user_profile.setdefault('monthly_expenses', 25000)
        user_profile.setdefault('existing_emis', 0)
        user_profile.setdefault('age', 30)
        user_profile.setdefault('credit_history_length', 5)
        user_profile.setdefault('payment_history_score', 85)
        user_profile.setdefault('credit_utilization_ratio', 30)
        user_profile.setdefault('credit_score', 650)
        
        if 'debt_to_income_ratio' not in user_profile:
            monthly_income = user_profile['monthly_income']
            existing_emis = user_profile['existing_emis']
            user_profile['debt_to_income_ratio'] = (existing_emis / monthly_income * 100) if monthly_income > 0 else 0
        
        if not AI_MODELS_AVAILABLE:
            return {
                'success': True,
                'improvement_paths': [
                    {
                        'factor': 'Credit Score Improvement',
                        'current_value': user_profile.get('credit_score', 650),
                        'target_value': user_profile.get('credit_score', 650) + 50,
                        'timeline_months': 6,
                        'impact_on_eligibility': 0.25,
                        'action_items': [
                            'Pay all bills on time for 6 months',
                            'Reduce credit utilization below 30%',
                            'Avoid new credit inquiries'
                        ]
                    },
                    {
                        'factor': 'Income Enhancement',
                        'current_value': user_profile.get('monthly_income', 50000),
                        'target_value': user_profile.get('monthly_income', 50000) * 1.2,
                        'timeline_months': 3,
                        'impact_on_eligibility': 0.20,
                        'action_items': [
                            'Negotiate salary increase',
                            'Take on freelance work',
                            'Develop new skills for promotion'
                        ]
                    }
                ],
                'total_paths': 2,
                'analysis_timestamp': datetime.now(timezone.utc).isoformat()
            }
        
        from ai_models.eligibility_forecasting import eligibility_forecaster
        
        # Convert target loan type to enum
        try:
            target_loan_enum = LoanType(target_loan_type)
        except ValueError:
            target_loan_enum = LoanType.PERSONAL
        
        # Get improvement paths
        improvement_paths = eligibility_forecaster.generate_improvement_paths(
            user_profile=user_profile,
            target_loan_type=target_loan_enum,
            target_horizon=target_horizon
        )
        
        # Convert to serializable format
        serializable_paths = []
        for path in improvement_paths:
            serializable_paths.append({
                'factor': path.factor,
                'current_value': path.current_value,
                'target_value': path.target_value,
                'timeline_months': path.timeline_months,
                'impact_on_eligibility': round(path.impact_on_eligibility, 3),
                'action_items': path.action_items
            })
        
        return {
            'success': True,
            'improvement_paths': serializable_paths,
            'total_paths': len(serializable_paths),
            'analysis_timestamp': datetime.now(timezone.utc).isoformat()
        }
        
    except Exception as e:
        logger.error(f"Error in improvement paths: {e}")
        return {
            'success': False,
            'error': str(e),
            'improvement_paths': [],
            'total_paths': 0
        }

@api_router.post("/ai/what-if-scenarios", response_model=dict)
async def get_what_if_scenarios(request_data: dict, current_user: dict = Depends(get_current_user)):
    """Get what-if scenario analysis"""
    # FEATURE DISABLED - Smart Forecasting
    raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="This feature is currently disabled.")
    try:
        user_profile = request_data.get('user_profile', {})
        scenarios = request_data.get('scenarios', [])
        
        logger.info(f"What-if scenarios request for user {current_user['id']}: {len(scenarios)} scenarios")
        
        # Add default values
        user_profile.setdefault('income_growth_rate', 0.08)
        user_profile.setdefault('expense_trend', 0.05)
        user_profile.setdefault('emi_reduction_timeline', 0)
        user_profile.setdefault('credit_score_trend', 2)
        user_profile.setdefault('market_rate_trend', -0.1)
        user_profile.setdefault('seasonal_factor', 0)
        user_profile.setdefault('employment_stability', 2)
        user_profile.setdefault('monthly_income', 50000)
        user_profile.setdefault('monthly_expenses', 25000)
        user_profile.setdefault('existing_emis', 0)
        user_profile.setdefault('age', 30)
        user_profile.setdefault('credit_history_length', 5)
        user_profile.setdefault('payment_history_score', 85)
        user_profile.setdefault('credit_utilization_ratio', 30)
        user_profile.setdefault('credit_score', 650)
        
        if 'debt_to_income_ratio' not in user_profile:
            monthly_income = user_profile['monthly_income']
            existing_emis = user_profile['existing_emis']
            user_profile['debt_to_income_ratio'] = (existing_emis / monthly_income * 100) if monthly_income > 0 else 0
        
        if not AI_MODELS_AVAILABLE or not scenarios:
            # Return mock scenarios if no AI models or no scenarios provided
            return {
                'success': True,
                'scenarios': [
                    {
                        'scenario_name': 'Income Increase by 20%',
                        'changes': {'monthly_income': user_profile.get('monthly_income', 50000) * 1.2},
                        'forecasts': [
                            {
                                'loan_type': 'personal_loan',
                                'horizon_months': 1,
                                'eligibility_probability': 0.90,
                                'max_loan_amount': 600000,
                                'estimated_interest_rate': 11.5
                            },
                            {
                                'loan_type': 'personal_loan',
                                'horizon_months': 6,
                                'eligibility_probability': 0.93,
                                'max_loan_amount': 650000,
                                'estimated_interest_rate': 11.2
                            },
                            {
                                'loan_type': 'personal_loan',
                                'horizon_months': 12,
                                'eligibility_probability': 0.95,
                                'max_loan_amount': 700000,
                                'estimated_interest_rate': 10.8
                            },
                            {
                                'loan_type': 'home_loan',
                                'horizon_months': 1,
                                'eligibility_probability': 0.85,
                                'max_loan_amount': 2500000,
                                'estimated_interest_rate': 8.8
                            },
                            {
                                'loan_type': 'home_loan',
                                'horizon_months': 6,
                                'eligibility_probability': 0.88,
                                'max_loan_amount': 2800000,
                                'estimated_interest_rate': 8.5
                            },
                            {
                                'loan_type': 'home_loan',
                                'horizon_months': 12,
                                'eligibility_probability': 0.92,
                                'max_loan_amount': 3200000,
                                'estimated_interest_rate': 8.2
                            }
                        ],
                        'improvement_summary': 'Significant improvement in eligibility across all loan types and time horizons'
                    }
                ],
                'total_scenarios': 1,
                'analysis_timestamp': datetime.now(timezone.utc).isoformat()
            }
        
        from ai_models.eligibility_forecasting import eligibility_forecaster
        
        # Process each scenario
        scenario_results = []
        for scenario in scenarios:
            scenario_name = scenario.get('name', 'Unnamed Scenario')
            changes = scenario.get('changes', {})
            
            # Create modified profile
            modified_profile = user_profile.copy()
            modified_profile.update(changes)
            
            # Recalculate debt_to_income_ratio if income or EMIs changed
            if 'monthly_income' in changes or 'existing_emis' in changes:
                monthly_income = modified_profile['monthly_income']
                existing_emis = modified_profile['existing_emis']
                modified_profile['debt_to_income_ratio'] = (existing_emis / monthly_income * 100) if monthly_income > 0 else 0
            
            # Get forecasts for modified profile
            try:
                forecasts = eligibility_forecaster.predict_eligibility_forecast(
                    user_profile=modified_profile,
                    loan_types=[LoanType.PERSONAL, LoanType.HOME],  # Focus on main loan types
                    horizons=[ForecastHorizon.ONE_MONTH, ForecastHorizon.SIX_MONTHS, ForecastHorizon.TWELVE_MONTHS]  # Multiple horizons
                )
                
                # Convert forecasts to serializable format
                serializable_forecasts = []
                for forecast in forecasts:
                    serializable_forecasts.append({
                        'loan_type': forecast.loan_type.value,
                        'horizon_months': forecast.horizon_months,
                        'eligibility_probability': round(forecast.eligibility_probability, 3),
                        'max_loan_amount': round(forecast.max_loan_amount, 2),
                        'estimated_interest_rate': round(forecast.estimated_interest_rate, 2)
                    })
                
                # Generate improvement summary
                avg_improvement = sum(f['eligibility_probability'] for f in serializable_forecasts) / len(serializable_forecasts)
                if avg_improvement > 0.8:
                    improvement_summary = 'Excellent improvement in eligibility'
                elif avg_improvement > 0.6:
                    improvement_summary = 'Good improvement in eligibility'
                elif avg_improvement > 0.4:
                    improvement_summary = 'Moderate improvement in eligibility'
                else:
                    improvement_summary = 'Limited improvement in eligibility'
                
                scenario_results.append({
                    'scenario_name': scenario_name,
                    'changes': changes,
                    'forecasts': serializable_forecasts,
                    'improvement_summary': improvement_summary
                })
                
            except Exception as scenario_error:
                logger.warning(f"Error processing scenario {scenario_name}: {scenario_error}")
                continue
        
        return {
            'success': True,
            'scenarios': scenario_results,
            'total_scenarios': len(scenario_results),
            'analysis_timestamp': datetime.now(timezone.utc).isoformat()
        }
        
    except Exception as e:
        logger.error(f"Error in what-if scenarios: {e}")
        return {
            'success': False,
            'error': str(e),
            'scenarios': [],
            'total_scenarios': 0
        }

# ==================== ADMIN ENDPOINTS ====================

@api_router.post("/admin/set-credit-score")
async def set_user_credit_score(
    request_data: dict,
    admin_user: dict = Depends(get_admin_user)  # Changed to require admin
):
    """Manually set a user's credit score (ADMIN ONLY)"""
    try:
        user_id = request_data.get('user_id', admin_user['id'])  # Default to current user
        new_score = request_data.get('credit_score')
        
        if not new_score or not (500 <= new_score <= 850):  # Updated minimum to 500
            raise HTTPException(status_code=400, detail="Credit score must be between 500 and 850")
        
        # Update user profile
        updated = False
        
        if DATABASE_AVAILABLE:
            try:
                result = await db.user_profiles.update_one(
                    {"user_id": user_id}, 
                    {"$set": {"credit_score": new_score, "updated_at": datetime.now(timezone.utc).isoformat()}}
                )
                if result.modified_count > 0:
                    updated = True
                    logger.info(f"Updated credit score in database for user {user_id} to {new_score}")
            except Exception as e:
                logger.warning(f"Database update failed: {e}")
        
        if not updated:
            # Update file storage
            import json
            profiles_file = ROOT_DIR / 'user_profiles.json'
            try:
                if profiles_file.exists():
                    with open(profiles_file, 'r') as f:
                        profiles_data = json.load(f)
                    
                    if user_id in profiles_data:
                        profiles_data[user_id]['credit_score'] = new_score
                        profiles_data[user_id]['updated_at'] = datetime.now(timezone.utc).isoformat()
                        
                        with open(profiles_file, 'w') as f:
                            json.dump(profiles_data, f, indent=2, default=str)
                        
                        updated = True
                        logger.info(f"Updated credit score in file for user {user_id} to {new_score}")
            except Exception as e:
                logger.error(f"File update failed: {e}")
        
        if not updated:
            raise HTTPException(status_code=404, detail="User profile not found")
        
        # Add entry to credit score history
        credit_entry = {
            'id': str(uuid.uuid4()),
            'user_id': user_id,
            'score': new_score,
            'date': datetime.now(timezone.utc).isoformat(),
            'reason': 'manual_update',
            'factors': {
                'update_type': 'admin_override',
                'previous_score': 'unknown',
                'updated_by': admin_user['email']
            }
        }
        
        # Store credit score history
        if DATABASE_AVAILABLE:
            try:
                await db.credit_scores.insert_one(credit_entry)
            except Exception:
                pass
        else:
            import json
            scores_file = ROOT_DIR / 'credit_scores.json'
            try:
                if scores_file.exists():
                    with open(scores_file, 'r') as f:
                        scores_data = json.load(f)
                else:
                    scores_data = {}
                
                if user_id not in scores_data:
                    scores_data[user_id] = []
                scores_data[user_id].append(credit_entry)
                
                with open(scores_file, 'w') as f:
                    json.dump(scores_data, f, indent=2, default=str)
            except Exception as e:
                logger.error(f"Credit score history update failed: {e}")
        
        return {
            "message": f"Credit score updated to {new_score} for user {user_id}",
            "user_id": user_id,
            "new_score": new_score,
            "updated_at": datetime.now(timezone.utc).isoformat()
        }
        
    except Exception as e:
        logger.error(f"Error updating credit score: {e}")
        raise HTTPException(status_code=500, detail="Failed to update credit score")

@api_router.get("/user/profiles")
async def get_my_user_profile(current_user: dict = Depends(get_current_user)):
    """Get current user's profile"""
    try:
        user_id = current_user['id']
        profiles = []
        
        if DATABASE_AVAILABLE:
            try:
                db_profile = await db.user_profiles.find_one({"user_id": user_id}, {"_id": 0})
                if db_profile:
                    profiles.append(db_profile)
            except Exception as e:
                logger.warning(f"Database read failed: {e}")
        
        if not profiles:
            import json
            profiles_file = ROOT_DIR / 'user_profiles.json'
            try:
                if profiles_file.exists():
                    with open(profiles_file, 'r') as f:
                        profiles_data = json.load(f)
                    
                    if user_id in profiles_data:
                        profiles.append(profiles_data[user_id])
            except Exception as e:
                logger.warning(f"File read failed: {e}")
        
        # If still no profile, return basic info from auth
        if not profiles:
            profiles.append({
                'user_id': user_id,
                'email': current_user.get('sub', ''),
                'name': 'User',
                # Add defaults so frontend doesn't crash but knows it's basic
                'monthly_income': 50000,
                'monthly_expenses': 20000,
                'credit_score': 700
            })
        
        return profiles
        
    except Exception as e:
        logger.error(f"Error getting user profile: {e}")
        raise HTTPException(status_code=500, detail="Failed to get user profile")

@api_router.get("/admin/user-profiles")
async def get_all_user_profiles(admin_user: dict = Depends(get_admin_user)):
    """Get all user profiles for admin purposes (ADMIN ONLY)"""
    try:
        profiles = []
        
        if DATABASE_AVAILABLE:
            try:
                db_profiles = await db.user_profiles.find({}, {"_id": 0}).to_list(length=None)
                profiles = db_profiles
            except Exception as e:
                logger.warning(f"Database read failed: {e}")
        
        if not profiles:
            import json
            profiles_file = ROOT_DIR / 'user_profiles.json'
            try:
                if profiles_file.exists():
                    with open(profiles_file, 'r') as f:
                        profiles_data = json.load(f)
                    profiles = list(profiles_data.values())
            except Exception as e:
                logger.warning(f"File read failed: {e}")
        
        # Return summary info only
        summary_profiles = []
        for profile in profiles:
            summary_profiles.append({
                'user_id': profile.get('user_id'),
                'name': profile.get('name'),
                'email': profile.get('email'),
                'credit_score': profile.get('credit_score'),
                'monthly_income': profile.get('monthly_income'),
                'created_at': profile.get('created_at'),
                'updated_at': profile.get('updated_at')
            })
        
        return {
            "profiles": summary_profiles,
            "total_count": len(summary_profiles)
        }
        
    except Exception as e:
        logger.error(f"Error getting user profiles: {e}")
        raise HTTPException(status_code=500, detail="Failed to get user profiles")

# ==================== MAIN ROUTES ====================

@api_router.get("/")
async def root():
    port = os.environ.get("PORT", "unknown")
    render_env = os.environ.get("RENDER", "false")
    cors_origins = os.environ.get('CORS_ORIGINS', 'NOT SET')
    
    return {
        "message": "CredWise AI - Enhanced API Ready",
        "version": "2.0.0",
        "environment": {
            "render": render_env,
            "port": port,
            "host": "0.0.0.0" if render_env == "true" else "127.0.0.1",
            "cors_origins": cors_origins
        },
        "features": {
            "authentication": "Enhanced with validation",
            "database": "Available" if DATABASE_AVAILABLE else "In-memory fallback",
            "ai_models": "Available" if AI_MODELS_AVAILABLE else "Basic mode"
        }
    }

# Include all the business logic routes here (EMI, eligibility, etc.)
# [Previous business logic routes would go here - truncated for brevity]

# Logging configuration
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# ==================== BUSINESS LOGIC MODELS ====================

class EMICalculation(BaseModel):
    loan_type: str
    principal: float
    interest_rate: float
    tenure_months: int
    monthly_emi: float
    total_interest: float
    total_payment: float

class EMIRequest(BaseModel):
    loan_type: str = Field(..., pattern="^(personal|education|home)$")
    principal: float = Field(..., gt=0, le=50000000)
    interest_rate: float = Field(..., gt=0, le=50)
    tenure_months: int = Field(..., gt=0, le=480)

class EligibilityResponse(BaseModel):
    status: str
    eligible: bool
    reasons: List[str]
    risk_factors: List[str]
    suggestions: List[str]
    max_eligible_amount: float
    recommended_tenure: int

class EligibilityRequest(BaseModel):
    monthly_income: float = Field(..., gt=0)
    monthly_expenses: float = Field(..., ge=0)
    existing_emis: float = Field(default=0, ge=0)
    loan_amount: float = Field(..., gt=0)
    tenure_months: int = Field(..., gt=0, le=480)
    loan_type: str = Field(..., pattern="^(personal|education|home)$")
    credit_score: int = Field(default=650, ge=300, le=850)
    age: int = Field(default=30, ge=18, le=100)
    employment_type: str = Field(default="salaried")
    name: str = Field(default="User")
    email: str = Field(default="user@example.com")

class WhatIfRequest(BaseModel):
    monthly_income: float = Field(..., gt=0)
    monthly_expenses: float = Field(..., ge=0)
    loan_amount: float = Field(..., gt=0)
    tenure_months: int = Field(..., gt=0, le=480)
    existing_emis: float = Field(default=0, ge=0)
    credit_score: int = Field(default=650, ge=300, le=850)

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

# Enhanced models for Credit Score Simulation
class CreditScoreHistoryEntry(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    user_id: str
    month: str  # Format: "2026-02"
    opening_score: int
    emi_status: str  # "PAID", "PARTIALLY_PAID", "MISSED"
    emi_impact: int
    utilization_impact: int
    net_change: int
    closing_score: int
    factors: List[Dict[str, str]]  # [{"factor": "EMI Discipline", "impact": "+10", "reason": "..."}]
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class SimulateMonthRequest(BaseModel):
    user_id: Optional[str] = None  # Optional, will use current user if not provided

class SimulateMonthResponse(BaseModel):
    month: str
    old_score: int
    new_score: int
    net_change: int
    emi_status: str
    explanations: List[Dict[str, str]]
    financial_snapshot: Dict[str, float]

# ==================== BUSINESS LOGIC FUNCTIONS ====================

def simulate_monthly_credit_behavior(user_profile: Dict) -> Dict:
    """
    Simulate monthly credit score changes based on financial behavior
    
    Purpose: Demonstrate how monthly financial behavior affects credit score over time,
    using a transparent and controlled simulation.
    """
    
    # STEP 1: Extract Financial Snapshot
    monthly_income = user_profile.get('monthly_income', 50000)
    monthly_expenses = user_profile.get('monthly_expenses', 25000)
    total_existing_emi = user_profile.get('existing_emis', 0)
    credit_utilization_ratio = user_profile.get('credit_utilization_ratio', 30)
    current_credit_score = user_profile.get('credit_score', 650)
    
    # STEP 2: Calculate Financial Ratios
    disposable_income = monthly_income - monthly_expenses - total_existing_emi
    emi_ratio = (total_existing_emi / monthly_income * 100) if monthly_income > 0 else 0
    
    # STEP 3: Determine EMI Payment Status (RULE-BASED)
    if disposable_income >= 0 and emi_ratio <= 40:
        emi_status = "PAID"
        emi_impact = +10
    elif emi_ratio > 40 and emi_ratio <= 50:
        emi_status = "PARTIALLY_PAID"
        emi_impact = -5
    else:
        emi_status = "MISSED"
        emi_impact = -25
    
    # STEP 4: Credit Utilization Impact
    if credit_utilization_ratio < 30:
        utilization_impact = +5
    elif credit_utilization_ratio > 50:
        utilization_impact = -10
    else:
        utilization_impact = 0
    
    # STEP 5: Calculate Net Change
    net_change = emi_impact + utilization_impact
    
    # STEP 6: Apply Score Limits (500-850) - Improved minimum score
    new_score = max(300, min(850, current_credit_score + net_change))
    actual_change = new_score - current_credit_score
    
    # STEP 7: Generate Explanations
    explanations = []
    
    # EMI Discipline Factor
    if emi_status == "PAID":
        explanations.append({
            "factor": "EMI Discipline",
            "impact": f"+{emi_impact}",
            "reason": "All EMIs were paid on time this month"
        })
    elif emi_status == "PARTIALLY_PAID":
        explanations.append({
            "factor": "EMI Discipline",
            "impact": f"{emi_impact}",
            "reason": "Some EMI payments were delayed or partial"
        })
    else:
        explanations.append({
            "factor": "EMI Discipline",
            "impact": f"{emi_impact}",
            "reason": "EMI payments were missed this month"
        })
    
    # Credit Utilization Factor
    if utilization_impact > 0:
        explanations.append({
            "factor": "Credit Utilization",
            "impact": f"+{utilization_impact}",
            "reason": f"Credit usage was kept below 30% ({credit_utilization_ratio:.1f}%)"
        })
    elif utilization_impact < 0:
        explanations.append({
            "factor": "Credit Utilization",
            "impact": f"{utilization_impact}",
            "reason": f"Credit usage exceeded 50% ({credit_utilization_ratio:.1f}%)"
        })
    else:
        explanations.append({
            "factor": "Credit Utilization",
            "impact": "0",
            "reason": f"Credit usage was moderate ({credit_utilization_ratio:.1f}%)"
        })
    
    # Add score limit explanation if applicable
    if current_credit_score + net_change != new_score:
        if new_score == 850:
            explanations.append({
                "factor": "Score Limit",
                "impact": "0",
                "reason": "Credit score reached maximum limit of 850"
            })
        elif new_score == 300:
            explanations.append({
                "factor": "Score Limit",
                "impact": "0",
                "reason": "Credit score reached minimum limit of 300"
            })
    
    return {
        'opening_score': current_credit_score,
        'closing_score': new_score,
        'net_change': actual_change,
        'emi_status': emi_status,
        'emi_impact': emi_impact,
        'utilization_impact': utilization_impact,
        'explanations': explanations,
        'financial_snapshot': {
            'monthly_income': monthly_income,
            'monthly_expenses': monthly_expenses,
            'total_existing_emi': total_existing_emi,
            'disposable_income': disposable_income,
            'emi_ratio': emi_ratio,
            'credit_utilization_ratio': credit_utilization_ratio
        }
    }

def get_next_month_string() -> str:
    """Generate next month string in short format (Jan, Feb, etc.)"""
    now = datetime.now(timezone.utc)
    if now.month == 12:
        next_month = now.replace(year=now.year + 1, month=1)
    else:
        next_month = now.replace(month=now.month + 1)
    return next_month.strftime("%b")  # Returns Jan, Feb, Mar, etc.

def check_eligibility(monthly_income: float, monthly_expenses: float, existing_emis: float, 
                     loan_amount: float, tenure_months: int, loan_type: str, credit_score: int = 650) -> dict:
    """Enhanced eligibility check with comprehensive validation"""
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
    
    # EMI ratio checks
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
    
    # Expense ratio checks
    if expense_ratio > 60:
        eligible = False
        status = "Not Eligible"
        risk_factors.append(f"Monthly expenses ({expense_ratio:.1f}% of income) are too high")
        suggestions.append(f"Reduce monthly expenses by ₹{int(monthly_expenses * 0.2):,} to improve eligibility")
    elif expense_ratio > 50:
        risk_factors.append(f"Monthly expenses ({expense_ratio:.1f}% of income) are on the higher side")
        suggestions.append("Consider optimizing monthly expenses for better financial health")
    else:
        reasons.append(f"Monthly expenses ({expense_ratio:.1f}% of income) are well managed")
    
    # Credit score checks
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
    
    # Disposable income checks
    if disposable_income < monthly_emi:
        if eligible:
            status = "Partially Eligible"
        risk_factors.append("Disposable income is insufficient to cover new EMI comfortably")
        suggestions.append(f"Increase income or reduce expenses by ₹{int(monthly_emi - disposable_income):,}")
    else:
        reasons.append(f"Sufficient disposable income (₹{int(disposable_income):,}) to cover EMI")
    
    # Calculate maximum eligible amount
    max_safe_emi = (monthly_income * 0.4) - existing_emis
    if max_safe_emi > 0:
        max_eligible = max_safe_emi * tenure_months / (1 + interest_rate * tenure_months / 1200)
    else:
        max_eligible = 0
    
    max_eligible_amount = max(0, max_eligible)
    
    # Recommend optimal tenure
    recommended_tenure = tenure_months
    if emi_ratio > 40:
        recommended_tenure = min(int(tenure_months * 1.25), 360 if loan_type == "home" else 84)
    
    return {
        "status": status,
        "eligible": eligible,
        "reasons": reasons,
        "risk_factors": risk_factors,
        "suggestions": suggestions,
        "max_eligible_amount": round(max_eligible_amount, 2),
        "recommended_tenure": recommended_tenure
    }

# ==================== BUSINESS LOGIC ROUTES ====================

# Test route to verify router is working
@api_router.get("/test", response_model=dict)
async def test_route():
    """Test route to verify router is working"""
    return {"message": "Router is working!", "timestamp": datetime.now(timezone.utc).isoformat()}

# EMI Calculator
@api_router.post("/emi/calculate", response_model=EMICalculation)
async def calculate_emi_route(request: EMIRequest, current_user: dict = Depends(get_current_user)):
    """Calculate EMI with enhanced validation"""
    try:
        result = calculate_emi(request.principal, request.interest_rate, request.tenure_months)
        
        return EMICalculation(
            loan_type=request.loan_type,
            principal=request.principal,
            interest_rate=request.interest_rate,
            tenure_months=request.tenure_months,
            **result
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

# Loan Eligibility
@api_router.post("/loan/eligibility", response_model=EligibilityResponse)
async def check_loan_eligibility(request: EligibilityRequest, current_user: dict = Depends(get_current_user)):
    """Check loan eligibility with comprehensive analysis"""
    try:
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
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Error in eligibility check: {str(e)}")

# What-If Simulator
@api_router.post("/simulate/whatif", response_model=WhatIfResponse)
async def simulate_whatif(request: WhatIfRequest, current_user: dict = Depends(get_current_user)):
    """What-if scenario simulation"""
    try:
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
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Error in simulation: {str(e)}")

# ==================== CREDIT SIMULATION ENDPOINTS ====================

@api_router.post("/credit/impact-simulation", response_model=dict)
async def simulate_credit_impact(
    request_data: dict,
    current_user: dict = Depends(get_current_user)
):
    """
    Simulate the impact of financial decisions on credit score
    """
    try:
        action_type = request_data.get('action_type')
        parameters = request_data.get('parameters', {})
        current_credit_score = request_data.get('current_credit_score', 650)
        user_profile = request_data.get('user_profile', {})
        
        logger.info(f"Credit impact simulation for user {current_user['id']}: {action_type}")
        
        # Calculate impact based on action type
        score_change = 0
        recovery_months = 0
        confidence = 85
        risk_level = "Low"
        
        if action_type == "missed_emi":
            missed_count = parameters.get('missed_count', 1)
            score_change = -15 * missed_count
            recovery_months = missed_count * 6
            risk_level = "High"
            confidence = 90
        elif action_type == "timely_payments":
            payment_months = parameters.get('payment_months', 6)
            score_change = min(25, payment_months * 2)
            recovery_months = 0
            risk_level = "Low"
            confidence = 85
        elif action_type == "credit_utilization":
            current_util = 45  # Assume current utilization
            new_util = parameters.get('new_utilization', 30)
            util_diff = new_util - current_util
            score_change = -util_diff * 0.8
            recovery_months = abs(util_diff) // 20 * 3 + 1
            risk_level = "High" if new_util > 70 else "Low"
        elif action_type == "new_loan":
            loan_type = parameters.get('loan_type', 'personal')
            score_change = -5 if loan_type == 'home' else -15
            recovery_months = 2 if loan_type == 'home' else 4
            risk_level = "Medium"
        elif action_type == "card_closure":
            card_age_years = parameters.get('card_age_years', 3)
            score_change = -card_age_years * 3
            recovery_months = card_age_years * 2
            risk_level = "Medium"
        elif action_type == "loan_prepayment":
            prepayment_amount = parameters.get('prepayment_amount', 100000)
            score_change = min(20, prepayment_amount // 50000)
            recovery_months = 0
            risk_level = "Low"
        elif action_type == "income_change":
            income_change_percent = parameters.get('income_change_percent', 20)
            score_change = 10 if income_change_percent > 0 else -5
            recovery_months = 6 if income_change_percent < 0 else 0
            risk_level = "High" if income_change_percent < -20 else "Low"
        elif action_type == "emi_burden_change":
            emi_change_percent = parameters.get('emi_change_percent', 10)
            score_change = -emi_change_percent * 0.3
            recovery_months = 8 if emi_change_percent > 30 else 2
            risk_level = "High" if emi_change_percent > 30 else "Medium"
        elif action_type == "tenure_change":
            new_tenure_months = parameters.get('new_tenure_months', 36)
            score_change = -5 if new_tenure_months > 36 else 5
            recovery_months = 2
            risk_level = "Low"
        
        # Calculate new score
        new_score = max(300, min(850, current_credit_score + score_change))
        
        # Generate explanation
        explanation = generate_credit_impact_explanation(action_type, parameters, score_change)
        
        # Determine loan eligibility
        before_eligibility = "Eligible" if current_credit_score >= 650 else "Partially Eligible" if current_credit_score >= 600 else "Not Eligible"
        after_eligibility = "Eligible" if new_score >= 650 else "Partially Eligible" if new_score >= 600 else "Not Eligible"
        
        return {
            'success': True,
            'current_score': current_credit_score,
            'predicted_score': new_score,
            'score_change': score_change,
            'confidence_range': {
                'min': max(300, new_score - 15),
                'max': min(850, new_score + 15)
            },
            'confidence_percentage': confidence,
            'risk_level': risk_level,
            'recovery_timeline': recovery_months,
            'loan_eligibility': {
                'before': before_eligibility,
                'after': after_eligibility
            },
            'explanation': explanation,
            'assumptions': [
                "Credit score calculation based on industry-standard models",
                "Individual results may vary based on complete credit history",
                "Timeline estimates are approximate and depend on overall financial behavior",
                "Other factors like payment history and credit mix also influence scores"
            ],
            'detailed_metrics': {
                'max_loan_before': current_credit_score * 500,
                'max_loan_after': new_score * 500,
                'interest_rate_before': 10 if current_credit_score >= 750 else 12 if current_credit_score >= 650 else 15,
                'interest_rate_after': 10 if new_score >= 750 else 12 if new_score >= 650 else 15,
                'risk_level_before': 'LOW' if current_credit_score >= 700 else 'MEDIUM',
                'risk_level_after': 'LOW' if new_score >= 700 else 'MEDIUM'
            },
            'recovery_conditions': [
                "Make all future payments on time",
                "Avoid any additional missed payments", 
                "Consider setting up auto-pay to prevent future misses",
                "Monitor credit report regularly for accuracy"
            ] + (["Consider credit counseling for faster recovery"] if recovery_months > 12 else [])
        }
        
    except Exception as e:
        logger.error(f"Error in credit impact simulation: {e}")
        raise HTTPException(status_code=500, detail="Failed to simulate credit impact")

def generate_credit_impact_explanation(action_type, params, score_change):
    """Generate explanation for credit impact simulation"""
    impact = "positive" if score_change > 0 else "negative" if score_change < 0 else "neutral"
    
    # Format action name for display
    action_names = {
        "missed_emi": "Missed EMI",
        "timely_payments": "Timely Payments", 
        "credit_utilization": "Credit Utilization Change",
        "new_loan": "New Loan Application",
        "card_closure": "Credit Card Closure",
        "loan_prepayment": "Loan Prepayment",
        "income_change": "Income Change",
        "emi_burden_change": "EMI Burden Change",
        "tenure_change": "Loan Tenure Change"
    }
    
    action_display_name = action_names.get(action_type, action_type.replace('_', ' ').title())
    
    explanations = {
        "missed_emi": f"Missing {params.get('missed_count', 1)} EMI payment(s) can significantly damage your credit score as payment history is the most important factor (35% weightage). Each missed payment can reduce your score by 10-20 points.",
        "timely_payments": f"Consistent on-time payments over {params.get('payment_months', 6)} months demonstrates financial responsibility and gradually improves your credit score. Payment history improvements take time but have lasting positive effects.",
        "credit_utilization": f"Changing credit utilization to {params.get('new_utilization', 30)}% affects your credit score as utilization ratio accounts for 30% of the score calculation. Keeping utilization below 30% is generally recommended.",
        "new_loan": f"Taking a new {params.get('loan_type', 'personal')} loan creates a hard inquiry and increases your debt burden temporarily. The impact varies by loan type - home loans typically have less negative impact than personal loans.",
        "card_closure": f"Closing a {params.get('card_age_years', 3)}-year-old credit card reduces your available credit and can impact your credit history length. Older cards contribute more to your credit age.",
        "loan_prepayment": f"Making a prepayment of ₹{params.get('prepayment_amount', 100000):,} demonstrates good financial management and can positively impact your credit score by reducing your debt burden.",
        "income_change": f"A {params.get('income_change_percent', 20)}% change in income affects your debt-to-income ratio, which indirectly influences your creditworthiness and borrowing capacity.",
        "emi_burden_change": f"Changing your EMI burden by {params.get('emi_change_percent', 10)}% affects your debt-to-income ratio. Higher EMI burden can strain your finances and impact credit score.",
        "tenure_change": f"Modifying loan tenure to {params.get('new_tenure_months', 36)} months changes your EMI amount and debt profile, which can have a minor impact on your credit score."
    }
    
    base_explanation = explanations.get(action_type, "This action will impact various factors that contribute to your credit score calculation.")
    return f"**{action_display_name}** typically has a {impact} impact on credit scores. {base_explanation}"


@api_router.post("/credit/ai-insights", response_model=dict)
async def get_credit_improvement_insights(
    request_data: dict,
    current_user: dict = Depends(get_current_user)
):
    """
    Generate AI-powered personalized credit score improvement insights
    Uses GROQ LLM for intelligent recommendations
    """
    try:
        from langchain_groq import ChatGroq
        from langchain_core.messages import SystemMessage, HumanMessage
        
        credit_score = request_data.get('credit_score', 650)
        user_profile = request_data.get('user_profile', {})
        simulation_result = request_data.get('simulation_result', None)
        
        # Extract user financial data
        monthly_income = user_profile.get('monthly_income', 50000)
        monthly_expenses = user_profile.get('monthly_expenses', 25000)
        existing_emis = user_profile.get('existing_emis', 5000)
        age = user_profile.get('age', 30)
        employment_type = user_profile.get('employment_type', 'salaried')
        
        # Calculate key metrics
        emi_to_income_ratio = (existing_emis / monthly_income * 100) if monthly_income > 0 else 0
        savings_rate = ((monthly_income - monthly_expenses - existing_emis) / monthly_income * 100) if monthly_income > 0 else 0
        
        # Build context for AI
        context = f"""
User Financial Profile:
- Credit Score: {credit_score}
- Monthly Income: ₹{monthly_income:,}
- Monthly Expenses: ₹{monthly_expenses:,}
- Existing EMIs: ₹{existing_emis:,}
- EMI-to-Income Ratio: {emi_to_income_ratio:.1f}%
- Savings Rate: {savings_rate:.1f}%
- Age: {age}
- Employment Type: {employment_type}
"""
        
        if simulation_result:
            context += f"""
Recent Simulation:
- Action Taken: {simulation_result.get('action_type', 'N/A')}
- Score Change: {simulation_result.get('score_change', 0)} points
- Predicted Score: {simulation_result.get('predicted_score', credit_score)}
- Risk Level: {simulation_result.get('risk_level', 'N/A')}
"""

        # Initialize GROQ LLM
        llm = ChatGroq(
            api_key=os.environ.get("GROQ_API_KEY"),
            model="llama-3.3-70b-versatile",
            temperature=0.4,
        )
        
        system_prompt = """You are CredWise AI, an expert Indian credit score advisor. Generate personalized, actionable credit improvement insights.

IMPORTANT GUIDELINES:
1. Provide specific, actionable recommendations tailored to the user's profile
2. Focus on these key areas: EMI Discipline, Credit Utilization, Payment History, Credit Mix, Credit Age
3. Use Indian financial context (₹, RBI guidelines, Indian credit bureaus)
4. Be encouraging but realistic about timelines
5. Format response as JSON with the following structure ONLY, no other text:

{
    "overall_assessment": "Brief assessment of current credit health",
    "score_category": "Excellent/Good/Fair/Poor",
    "priority_actions": [
        {
            "category": "EMI Discipline/Credit Utilization/Payment History/Credit Mix/Credit Age",
            "title": "Short action title",
            "description": "Detailed actionable advice",
            "impact": "High/Medium/Low",
            "timeline": "Immediate/1-3 months/3-6 months/6-12 months",
            "expected_score_boost": "5-15 points"
        }
    ],
    "monthly_checklist": [
        "Specific monthly action 1",
        "Specific monthly action 2"
    ],
    "warnings": [
        "Any concerning patterns or things to avoid"
    ],
    "encouragement": "Motivational message based on their situation"
}"""

        user_message = f"""Based on this user's financial profile, provide personalized credit score improvement insights:

{context}

Generate 4-5 priority actions ranked by impact. Be specific with numbers and timelines. Consider their EMI burden of {emi_to_income_ratio:.1f}% and savings rate of {savings_rate:.1f}%.
"""

        messages = [
            SystemMessage(content=system_prompt),
            HumanMessage(content=user_message)
        ]
        
        logger.info(f"Generating AI credit insights for user {current_user['id']}")
        
        response = llm.invoke(messages)
        ai_response = response.content.strip()
        
        # Parse JSON response
        try:
            # Try to extract JSON from the response
            import re
            json_match = re.search(r'\{[\s\S]*\}', ai_response)
            if json_match:
                insights = json.loads(json_match.group())
            else:
                raise ValueError("No JSON found in response")
        except (json.JSONDecodeError, ValueError) as e:
            logger.warning(f"Failed to parse AI response as JSON: {e}")
            # Fallback to structured response
            insights = {
                "overall_assessment": f"Your credit score of {credit_score} indicates {'good' if credit_score >= 700 else 'fair' if credit_score >= 650 else 'needs improvement'} credit health.",
                "score_category": "Good" if credit_score >= 700 else "Fair" if credit_score >= 650 else "Poor",
                "priority_actions": [
                    {
                        "category": "Payment History",
                        "title": "Maintain 100% On-Time Payments",
                        "description": "Set up auto-pay for all EMIs and credit card bills. Payment history is 35% of your score.",
                        "impact": "High",
                        "timeline": "Immediate",
                        "expected_score_boost": "15-25 points in 6 months"
                    },
                    {
                        "category": "Credit Utilization",
                        "title": "Keep Credit Card Usage Below 30%",
                        "description": f"Your current EMI-to-income ratio is {emi_to_income_ratio:.1f}%. Aim to keep total credit utilization under 30%.",
                        "impact": "High",
                        "timeline": "1-3 months",
                        "expected_score_boost": "10-20 points"
                    },
                    {
                        "category": "EMI Discipline",
                        "title": "Optimize Your EMI Burden",
                        "description": f"With ₹{existing_emis:,} in monthly EMIs, consider prepaying high-interest loans if you have surplus savings.",
                        "impact": "Medium",
                        "timeline": "3-6 months",
                        "expected_score_boost": "5-10 points"
                    }
                ],
                "monthly_checklist": [
                    "Pay all bills before due date",
                    "Keep credit card balance under 30% of limit",
                    "Review credit report for errors",
                    "Avoid new credit applications"
                ],
                "warnings": [
                    "Avoid closing old credit cards as it reduces credit history length",
                    "Multiple loan applications in short time can hurt your score"
                ],
                "encouragement": "Every small step counts! Consistent financial discipline will steadily improve your credit score over time."
            }
        
        return {
            "success": True,
            "insights": insights,
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "credit_score": credit_score,
            "profile_summary": {
                "emi_to_income_ratio": round(emi_to_income_ratio, 1),
                "savings_rate": round(savings_rate, 1),
                "monthly_income": monthly_income,
                "existing_emis": existing_emis
            }
        }
        
    except Exception as e:
        logger.error(f"Error generating AI credit insights: {e}")
        # Return helpful fallback even on error
        return {
            "success": False,
            "error": str(e),
            "insights": {
                "overall_assessment": "Unable to generate personalized insights at this time.",
                "priority_actions": [
                    {
                        "category": "Payment History",
                        "title": "Always Pay On Time",
                        "description": "Payment history is the most important factor (35%) in credit scoring.",
                        "impact": "High",
                        "timeline": "Immediate",
                        "expected_score_boost": "15-25 points"
                    }
                ],
                "monthly_checklist": ["Pay all bills on time", "Monitor credit utilization"],
                "warnings": [],
                "encouragement": "Keep up good financial habits for a better credit score!"
            }
        }


@api_router.post("/credit/simulate-month", response_model=SimulateMonthResponse)
async def simulate_monthly_credit_score(
    request_data: SimulateMonthRequest = SimulateMonthRequest(),
    current_user: dict = Depends(get_current_user)
):
    """
    Simulate next month's credit score based on current financial behavior
    
    Purpose: Demonstrate how monthly financial behavior affects credit score over time,
    using a transparent and controlled simulation.
    """
    # FEATURE DISABLED - Credit Score Tracker
    raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="This feature is currently disabled.")
    try:
        # Get user profile
        user_id = request_data.user_id or current_user['id']
        
        # Fetch current user profile
        user_profile = None
        if DATABASE_AVAILABLE:
            try:
                profile_doc = await db.user_profiles.find_one({"user_id": user_id}, {"_id": 0})
                if profile_doc:
                    user_profile = profile_doc
            except Exception as e:
                logger.warning(f"Database read failed: {e}")
        
        # Fallback to file storage
        if not user_profile:
            import json
            profiles_file = ROOT_DIR / 'user_profiles.json'
            try:
                if profiles_file.exists():
                    with open(profiles_file, 'r') as f:
                        profiles_data = json.load(f)
                    if user_id in profiles_data:
                        user_profile = profiles_data[user_id]
            except Exception as e:
                logger.warning(f"File read failed: {e}")
        
        if not user_profile:
            raise HTTPException(status_code=404, detail="User profile not found. Please complete your profile first.")
        
        # Run simulation
        simulation_result = simulate_monthly_credit_behavior(user_profile)
        
        # Generate month string
        next_month = get_next_month_string()
        
        # Create credit score history entry
        history_entry = {
            'id': str(uuid.uuid4()),
            'user_id': user_id,
            'month': next_month,
            'opening_score': simulation_result['opening_score'],
            'emi_status': simulation_result['emi_status'],
            'emi_impact': simulation_result['emi_impact'],
            'utilization_impact': simulation_result['utilization_impact'],
            'net_change': simulation_result['net_change'],
            'closing_score': simulation_result['closing_score'],
            'factors': simulation_result['explanations'],
            'created_at': datetime.now(timezone.utc).isoformat()
        }
        
        # Store in database
        if DATABASE_AVAILABLE:
            try:
                # Use credit_score_history collection for detailed simulation data
                await db.credit_score_history.insert_one(history_entry)
                
                # Also update the main credit_scores collection for compatibility
                credit_entry = {
                    'id': str(uuid.uuid4()),
                    'user_id': user_id,
                    'score': simulation_result['closing_score'],
                    'date': datetime.now(timezone.utc).isoformat(),
                    'factors': {
                        'emi_discipline': simulation_result['emi_status'],
                        'credit_utilization': f"{user_profile.get('credit_utilization_ratio', 30):.1f}%",
                        'net_change': f"{simulation_result['net_change']:+d}",
                        'simulation': 'true'
                    },
                    'reason': f'monthly_simulation_{next_month}'
                }
                await db.credit_scores.insert_one(credit_entry)
                
                # Update user profile with new credit score
                await db.user_profiles.update_one(
                    {"user_id": user_id},
                    {"$set": {
                        "credit_score": simulation_result['closing_score'],
                        "updated_at": datetime.now(timezone.utc).isoformat()
                    }}
                )
                
                logger.info(f"Credit simulation completed for user {user_id}: {simulation_result['opening_score']} -> {simulation_result['closing_score']}")
                
            except Exception as e:
                logger.error(f"Database storage failed: {e}")
                # Continue with response even if storage fails
        else:
            # File-based storage fallback
            import json
            
            # Store in credit score history file
            history_file = ROOT_DIR / 'credit_score_history.json'
            try:
                if history_file.exists():
                    with open(history_file, 'r') as f:
                        history_data = json.load(f)
                else:
                    history_data = {}
                
                if user_id not in history_data:
                    history_data[user_id] = []
                history_data[user_id].append(history_entry)
                
                with open(history_file, 'w') as f:
                    json.dump(history_data, f, indent=2, default=str)
                
            except Exception as e:
                logger.error(f"History file storage failed: {e}")
            
            # Update user profile file
            profiles_file = ROOT_DIR / 'user_profiles.json'
            try:
                if profiles_file.exists():
                    with open(profiles_file, 'r') as f:
                        profiles_data = json.load(f)
                    
                    if user_id in profiles_data:
                        profiles_data[user_id]['credit_score'] = simulation_result['closing_score']
                        profiles_data[user_id]['updated_at'] = datetime.now(timezone.utc).isoformat()
                        
                        with open(profiles_file, 'w') as f:
                            json.dump(profiles_data, f, indent=2, default=str)
                        
            except Exception as e:
                logger.error(f"Profile file update failed: {e}")
        
        # Return simulation response
        return SimulateMonthResponse(
            month=next_month,
            old_score=simulation_result['opening_score'],
            new_score=simulation_result['closing_score'],
            net_change=simulation_result['net_change'],
            emi_status=simulation_result['emi_status'],
            explanations=simulation_result['explanations'],
            financial_snapshot=simulation_result['financial_snapshot']
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error in credit simulation: {e}")
        raise HTTPException(status_code=500, detail="Failed to simulate credit score")

@api_router.get("/credit/history/{user_id}", response_model=list)
async def get_credit_score_history(user_id: str, current_user: dict = Depends(get_current_user)):
    """Get detailed credit score simulation history for user"""
    # FEATURE DISABLED - Credit Score Tracker
    raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="This feature is currently disabled.")
    try:
        history = []
        
        # Try database first
        if DATABASE_AVAILABLE:
            try:
                db_history = await db.credit_score_history.find(
                    {"user_id": current_user['id']}, 
                    {"_id": 0}
                ).sort("created_at", 1).to_list(length=None)
                
                if db_history:
                    history = db_history
                    logger.info(f"Loaded {len(history)} history entries from database for user {current_user['id']}")
            except Exception as e:
                logger.warning(f"Database read failed: {e}")
        
        # Fallback to file storage
        if not history:
            import json
            history_file = ROOT_DIR / 'credit_score_history.json'
            try:
                if history_file.exists():
                    with open(history_file, 'r') as f:
                        history_data = json.load(f)
                    
                    if current_user['id'] in history_data:
                        history = history_data[current_user['id']]
                        # Sort by created_at
                        history.sort(key=lambda x: x.get('created_at', ''))
                        logger.info(f"Loaded credit history from file for user {current_user['id']}")
            except Exception as e:
                logger.warning(f"File read failed: {e}")
        
        return history
        
    except Exception as e:
        logger.error(f"Error getting credit history: {e}")
        raise HTTPException(status_code=500, detail="Failed to get credit history")

# Health check endpoint
@api_router.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "timestamp": datetime.now(timezone.utc),
        "database": "connected" if DATABASE_AVAILABLE else "fallback",
        "ai_models": "loaded" if AI_MODELS_AVAILABLE else "basic_mode"
    }

# ================================
# CREDIT CARD ENDPOINTS
# ================================

@api_router.get("/credit-cards/browse", response_model=dict)
async def browse_credit_cards(current_user: dict = Depends(get_current_user)):
    """Browse real credit card products"""
    # FEATURE DISABLED - Credit Card Finder
    raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="This feature is currently disabled.")
    try:
        import json
        import os
        
        # Load scraped credit cards
        scraped_cards_path = os.path.join(os.path.dirname(__file__), 'scraped_credit_cards.json')
        
        if not os.path.exists(scraped_cards_path):
            return {
                'success': False,
                'error': 'Credit card data not available',
                'cards': [],
                'total_cards': 0
            }
        
        with open(scraped_cards_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        cards = data.get('cards', [])
        
        logger.info(f"Loaded {len(cards)} credit cards for user {current_user['id']}")
        
        return {
            'success': True,
            'cards': cards,
            'total_cards': len(cards),
            'banks_covered': data.get('banks_covered', []),
            'card_types': data.get('card_types', []),
            'scraped_at': data.get('scraped_at')
        }
        
    except Exception as e:
        logger.error(f"Error loading credit cards: {e}")
        return {
            'success': False,
            'error': str(e),
            'cards': [],
            'total_cards': 0
        }

@api_router.post("/credit-cards/ai-analysis", response_model=dict)
async def get_ai_credit_card_analysis(
    request: dict,
    current_user: dict = Depends(get_current_user)
):
    """Get AI analysis and recommendations for credit cards"""
    # FEATURE DISABLED - Credit Card Finder
    raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="This feature is currently disabled.")
    try:
        import json
        import os
        from ai_credit_card_assistant import AICreditCardAssistant
        
        # Load scraped credit cards
        scraped_cards_path = os.path.join(os.path.dirname(__file__), 'scraped_credit_cards.json')
        
        if not os.path.exists(scraped_cards_path):
            return {
                'success': False,
                'error': 'Credit card data not available',
                'analyses': [],
                'recommendation': {}
            }
        
        with open(scraped_cards_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        cards = data.get('cards', [])
        
        # Get user profile
        user_profile = request.get('user_profile', {})
        
        # Add default values if missing
        user_profile.setdefault('monthly_income', 50000)
        user_profile.setdefault('monthly_expenses', 25000)
        user_profile.setdefault('existing_emis', 0)
        user_profile.setdefault('age', 30)
        user_profile.setdefault('credit_score', 650)
        user_profile.setdefault('employment_type', 'salaried')
        user_profile.setdefault('existing_cards', 0)
        
        # Run AI analysis
        assistant = AICreditCardAssistant()
        analyses, recommendation = assistant.analyze_cards_for_user(user_profile, cards)
        
        # Convert to serializable format
        serializable_analyses = []
        for analysis in analyses:
            serializable_analyses.append({
                'card_id': analysis.card_id,
                'bank_name': analysis.bank_name,
                'card_name': analysis.card_name,
                'card_type': analysis.card_type,
                'eligibility_level': analysis.eligibility_level.value,
                'eligibility_probability': round(analysis.eligibility_probability, 3),
                'eligibility_reasons': analysis.eligibility_reasons,
                'recommendation_score': round(analysis.recommendation_score, 1),
                'pros': analysis.pros,
                'cons': analysis.cons,
                'optimal_timing': analysis.optimal_timing,
                'timing_reason': analysis.timing_reason,
                'estimated_credit_limit': analysis.estimated_credit_limit,
                'annual_value': round(analysis.annual_value, 0),
                'confidence_score': round(analysis.confidence_score, 3),
                'spending_match_score': round(analysis.spending_match_score, 3)
            })
        
        serializable_recommendation = {
            'top_recommended': recommendation.top_recommended,
            'avoid_cards': recommendation.avoid_cards,
            'budget_friendly': recommendation.budget_friendly,
            'premium_options': recommendation.premium_options,
            'overall_strategy': recommendation.overall_strategy,
            'key_insights': recommendation.key_insights,
            'next_steps': recommendation.next_steps,
            'spending_optimization': recommendation.spending_optimization
        }
        
        return {
            'success': True,
            'analyses': serializable_analyses,
            'recommendation': serializable_recommendation,
            'total_cards_analyzed': len(analyses),
            'timestamp': datetime.now().isoformat()
        }
        
    except Exception as e:
        logger.error(f"Error in AI credit card analysis: {str(e)}")
        return {
            'success': False,
            'error': str(e),
            'analyses': [],
            'recommendation': None
        }


# ==================== ROUTER REGISTRATION ====================

# Include the API router
app.include_router(api_router)

# Integrate v2 routers
try:
    from api.v2_integration import integrate_v2_routers
    integrate_v2_routers(app)
except ImportError as e:
    logger.warning(f"Could not import v2 integration: {e}")
except Exception as e:
    logger.error(f"Error integrating v2 routers: {e}")


# ==================== ROUTER INTEGRATION ====================

# Include the main API router with all routes
app.include_router(api_router)

# Integrate v2 feature routers
try:
    from api.v2_integration import integrate_v2_routers
    integrate_v2_routers(app)
except Exception as e:
    print(f"⚠️ Could not integrate v2 routers: {e}")

# ==================== SERVER STARTUP ====================

if __name__ == "__main__":
    import uvicorn

    port = int(os.environ.get("PORT", 8000))
    host = os.environ.get("HOST", "127.0.0.1")

    print(f"🚀 Starting CredWise API server on {host}:{port}")
    print(f"📊 Database: {'Connected' if DATABASE_AVAILABLE else 'File-based fallback'}")
    print(f"🤖 AI Models: {'Loaded' if AI_MODELS_AVAILABLE else 'Basic mode'}")
    
    uvicorn.run(
        "server:app",
        host=host,
        port=port,
        reload=True,
        log_level="info"
    )
