# Backend Development Rules - CredWise API

## 🚨 CRITICAL RULES - NEVER BREAK THESE

### 1. Authentication & Security Rules

#### JWT Authentication (`server.py`)

- **NEVER** change JWT token structure without updating frontend
- **ALWAYS** maintain these exact token fields:
  ```python
  {
    "sub": user_email,
    "exp": expiration_timestamp,
    "type": "access" | "refresh"
  }
  ```
- **NEVER** expose JWT secret key in logs or responses
- **ALWAYS** validate token expiration and signature
- **NEVER** accept tokens without proper validation
- **ALWAYS** implement rate limiting for auth endpoints

#### Password Security

- **NEVER** store plain text passwords
- **ALWAYS** use bcrypt for password hashing
- **NEVER** log passwords or hashes
- **ALWAYS** implement account lockout after failed attempts
- **NEVER** allow weak passwords (enforce validation)

#### User Model Structure

- **NEVER** change core user fields without migration:
  ```python
  {
    "id": str,
    "email": str,
    "hashed_password": str,
    "full_name": str,
    "is_active": bool,
    "is_verified": bool,
    "is_admin": bool,
    "created_at": datetime,
    "last_login": datetime,
    "login_attempts": int,
    "locked_until": datetime
  }
  ```
- **ALWAYS** validate email format and uniqueness
- **NEVER** expose sensitive fields in API responses

### 2. API Endpoint Rules

#### Route Structure - NEVER CHANGE THESE PATHS

```python
# Authentication Routes
POST /api/auth/signup
POST /api/auth/login
POST /api/auth/refresh
GET  /api/auth/me
POST /api/auth/change-password
POST /api/auth/logout
GET  /api/auth/validate-email/{email}
POST /api/auth/validate-password

# User Profile Routes
POST /api/user/profile
GET  /api/user/profiles
PUT  /api/user/profile/{profile_id}

# Credit Score Routes
GET  /api/credit/score/{user_id}
POST /api/admin/set-credit-score

# AI Routes
POST /api/ai/personalized-recommendations
POST /api/ai/credit-analysis
POST /api/ai/loan-product-recommendations
GET  /api/ai/market-intelligence

# Business Logic Routes
POST /api/emi/calculate
POST /api/loan/eligibility
POST /api/simulate/whatif

# Admin Routes
GET  /api/admin/user-profiles
POST /api/admin/set-credit-score

# Health Check
GET  /api/health
GET  /api/test
```

#### Response Format - ALWAYS MAINTAIN

```python
# Success Response
{
  "message": str,
  "data": any,
  "timestamp": str (ISO format)
}

# Error Response
{
  "detail": str,
  "error_code": str (optional),
  "timestamp": str (ISO format)
}

# Authentication Response
{
  "access_token": str,
  "refresh_token": str,
  "token_type": "bearer",
  "expires_in": int,
  "user": UserObject
}
```

### 3. Database Rules

#### MongoDB Collections - NEVER CHANGE STRUCTURE

```python
# users collection
{
  "_id": ObjectId,
  "id": str,
  "email": str,
  "hashed_password": str,
  "full_name": str,
  "is_active": bool,
  "is_verified": bool,
  "is_admin": bool,
  "created_at": str (ISO),
  "last_login": str (ISO),
  "login_attempts": int,
  "locked_until": str (ISO)
}

# user_profiles collection
{
  "_id": ObjectId,
  "id": str,
  "user_id": str,
  "name": str,
  "email": str,
  "age": int,
  "monthly_income": float,
  "monthly_expenses": float,
  "existing_emis": float,
  "employment_type": str,
  "credit_score": int,
  "created_at": str (ISO),
  "updated_at": str (ISO)
}

# credit_scores collection
{
  "_id": ObjectId,
  "id": str,
  "user_id": str,
  "score": int,
  "date": str (ISO),
  "factors": dict,
  "reason": str (optional)
}
```

#### Database Operations

