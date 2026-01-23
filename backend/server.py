from fastapi import FastAPI, APIRouter, HTTPException, Depends, status, Request
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials, OAuth2PasswordBearer, OAuth2PasswordRequestForm
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field, EmailStr, field_validator
from typing import List, Optional, Dict, Union
import uuid
import time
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
    from ai_models.eligibility_forecasting import eligibility_forecaster, initialize_eligibility_forecaster
    AI_MODELS_AVAILABLE = True
    if IS_PRODUCTION:
        print("SUCCESS: AI models initialized successfully")
except ImportError as e:
    AI_MODELS_AVAILABLE = False
    print(f"WARNING: AI models not available - running in basic mode: {e}")
    print(f"Current working directory: {os.getcwd()}")
    print(f"Python path: {sys.path}")

# Database setup with production handling
try:
    mongo_url = os.environ.get('MONGODB_URL') or os.environ.get('MONGO_URL', 'mongodb://localhost:27017')
    client = AsyncIOMotorClient(mongo_url, serverSelectionTimeoutMS=5000)
    db = client[os.environ.get('DB_NAME', 'credwise')]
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
    from cache_service import init_cache_service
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
api_router = APIRouter(prefix="/api")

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
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class UserProfileCreate(BaseModel):
    name: str = Field(..., min_length=2, max_length=100)
    age: int = Field(..., ge=18, le=100)
    monthly_income: float = Field(..., gt=0, le=10000000)
    monthly_expenses: float = Field(..., ge=0)
    existing_emis: float = Field(default=0, ge=0)
    employment_type: str = Field(..., pattern="^(salaried|self_employed|business_owner|freelancer|student|retired)$")
    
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
                    'employment_stability': 3 if profile_dict.get('employment_type') == 'salaried' else 2,
                    'credit_history_length': max(1, (profile_dict.get('age', 30) - 18) // 2),
                    'payment_history_score': 85,  # Default good score
                    'credit_utilization_ratio': 25,  # Default moderate utilization
                    'debt_to_income_ratio': (profile_dict.get('existing_emis', 0) / profile_dict.get('monthly_income', 50000)) * 100,
                    'loan_amount_ratio': 50  # Default value
                }
                
                # Get AI prediction
                prediction = credit_model.predict_credit_score(credit_data)
                ai_credit_score = int(prediction.get('predicted_score', 650))
                
                # Ensure score is within valid range
                profile_dict['credit_score'] = max(300, min(850, ai_credit_score))
                
                logger.info(f"AI-generated credit score: {profile_dict['credit_score']} for user {current_user['id']}")
                
            except Exception as e:
                logger.warning(f"AI credit scoring failed, using default: {e}")
                # Fallback to rule-based scoring
                income_score = min(100, profile_dict.get('monthly_income', 50000) / 1000)
                debt_ratio = (profile_dict.get('existing_emis', 0) / profile_dict.get('monthly_income', 50000)) * 100
                debt_penalty = max(0, debt_ratio - 30) * 2
                age_bonus = min(20, max(0, profile_dict.get('age', 30) - 25))
                
                calculated_score = 600 + income_score + age_bonus - debt_penalty
                profile_dict['credit_score'] = max(300, min(850, int(calculated_score)))
        else:
            # Simple rule-based credit score calculation
            income_score = min(100, profile_dict.get('monthly_income', 50000) / 1000)
            debt_ratio = (profile_dict.get('existing_emis', 0) / profile_dict.get('monthly_income', 50000)) * 100
            debt_penalty = max(0, debt_ratio - 30) * 2
            age_bonus = min(20, max(0, profile_dict.get('age', 30) - 25))
            
            calculated_score = 600 + income_score + age_bonus - debt_penalty
            profile_dict['credit_score'] = max(300, min(850, int(calculated_score)))
        
        # Store in persistent storage (database or file-based fallback)
        if DATABASE_AVAILABLE:
            try:
                # Store in database (remove _id from response)
                result = await db.user_profiles.insert_one(profile_dict)
                logger.info(f"Profile stored in database for user {current_user['id']}")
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
        credit_entry = {
            'id': str(uuid.uuid4()),
            'user_id': current_user['id'],
            'score': profile_dict['credit_score'],
            'date': datetime.now(timezone.utc).isoformat(),
            'factors': {
                'income_level': 'good' if profile_dict.get('monthly_income', 0) > 50000 else 'moderate',
                'debt_burden': 'low' if (profile_dict.get('existing_emis', 0) / profile_dict.get('monthly_income', 1)) < 0.3 else 'moderate',
                'employment_type': profile_dict.get('employment_type', 'salaried')
            }
        }
        
        if DATABASE_AVAILABLE:
            try:
                await db.credit_scores.insert_one(credit_entry)
            except Exception as e:
                logger.warning(f"Credit score storage failed: {e}")
        
        # Return clean profile data (without MongoDB ObjectId)
        response_data = profile_dict.copy()
        if '_id' in response_data:
            del response_data['_id']  # Remove ObjectId from response
        
        return {
            'success': True,
            'message': 'Profile created successfully',
            'profile': response_data
        }
        
    except Exception as e:
        logger.error(f"Error creating profile: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to create profile: {str(e)}")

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
            mock_scores = [
                {
                    "id": f"score-{i}",
                    "user_id": user_id,
                    "score": 650 + (i * 10),
                    "month": ["Jan", "Feb", "Mar", "Apr", "May", "Jun"][i],
                    "factors": {
                        "payment_history": "Good" if 650 + (i * 10) > 680 else "Fair",
                        "credit_utilization": "Low" if 650 + (i * 10) > 700 else "Medium",
                        "credit_age": "Moderate",
                        "account_mix": "Good",
                        "new_credit": "Low"
                    },
                    "timestamp": (datetime.now(timezone.utc) - timedelta(days=150 - (i * 30))).isoformat()
                }
                for i in range(6)
            ]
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
        
        # Prepare data for credit analysis
        analysis_data = {
            'monthly_income': user_profile.get('monthly_income', 50000),
            'monthly_expenses': user_profile.get('monthly_expenses', 25000),
            'existing_emis': user_profile.get('existing_emis', 5000),
            'age': user_profile.get('age', 30),
            'employment_stability': 3,  # Default value
            'credit_history_length': 5,  # Default value
            'payment_history_score': 85,  # Default value
            'credit_utilization_ratio': 25,  # Default value
            'debt_to_income_ratio': (user_profile.get('existing_emis', 5000) / user_profile.get('monthly_income', 50000)) * 100,
            'loan_amount_ratio': 100  # Default value
        }
        
        # Get credit analysis
        if AI_MODELS_AVAILABLE:
            prediction = credit_model.predict_default_probability(analysis_data)
            risk_level = "Low" if prediction['ensemble'] < 0.1 else "Medium" if prediction['ensemble'] < 0.3 else "High"
        else:
            prediction = {'ensemble': 0.05}
            risk_level = "Low"
        
        return {
            'risk_score': prediction['ensemble'],
            'risk_level': risk_level,
            'credit_factors': {
                'payment_history': 'Good',
                'credit_utilization': 'Low' if analysis_data['credit_utilization_ratio'] < 30 else 'Medium',
                'debt_to_income': 'Good' if analysis_data['debt_to_income_ratio'] < 30 else 'Fair',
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
        return {
            'risk_score': 0.05,
            'risk_level': 'Low',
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

# ==================== COMMUNITY SUPPORT ENDPOINTS ====================

from community_models import *
from community_service import get_community_service
from cache_service import get_cache_service
from fastapi.responses import StreamingResponse
import asyncio
import json
import hashlib

@api_router.get("/community/users/search")
async def search_users_for_mentions(
    q: str,
    current_user: dict = Depends(get_current_user)
):
    """Search users for @mentions in community"""
    try:
        cache = get_cache_service()
        
        # Try to get from cache first
        cached_users = await cache.search_users(q)
        if cached_users:
            return {
                'success': True,
                'users': cached_users,
                'cached': True
            }
        
        # If not in cache, search database
        users_cursor = db.users.find(
            {
                "$or": [
                    {"full_name": {"$regex": q, "$options": "i"}},
                    {"email": {"$regex": q, "$options": "i"}}
                ]
            },
            {"id": 1, "full_name": 1, "email": 1, "is_verified": 1}
        ).limit(10)
        
        users = []
        async for user_doc in users_cursor:
            users.append({
                'id': user_doc['id'],
                'full_name': user_doc.get('full_name', ''),
                'email': user_doc.get('email', ''),
                'is_verified': user_doc.get('is_verified', False)
            })
        
        # Cache the user list for future searches
        if users:
            await cache.cache_user_list(users)
        
        return {
            'success': True,
            'users': users,
            'cached': False
        }
        
    except Exception as e:
        logger.error(f"Error searching users: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@api_router.get("/community/channels", response_model=List[ChannelResponse])
async def get_community_channels(current_user: dict = Depends(get_current_user)):
    """Get all community channels"""
    try:
        service = get_community_service()
        channels = await service.get_all_channels()
        return channels
    except Exception as e:
        logger.error(f"Error getting channels: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@api_router.post("/community/channels", response_model=ChannelResponse)
async def create_community_channel(
    request: CreateChannelRequest,
    current_user: dict = Depends(get_current_user)
):
    """Create a new community channel (admin only)"""
    try:
        # Check if user is admin
        if not current_user.get('is_admin', False):
            raise HTTPException(status_code=403, detail="Admin access required")
        
        service = get_community_service()
        channel = await service.create_channel(request)
        return channel
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Error creating channel: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@api_router.get("/community/channels/{channel_id}/messages", response_model=List[MessageResponse])
async def get_channel_messages(
    channel_id: str,
    limit: int = 50,
    before: Optional[str] = None,
    current_user: dict = Depends(get_current_user)
):
    """Get messages in a channel with caching"""
    try:
        cache = get_cache_service()
        
        # Try cache first (only for recent messages without pagination)
        if not before:
            cached_messages = await cache.get_channel_messages(channel_id)
            if cached_messages:
                return cached_messages
        
        service = get_community_service()
        messages = await service.get_channel_messages(
            channel_id=channel_id,
            limit=min(limit, 100),  # Cap at 100 messages
            before=before,
            current_user_id=current_user['id']
        )
        
        # Cache the messages (only if no pagination)
        if not before and messages:
            message_dicts = [msg.dict() for msg in messages]
            await cache.cache_channel_messages(channel_id, message_dicts)
        
        return messages
    except Exception as e:
        logger.error(f"Error getting messages: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@api_router.post("/community/channels/{channel_id}/messages", response_model=MessageResponse)
async def send_message(
    channel_id: str,
    request: SendMessageRequest,
    current_user: dict = Depends(get_current_user)
):
    """Send a message to a channel"""
    try:
        service = get_community_service()
        cache = get_cache_service()
        
        message = await service.send_message(
            channel_id=channel_id,
            user_id=current_user['id'],
            request=request
        )
        
        # Invalidate channel cache when new message is added
        await cache.invalidate_channel_cache(channel_id)
        
        return message
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Error sending message: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@api_router.get("/community/messages/{message_id}/thread", response_model=ThreadResponse)
async def get_message_thread(
    message_id: str,
    current_user: dict = Depends(get_current_user)
):
    """Get a message thread (parent + replies)"""
    try:
        service = get_community_service()
        thread = await service.get_message_thread(
            message_id=message_id,
            current_user_id=current_user['id']
        )
        if not thread:
            raise HTTPException(status_code=404, detail="Message not found")
        return thread
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting thread: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@api_router.post("/community/messages/{message_id}/reply", response_model=MessageResponse)
async def reply_to_message(
    message_id: str,
    request: ReplyMessageRequest,
    current_user: dict = Depends(get_current_user)
):
    """Reply to a message"""
    try:
        service = get_community_service()
        
        # Get the parent message to find the channel
        thread = await service.get_message_thread(message_id, current_user['id'])
        if not thread:
            raise HTTPException(status_code=404, detail="Message not found")
        
        # Send reply
        reply_request = SendMessageRequest(
            content=request.content,
            parent_message_id=message_id,
            mentions=request.mentions
        )
        
        message = await service.send_message(
            channel_id=thread.parent_message.channel_id,
            user_id=current_user['id'],
            request=reply_request
        )
        return message
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error replying to message: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@api_router.post("/community/messages/{message_id}/vote", response_model=MessageResponse)
async def vote_on_message(
    message_id: str,
    request: VoteMessageRequest,
    current_user: dict = Depends(get_current_user)
):
    """Vote on a message (upvote/downvote)"""
    try:
        service = get_community_service()
        message = await service.vote_message(
            message_id=message_id,
            user_id=current_user['id'],
            vote_type=request.vote_type
        )
        return message
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Error voting on message: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@api_router.get("/community/channels/{channel_id}/sse")
async def community_sse_stream(
    channel_id: str,
    token: Optional[str] = None
):
    """Server-Sent Events stream for real-time updates"""
    
    # Handle authentication for SSE (EventSource doesn't support custom headers)
    current_user = None
    try:
        if token and token != "null":
            # Verify token from query parameter
            payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
            user_id = payload.get("sub")
            if user_id:
                user_doc = await db.users.find_one({"id": user_id})
                if user_doc:
                    current_user = user_doc
        
        if not current_user:
            raise HTTPException(status_code=401, detail="Authentication required")
            
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Token expired")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Invalid token")
    except Exception as e:
        logger.error(f"SSE authentication error: {e}")
        raise HTTPException(status_code=401, detail="Authentication failed")
    
    async def event_stream():
        service = get_community_service()
        queue = await service.add_sse_connection(channel_id)
        
        try:
            # Send initial connection event
            initial_event = {
                "event": "connected",
                "data": {"channel_id": channel_id, "user_id": current_user['id']},
                "timestamp": datetime.now(timezone.utc).isoformat()
            }
            yield f"data: {json.dumps(initial_event)}\n\n"
            
            # Stream events
            while True:
                try:
                    # Wait for event with timeout
                    event_data = await asyncio.wait_for(queue.get(), timeout=30.0)
                    yield event_data
                except asyncio.TimeoutError:
                    # Send keepalive
                    keepalive = {
                        "event": "keepalive",
                        "data": {},
                        "timestamp": datetime.now(timezone.utc).isoformat()
                    }
                    yield f"data: {json.dumps(keepalive)}\n\n"
                except Exception as e:
                    logger.error(f"SSE stream error: {e}")
                    break
        
        except Exception as e:
            logger.error(f"SSE connection error: {e}")
        finally:
            await service.remove_sse_connection(channel_id, queue)
    
    return StreamingResponse(
        event_stream(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "Access-Control-Allow-Origin": "*",
            "Access-Control-Allow-Headers": "Cache-Control"
        }
    )

# ==================== END COMMUNITY ENDPOINTS ====================

@api_router.get("/loans/browse", response_model=dict)
async def browse_real_loans(current_user: dict = Depends(get_current_user)):
    """Browse real loan products from major banks"""
    try:
        import json
        import os
        
        # Load scraped loans
        scraped_loans_path = os.path.join(os.path.dirname(__file__), 'scraped_loans.json')
        
        if not os.path.exists(scraped_loans_path):
            return {
                'success': False,
                'error': 'Loan data not available. Please try again later.',
                'loans': []
            }
        
        with open(scraped_loans_path, 'r', encoding='utf-8') as f:
            loans = json.load(f)
        
        return {
            'success': True,
            'loans': loans,
            'total_loans': len(loans),
            'banks': list(set(loan['bank_name'] for loan in loans)),
            'loan_types': list(set(loan['loan_type'] for loan in loans)),
            'last_updated': loans[0]['scraped_at'] if loans else None
        }
        
    except Exception as e:
        logger.error(f"Error browsing loans: {e}")
        return {
            'success': False,
            'error': str(e),
            'loans': []
        }

@api_router.post("/loans/ai-analysis", response_model=dict)
async def get_ai_loan_analysis(
    request: dict,
    current_user: dict = Depends(get_current_user)
):
    """Get AI analysis and recommendations for real loan products"""
    try:
        import json
        import os
        from ai_loan_assistant import AILoanAssistant
        
        # Load scraped loans
        scraped_loans_path = os.path.join(os.path.dirname(__file__), 'scraped_loans.json')
        
        if not os.path.exists(scraped_loans_path):
            return {
                'success': False,
                'error': 'Loan data not available',
                'analyses': [],
                'recommendation': {}
            }
        
        with open(scraped_loans_path, 'r', encoding='utf-8') as f:
            scraped_loans = json.load(f)
        
        # Get user profile
        user_profile = request.get('user_profile', {})
        
        # Add default values if missing
        user_profile.setdefault('monthly_income', 50000)
        user_profile.setdefault('monthly_expenses', 25000)
        user_profile.setdefault('existing_emis', 0)
        user_profile.setdefault('age', 30)
        user_profile.setdefault('credit_score', 650)
        user_profile.setdefault('employment_type', 'salaried')
        user_profile.setdefault('income_growth_rate', 0.08)
        user_profile.setdefault('credit_score_trend', 2)
        
        # Run AI analysis
        assistant = AILoanAssistant()
        analyses, recommendation = assistant.analyze_loans_for_user(user_profile, scraped_loans)
        
        # Convert to serializable format
        serializable_analyses = []
        for analysis in analyses:
            serializable_analyses.append({
                'loan_id': analysis.loan_id,
                'bank_name': analysis.bank_name,
                'product_name': analysis.product_name,
                'loan_type': analysis.loan_type,
                'eligibility_level': analysis.eligibility_level.value,
                'eligibility_probability': round(analysis.eligibility_probability, 3),
                'eligibility_reasons': analysis.eligibility_reasons,
                'recommendation_score': round(analysis.recommendation_score, 1),
                'pros': analysis.pros,
                'cons': analysis.cons,
                'optimal_timing': analysis.optimal_timing,
                'timing_reason': analysis.timing_reason,
                'probability_in_3_months': round(analysis.probability_in_3_months, 3),
                'probability_in_6_months': round(analysis.probability_in_6_months, 3),
                'probability_in_12_months': round(analysis.probability_in_12_months, 3),
                'improvement_suggestions': analysis.improvement_suggestions,
                'estimated_approval_amount': round(analysis.estimated_approval_amount, 0),
                'confidence_score': round(analysis.confidence_score, 3)
            })
        
        serializable_recommendation = {
            'recommended_loans': recommendation.recommended_loans,
            'avoid_loans': recommendation.avoid_loans,
            'wait_for_loans': recommendation.wait_for_loans,
            'overall_strategy': recommendation.overall_strategy,
            'key_insights': recommendation.key_insights,
            'next_steps': recommendation.next_steps
        }
        
        return {
            'success': True,
            'analyses': serializable_analyses,
            'recommendation': serializable_recommendation,
            'total_analyzed': len(analyses),
            'analysis_timestamp': datetime.now(timezone.utc).isoformat(),
            'user_id': current_user['id']
        }
        
    except Exception as e:
        logger.error(f"Error in AI loan analysis: {e}")
        return {
            'success': False,
            'error': str(e),
            'analyses': [],
            'recommendation': {}
        }

@api_router.post("/loans/refresh-data", response_model=dict)
async def refresh_loan_data(current_user: dict = Depends(get_current_user)):
    """Refresh loan data by running the scraper (admin only)"""
    try:
        # Check if user is admin (you can implement proper admin check)
        if current_user.get('email') != 'admin@credwise.com':
            raise HTTPException(status_code=403, detail="Admin access required")
        
        from loan_scraper import LoanScraper
        
        scraper = LoanScraper()
        loans = scraper.scrape_all_banks()
        
        if loans:
            scraper.save_to_json(loans, 'scraped_loans.json')
            return {
                'success': True,
                'message': f'Successfully refreshed {len(loans)} loan products',
                'total_loans': len(loans),
                'timestamp': datetime.now(timezone.utc).isoformat()
            }
        else:
            return {
                'success': False,
                'error': 'No loans could be scraped',
                'total_loans': 0
            }
            
    except Exception as e:
        logger.error(f"Error refreshing loan data: {e}")
        return {
            'success': False,
            'error': str(e)
        }

# ==================== END REAL LOAN ENDPOINTS ====================

@api_router.post("/ai/eligibility-forecast", response_model=dict)
async def get_eligibility_forecast(
    request: EligibilityForecastRequest, 
    current_user: dict = Depends(get_current_user)
):
    """Get smart eligibility forecasting for multiple loan types and time horizons"""
    try:
        if not AI_MODELS_AVAILABLE:
            # Fallback response when AI models are not available
            return {
                'success': False,
                'error': 'AI models are currently unavailable. Please try again later.',
                'forecasts': [],
                'total_forecasts': 0,
                'analysis_timestamp': datetime.now(timezone.utc).isoformat(),
                'fallback_mode': True
            }
        
        # Check cache first
        cache = get_cache_service()
        import hashlib
        import json
        
        # Create cache key from user profile and request parameters
        cache_data = {
            'user_profile': request.user_profile,
            'loan_types': request.loan_types,
            'horizons': request.horizons,
            'user_id': current_user['id']
        }
        cache_key = hashlib.md5(json.dumps(cache_data, sort_keys=True).encode()).hexdigest()
        
        # Try to get from cache
        cached_result = await cache.get_ai_prediction(cache_key)
        if cached_result:
            cached_result['cached'] = True
            return cached_result
        
        from ai_models.eligibility_forecasting import eligibility_forecaster, LoanType, ForecastHorizon
        
        # Convert string loan types to enum
        loan_types = None
        if request.loan_types:
            loan_types = []
            for lt in request.loan_types:
                try:
                    loan_types.append(LoanType(lt))
                except ValueError:
                    logger.warning(f"Invalid loan type: {lt}")
        
        # Convert horizons to enum
        horizons = None
        if request.horizons:
            horizons = []
            for h in request.horizons:
                try:
                    horizons.append(ForecastHorizon(h))
                except ValueError:
                    logger.warning(f"Invalid horizon: {h}")
        
        # Add default temporal features if missing
        user_profile = request.user_profile.copy()
        user_profile.setdefault('income_growth_rate', 0.08)  # 8% annual growth
        user_profile.setdefault('expense_trend', 0.05)       # 5% annual growth
        user_profile.setdefault('emi_reduction_timeline', 0) # No EMI reduction planned
        user_profile.setdefault('credit_score_trend', 2)     # 2 points per month
        user_profile.setdefault('market_rate_trend', -0.1)   # Slight decline
        user_profile.setdefault('seasonal_factor', 0)
        user_profile.setdefault('employment_stability', 2)   # 2 years
        user_profile.setdefault('credit_history_length', 5)  # 5 years
        user_profile.setdefault('payment_history_score', 85) # 85/100
        user_profile.setdefault('credit_utilization_ratio', 25) # 25%
        
        # Calculate debt-to-income ratio if missing
        if 'debt_to_income_ratio' not in user_profile:
            existing_emis = user_profile.get('existing_emis', 0)
            monthly_income = user_profile.get('monthly_income', 50000)
            user_profile['debt_to_income_ratio'] = (existing_emis / monthly_income) * 100 if monthly_income > 0 else 0
        
        # Get forecasts
        forecasts = eligibility_forecaster.predict_eligibility_forecast(
            user_profile, loan_types, horizons
        )
        
        # Convert to serializable format
        serializable_forecasts = []
        for forecast in forecasts:
            serializable_forecasts.append({
                'loan_type': forecast.loan_type.value,
                'horizon_months': forecast.horizon_months,
                'eligibility_probability': round(forecast.eligibility_probability, 3),
                'eligibility_status': forecast.eligibility_status.value,
                'max_loan_amount': round(forecast.max_loan_amount, 0),
                'estimated_interest_rate': round(forecast.estimated_interest_rate, 2),
                'confidence_score': round(forecast.confidence_score, 3),
                'key_factors': forecast.key_factors,
                'improvement_potential': round(forecast.improvement_potential, 3)
            })
        
        result = {
            'success': True,
            'forecasts': serializable_forecasts,
            'total_forecasts': len(serializable_forecasts),
            'analysis_timestamp': datetime.now(timezone.utc).isoformat(),
            'user_id': current_user['id'],
            'cached': False
        }
        
        # Cache the result
        await cache.cache_ai_prediction(cache_key, result)
        
        return result
        
    except Exception as e:
        logger.error(f"Error in eligibility forecasting: {e}")
        return {
            'success': False,
            'error': str(e),
            'forecasts': [],
            'total_forecasts': 0,
            'analysis_timestamp': datetime.now(timezone.utc).isoformat()
        }

@api_router.post("/ai/optimal-timing", response_model=dict)
async def get_optimal_timing(
    request: OptimalTimingRequest,
    current_user: dict = Depends(get_current_user)
):
    """Get optimal timing recommendations for loan applications"""
    try:
        from ai_models.eligibility_forecasting import eligibility_forecaster, LoanType
        
        # Convert string loan types to enum
        loan_types = None
        if request.loan_types:
            loan_types = []
            for lt in request.loan_types:
                try:
                    loan_types.append(LoanType(lt))
                except ValueError:
                    logger.warning(f"Invalid loan type: {lt}")
        
        # Add default temporal features
        user_profile = request.user_profile.copy()
        user_profile.setdefault('income_growth_rate', 0.08)
        user_profile.setdefault('expense_trend', 0.05)
        user_profile.setdefault('emi_reduction_timeline', 0)
        user_profile.setdefault('credit_score_trend', 2)
        user_profile.setdefault('market_rate_trend', -0.1)
        user_profile.setdefault('seasonal_factor', 0)
        user_profile.setdefault('employment_stability', 2)
        user_profile.setdefault('credit_history_length', 5)
        user_profile.setdefault('payment_history_score', 85)
        user_profile.setdefault('credit_utilization_ratio', 25)
        
        if 'debt_to_income_ratio' not in user_profile:
            existing_emis = user_profile.get('existing_emis', 0)
            monthly_income = user_profile.get('monthly_income', 50000)
            user_profile['debt_to_income_ratio'] = (existing_emis / monthly_income) * 100 if monthly_income > 0 else 0
        
        # Get optimal timing
        optimal_timings = eligibility_forecaster.find_optimal_timing(user_profile, loan_types)
        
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
            'analysis_timestamp': datetime.now(timezone.utc).isoformat(),
            'user_id': current_user['id']
        }
        
    except Exception as e:
        logger.error(f"Error in optimal timing analysis: {e}")
        return {
            'success': False,
            'error': str(e),
            'optimal_timings': [],
            'total_recommendations': 0,
            'analysis_timestamp': datetime.now(timezone.utc).isoformat()
        }

@api_router.post("/ai/improvement-paths", response_model=dict)
async def get_improvement_paths(
    request: ImprovementPathRequest,
    current_user: dict = Depends(get_current_user)
):
    """Get actionable improvement paths for better loan eligibility"""
    try:
        from ai_models.eligibility_forecasting import eligibility_forecaster, LoanType
        
        # Convert string to enum
        try:
            target_loan_type = LoanType(request.target_loan_type)
        except ValueError:
            raise HTTPException(status_code=400, detail=f"Invalid loan type: {request.target_loan_type}")
        
        # Add default temporal features
        user_profile = request.user_profile.copy()
        user_profile.setdefault('income_growth_rate', 0.08)
        user_profile.setdefault('expense_trend', 0.05)
        user_profile.setdefault('emi_reduction_timeline', 0)  # Add missing field
        user_profile.setdefault('credit_score_trend', 2)
        user_profile.setdefault('employment_stability', 2)
        user_profile.setdefault('credit_history_length', 5)
        user_profile.setdefault('payment_history_score', 85)
        user_profile.setdefault('credit_utilization_ratio', 25)
        
        if 'debt_to_income_ratio' not in user_profile:
            existing_emis = user_profile.get('existing_emis', 0)
            monthly_income = user_profile.get('monthly_income', 50000)
            user_profile['debt_to_income_ratio'] = (existing_emis / monthly_income) * 100 if monthly_income > 0 else 0
        
        # Get improvement paths
        improvement_paths = eligibility_forecaster.generate_improvement_paths(
            user_profile, target_loan_type, request.target_horizon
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
            'target_loan_type': request.target_loan_type,
            'target_horizon': request.target_horizon,
            'improvement_paths': serializable_paths,
            'total_paths': len(serializable_paths),
            'analysis_timestamp': datetime.now(timezone.utc).isoformat(),
            'user_id': current_user['id']
        }
        
    except Exception as e:
        logger.error(f"Error in improvement paths analysis: {e}")
        return {
            'success': False,
            'error': str(e),
            'improvement_paths': [],
            'total_paths': 0,
            'analysis_timestamp': datetime.now(timezone.utc).isoformat()
        }

@api_router.post("/ai/what-if-scenarios", response_model=dict)
async def analyze_what_if_scenarios(
    request: WhatIfScenarioRequest,
    current_user: dict = Depends(get_current_user)
):
    """Analyze what-if scenarios for financial changes"""
    try:
        from ai_models.eligibility_forecasting import eligibility_forecaster
        
        # Add default temporal features to base profile
        user_profile = request.user_profile.copy()
        user_profile.setdefault('income_growth_rate', 0.08)
        user_profile.setdefault('expense_trend', 0.05)
        user_profile.setdefault('emi_reduction_timeline', 0)  # Add missing field
        user_profile.setdefault('credit_score_trend', 2)
        user_profile.setdefault('employment_stability', 2)
        user_profile.setdefault('credit_history_length', 5)
        user_profile.setdefault('payment_history_score', 85)
        user_profile.setdefault('credit_utilization_ratio', 25)
        
        if 'debt_to_income_ratio' not in user_profile:
            existing_emis = user_profile.get('existing_emis', 0)
            monthly_income = user_profile.get('monthly_income', 50000)
            user_profile['debt_to_income_ratio'] = (existing_emis / monthly_income) * 100 if monthly_income > 0 else 0
        
        # Analyze scenarios
        what_if_results = eligibility_forecaster.analyze_what_if_scenarios(user_profile, request.scenarios)
        
        # Convert to serializable format
        serializable_results = []
        for result in what_if_results:
            serializable_forecasts = []
            for forecast in result.forecasts:
                serializable_forecasts.append({
                    'loan_type': forecast.loan_type.value,
                    'horizon_months': forecast.horizon_months,
                    'eligibility_probability': round(forecast.eligibility_probability, 3),
                    'eligibility_status': forecast.eligibility_status.value,
                    'max_loan_amount': round(forecast.max_loan_amount, 0),
                    'estimated_interest_rate': round(forecast.estimated_interest_rate, 2),
                    'confidence_score': round(forecast.confidence_score, 3)
                })
            
            serializable_results.append({
                'scenario_name': result.scenario_name,
                'changes': result.changes,
                'forecasts': serializable_forecasts,
                'improvement_summary': result.improvement_summary
            })
        
        return {
            'success': True,
            'scenarios': serializable_results,
            'total_scenarios': len(serializable_results),
            'analysis_timestamp': datetime.now(timezone.utc).isoformat(),
            'user_id': current_user['id']
        }
        
    except Exception as e:
        logger.error(f"Error in what-if scenario analysis: {e}")
        return {
            'success': False,
            'error': str(e),
            'scenarios': [],
            'total_scenarios': 0,
            'analysis_timestamp': datetime.now(timezone.utc).isoformat()
        }

@api_router.post("/ai/comprehensive-forecasting-analysis", response_model=dict)
async def get_comprehensive_forecasting_analysis(
    request: ForecastingAnalysisRequest,
    current_user: dict = Depends(get_current_user)
):
    """Get comprehensive forecasting analysis combining all forecasting features"""
    try:
        # Check cache first
        cache = get_cache_service()
        import hashlib
        import json
        
        # Create cache key from user profile and request parameters
        cache_data = {
            'user_profile': request.user_profile,
            'user_id': current_user['id'],
            'endpoint': 'comprehensive_forecasting'
        }
        cache_key = hashlib.md5(json.dumps(cache_data, sort_keys=True).encode()).hexdigest()
        
        # Try to get from cache
        cached_result = await cache.get_ai_prediction(cache_key)
        if cached_result:
            cached_result['cached'] = True
            return cached_result
        
        from ai_models.eligibility_forecasting import eligibility_forecaster, LoanType, ForecastHorizon
        
        # Add default temporal features
        user_profile = request.user_profile.copy()
        user_profile.setdefault('income_growth_rate', 0.08)
        user_profile.setdefault('expense_trend', 0.05)
        user_profile.setdefault('credit_score_trend', 2)
        user_profile.setdefault('employment_stability', 2)
        user_profile.setdefault('credit_history_length', 5)
        user_profile.setdefault('payment_history_score', 85)
        user_profile.setdefault('credit_utilization_ratio', 25)
        
        if 'debt_to_income_ratio' not in user_profile:
            existing_emis = user_profile.get('existing_emis', 0)
            monthly_income = user_profile.get('monthly_income', 50000)
            user_profile['debt_to_income_ratio'] = (existing_emis / monthly_income) * 100 if monthly_income > 0 else 0
        
        # Get all forecasting data
        forecasts = eligibility_forecaster.predict_eligibility_forecast(user_profile)
        optimal_timings = eligibility_forecaster.find_optimal_timing(user_profile)
        
        # Get improvement paths for the most relevant loan type
        best_loan_type = max(forecasts, key=lambda f: f.eligibility_probability).loan_type
        improvement_paths = eligibility_forecaster.generate_improvement_paths(user_profile, best_loan_type, 6)
        
        # Convert to serializable format
        serializable_forecasts = []
        for forecast in forecasts:
            serializable_forecasts.append({
                'loan_type': forecast.loan_type.value,
                'horizon_months': forecast.horizon_months,
                'eligibility_probability': round(forecast.eligibility_probability, 3),
                'eligibility_status': forecast.eligibility_status.value,
                'max_loan_amount': round(forecast.max_loan_amount, 0),
                'estimated_interest_rate': round(forecast.estimated_interest_rate, 2),
                'confidence_score': round(forecast.confidence_score, 3),
                'key_factors': forecast.key_factors,
                'improvement_potential': round(forecast.improvement_potential, 3)
            })
        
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
        
        # Generate summary insights
        best_opportunities = [f for f in forecasts if f.eligibility_probability > 0.7]
        immediate_actions = [p for p in improvement_paths if p.timeline_months <= 3]
        
        result = {
            'success': True,
            'analysis_type': request.analysis_type,
            'user_profile_summary': {
                'monthly_income': user_profile.get('monthly_income'),
                'credit_score': user_profile.get('credit_score'),
                'debt_to_income_ratio': round(user_profile.get('debt_to_income_ratio', 0), 1),
                'employment_stability': user_profile.get('employment_stability')
            },
            'forecasts': serializable_forecasts,
            'optimal_timings': serializable_timings,
            'improvement_paths': serializable_paths,
            'summary_insights': {
                'best_loan_opportunities': len(best_opportunities),
                'immediate_improvement_actions': len(immediate_actions),
                'overall_financial_health': 'Good' if user_profile.get('credit_score', 650) > 700 else 'Fair',
                'recommended_focus': best_loan_type.value if best_loan_type else 'personal_loan'
            },
            'analysis_timestamp': datetime.now(timezone.utc).isoformat(),
            'user_id': current_user['id'],
            'cached': False
        }
        
        # Cache the result
        await cache.cache_ai_prediction(cache_key, result)
        
        return result
        
    except Exception as e:
        logger.error(f"Error in comprehensive forecasting analysis: {e}")
        return {
            'success': False,
            'error': str(e),
            'analysis_timestamp': datetime.now(timezone.utc).isoformat()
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
        
        if not new_score or not (300 <= new_score <= 850):
            raise HTTPException(status_code=400, detail="Credit score must be between 300 and 850")
        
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

# ==================== BUSINESS LOGIC FUNCTIONS ====================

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
            'total_analyzed': len(analyses),
            'analysis_timestamp': datetime.now(timezone.utc).isoformat(),
            'user_id': current_user['id']
        }
        
    except Exception as e:
        logger.error(f"Error in AI credit card analysis: {e}")
        return {
            'success': False,
            'error': str(e),
            'analyses': [],
            'recommendation': {}
        }

@api_router.post("/credit-cards/refresh-data", response_model=dict)
async def refresh_credit_card_data(current_user: dict = Depends(get_current_user)):
    """Refresh credit card data by running the scraper (admin only)"""
    try:
        # Check if user is admin (you can implement proper admin check)
        if current_user.get('email') != 'admin@credwise.com':
            raise HTTPException(status_code=403, detail="Admin access required")
        
        from credit_card_scraper import CreditCardScraper
        
        # Run scraper
        scraper = CreditCardScraper()
        cards = scraper.scrape_all_banks()
        
        # Save to file
        filepath = scraper.save_to_file()
        
        if cards:
            return {
                'success': True,
                'message': f'Successfully refreshed {len(cards)} credit card products',
                'total_cards': len(cards),
                'banks_covered': len(set(card['bank_name'] for card in cards)),
                'timestamp': datetime.now(timezone.utc).isoformat()
            }
        else:
            return {
                'success': False,
                'error': 'No credit cards could be scraped',
                'total_cards': 0
            }
            
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error refreshing credit card data: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to refresh credit card data: {str(e)}")

# ==================== APP CONFIGURATION ====================

app.include_router(api_router)

# CORS configuration
cors_origins = [origin.strip() for origin in os.environ.get('CORS_ORIGINS', 'http://localhost:3000,http://localhost:3001').split(',')]
print(f"🌐 CORS Origins loaded: {cors_origins}")
print(f"🔧 CORS_ORIGINS env var: {os.environ.get('CORS_ORIGINS', 'NOT SET')}")

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=cors_origins,
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["*"],
)