- **NEVER** perform operations without error handling
- **ALWAYS** use async/await for database operations
- **NEVER** expose MongoDB ObjectIds in API responses
- **ALWAYS** implement fallback to file storage
- **NEVER** perform bulk operations without confirmation
- **ALWAYS** validate data before database insertion

### 4. AI/ML Model Rules

#### Credit Scoring Model (`ai_models/credit_scoring_model.py`)

- **NEVER** change model input features without retraining:
  ```python
  [
    'monthly_income', 'monthly_expenses', 'existing_emis', 'age',
    'employment_stability', 'credit_history_length', 'payment_history_score',
    'credit_utilization_ratio', 'debt_to_income_ratio', 'loan_amount_ratio'
  ]
  ```
- **ALWAYS** validate input data before prediction
- **NEVER** return raw model outputs without post-processing
- **ALWAYS** ensure credit scores are between 300-900
- **NEVER** expose model internals in API responses

#### Recommendation Engine (`ai_models/recommendation_engine.py`)

- **NEVER** change recommendation types without updating frontend:
  ```python
  RecommendationType = {
    "credit_improvement",
    "loan_optimization",
    "financial_planning",
    "risk_mitigation"
  }
  ```
- **ALWAYS** return recommendations in consistent format
- **NEVER** generate recommendations without user context
- **ALWAYS** prioritize recommendations by impact and urgency

#### Model Loading and Initialization

- **NEVER** fail startup if AI models can't load
- **ALWAYS** provide fallback recommendations
- **NEVER** expose model training data
- **ALWAYS** handle model prediction errors gracefully

### 5. Data Validation Rules

#### Pydantic Models - NEVER CHANGE CORE STRUCTURE

```python
# UserSignup
{
  email: EmailStr,
  password: str (min 8, max 128),
  full_name: str (min 2, max 100),
  confirm_password: str
}

# UserProfileCreate
{
  name: str (min 2, max 100),
  age: int (18-100),
  monthly_income: float (>0, <=10M),
  monthly_expenses: float (>=0),
  existing_emis: float (>=0),
  employment_type: str (enum)
}

# EMIRequest
{
  principal: float (>0),
  interest_rate: float (>0),
  tenure_months: int (>0),
  loan_type: str
}
```

#### Input Validation

- **NEVER** trust user input without validation
- **ALWAYS** sanitize string inputs
- **NEVER** allow SQL injection (use parameterized queries)
- **ALWAYS** validate numeric ranges
- **NEVER** accept negative values for financial amounts
- **ALWAYS** validate email formats

### 6. Error Handling Rules

#### Exception Handling

- **NEVER** let exceptions crash the server
- **ALWAYS** log errors with appropriate level
- **NEVER** expose internal error details to users
- **ALWAYS** return consistent error responses
- **NEVER** ignore database connection errors
- **ALWAYS** implement circuit breaker for external services

#### HTTP Status Codes - ALWAYS USE CORRECT CODES

```python
200: Success
201: Created
400: Bad Request (validation errors)
401: Unauthorized (authentication required)
403: Forbidden (insufficient permissions)
404: Not Found
409: Conflict (duplicate data)
422: Unprocessable Entity (validation failed)
423: Locked (account locked)
500: Internal Server Error
```

### 7. Environment Configuration Rules

#### Environment Variables - NEVER HARDCODE

```python
# Required Environment Variables
MONGODB_URL or MONGO_URL
JWT_SECRET_KEY
CORS_ORIGINS
ACCESS_TOKEN_EXPIRE_MINUTES
REFRESH_TOKEN_EXPIRE_DAYS
DB_NAME
RENDER (production flag)
```

#### Configuration Loading

- **NEVER** commit secrets to version control
- **ALWAYS** provide default values for optional configs
- **NEVER** start server with missing critical configs
- **ALWAYS** validate environment variables on startup
- **NEVER** log sensitive configuration values

### 8. CORS and Security Rules

#### CORS Configuration

- **NEVER** use wildcard (\*) for production CORS
- **ALWAYS** specify exact frontend origins
- **NEVER** allow credentials with wildcard origins
- **ALWAYS** validate CORS_ORIGINS environment variable

#### Security Headers

- **NEVER** disable security middleware
- **ALWAYS** implement rate limiting
- **NEVER** expose server information
- **ALWAYS** use HTTPS in production
- **NEVER** allow XSS vulnerabilities

### 9. Business Logic Rules

#### EMI Calculations

- **NEVER** change EMI formula without testing:
  ```python
  emi = principal * monthly_rate * (1 + monthly_rate)^tenure / ((1 + monthly_rate)^tenure - 1)
  ```
- **ALWAYS** validate calculation inputs
- **NEVER** return negative EMI values
- **ALWAYS** round financial calculations to 2 decimals

#### Loan Eligibility

- **NEVER** change eligibility criteria without documentation
- **ALWAYS** maintain these core rules:
  - EMI should not exceed 40% of income
  - Minimum credit score requirements
  - Age and employment validation
- **NEVER** approve loans without proper validation

#### Credit Score Management

- **NEVER** allow credit scores outside 300-900 range
- **ALWAYS** log credit score changes
- **NEVER** allow unauthorized score modifications
- **ALWAYS** maintain score history

### 10. Logging and Monitoring Rules

#### Logging Standards

- **NEVER** log sensitive data (passwords, tokens)
- **ALWAYS** use appropriate log levels:
  ```python
  DEBUG: Development debugging
  INFO: General information
  WARNING: Potential issues
  ERROR: Error conditions
  CRITICAL: Critical failures
  ```
- **NEVER** log user personal data
- **ALWAYS** include request IDs for tracing

#### Performance Monitoring

- **NEVER** ignore slow database queries
- **ALWAYS** monitor API response times
- **NEVER** let memory usage grow unbounded
- **ALWAYS** implement health checks

### 11. Credit Score Simulation Rules

#### Month Format Consistency (`server.py`)

- **NEVER** change month format without updating frontend compatibility
- **ALWAYS** use short month names ("Jan", "Feb", "Mar") for consistency:
  ```python
  def get_next_month_string() -> str:
      """Generate next month string in short format (Jan, Feb, etc.)"""
      # ALWAYS return format: "Jan", "Feb", "Mar", etc.
      return next_month.strftime("%b")
  ```
- **NEVER** mix different month formats in the same API
- **ALWAYS** include `month` field in all credit score entries
- **NEVER** return credit entries without month information

#### Credit Score History Structure

- **ALWAYS** maintain consistent credit score entry format:
  ```python
  {
    "id": str,
    "user_id": str,
    "score": int (300-900),
    "month": str ("Jan", "Feb", etc.),  # REQUIRED
    "date": str (ISO format),
    "factors": dict,
    "reason": str (optional)
  }
  ```
- **NEVER** create credit entries without month field
- **ALWAYS** validate month format before storage
- **NEVER** allow inconsistent date/month combinations

#### Simulation Endpoint Rules (`/api/credit/simulate-month`)

- **ALWAYS** return simulation results in this exact format:
  ```python
  {
    "month": str,  # Short format: "Feb", "Mar"
    "old_score": int,
    "new_score": int,
    "net_change": int,
    "emi_status": str,  # "PAID", "PARTIALLY_PAID", "MISSED"
    "explanations": list,
    "financial_snapshot": dict
  }
  ```
- **NEVER** change simulation logic without updating documentation
- **ALWAYS** store simulation results in credit_score_history collection
- **NEVER** allow simulation without valid user profile

#### Server Startup Requirements

- **ALWAYS** include uvicorn startup code in server.py:
  ```python
  if __name__ == "__main__":
      import uvicorn
      uvicorn.run("server:app", host="127.0.0.1", port=8000, reload=True)
  ```
- **NEVER** deploy server without proper startup configuration
- **ALWAYS** validate server starts and listens on correct port
- **NEVER** ignore server startup errors

#### MongoDB ObjectId Serialization

- **ALWAYS** remove `_id` field before returning API responses:
  ```python
  # Remove MongoDB ObjectId before returning
  return_dict = data.copy()
  if '_id' in return_dict:
      del return_dict['_id']
  ```
- **NEVER** expose MongoDB ObjectIds in API responses
- **ALWAYS** handle ObjectId serialization errors gracefully
- **NEVER** assume ObjectId will serialize automatically

## 📋 CRITICAL DEPENDENCIES

### FastAPI Dependencies

```python
# Authentication Dependencies
get_current_user() -> dict
get_admin_user() -> dict
security: HTTPBearer

# Database Dependencies
DATABASE_AVAILABLE: bool
client: AsyncIOMotorClient
db: AsyncIOMotorDatabase

# AI Model Dependencies
AI_MODELS_AVAILABLE: bool
credit_model: CreditScoringModel
recommendation_engine: PersonalizedRecommendationEngine
```

### Service Dependencies

```
FastAPI App
├── Authentication Middleware
├── CORS Middleware
├── API Router (/api prefix)
├── Database Connection (MongoDB)
├── AI Models (optional)
└── File Storage Fallback

Database Collections:
├── users (authentication)
├── user_profiles (financial data)
└── credit_scores (score history)

AI Services:
├── Credit Scoring Model
├── Recommendation Engine
├── Fraud Detection
└── Market Intelligence
```

## 🔧 DEVELOPMENT WORKFLOW

### Before Making Changes

1. **ALWAYS** check API contract compatibility
2. **NEVER** modify database schema without migration plan
3. **ALWAYS** test with both database and file storage
4. **NEVER** deploy without running health checks

### Testing Requirements

1. **ALWAYS** test authentication flows
2. **NEVER** skip input validation testing
3. **ALWAYS** test error scenarios
4. **NEVER** assume external services are available
5. **ALWAYS** test with invalid/malicious inputs

### Deployment Checklist

- [ ] Environment variables configured
- [ ] Database connection tested
- [ ] AI models loading correctly
- [ ] CORS origins updated
- [ ] Health check endpoint responding
- [ ] Authentication working
- [ ] File storage fallback tested
- [ ] Error handling verified

## 🚫 FORBIDDEN PRACTICES

1. **NEVER** use `eval()` or `exec()` functions
2. **NEVER** disable input validation
3. **NEVER** commit API keys or secrets
4. **NEVER** use synchronous database operations
5. **NEVER** ignore security warnings
6. **NEVER** use `SELECT *` equivalent queries
7. **NEVER** trust user input without sanitization
8. **NEVER** use deprecated Python/FastAPI features
9. **NEVER** implement custom crypto (use proven libraries)
10. **NEVER** log sensitive user data

## 📚 REQUIRED KNOWLEDGE

Before modifying backend code, understand:

- FastAPI async/await patterns
- JWT authentication flow
- MongoDB async operations with Motor
- Pydantic data validation
- Python exception handling
- HTTP status codes and REST principles
- Password hashing with bcrypt
- CORS and security headers
- Environment variable management
- Logging best practices

## 🆘 EMERGENCY PROCEDURES

If you break the backend:

1. **IMMEDIATELY** check server logs
2. **VERIFY** database connectivity
3. **TEST** authentication endpoints
4. **CHECK** environment variables
5. **VALIDATE** AI model loading
6. **CONFIRM** CORS configuration
7. **RESTART** services if necessary

### Critical Endpoints to Test First

1. `GET /api/health` - Server health
2. `POST /api/auth/login` - Authentication
3. `GET /api/auth/me` - Token validation
4. `POST /api/user/profile` - Profile creation
5. `POST /api/ai/credit-analysis` - AI functionality

## 🔒 SECURITY CHECKLIST

Before any deployment:

- [ ] No hardcoded secrets
- [ ] JWT secret is secure and unique
- [ ] CORS origins are restrictive
- [ ] Input validation is comprehensive
- [ ] Error messages don't leak information
- [ ] Rate limiting is implemented
- [ ] HTTPS is enforced in production
- [ ] Database queries are parameterized
- [ ] File uploads are validated
- [ ] Authentication is properly implemented

Remember: **Security is not optional - it's mandatory!**
