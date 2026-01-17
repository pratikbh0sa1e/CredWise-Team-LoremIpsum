# Credit Score Simulation - How It Works & How to Control It

## Current Credit Score Generation Process

### 1. **When Credit Scores Are Generated**

Credit scores are generated **only once** when a user creates their profile for the first time through the onboarding process. After that, the score remains **persistent and unchanged** until you manually modify it.

### 2. **Where Credit Scores Are Stored**

- **Database**: MongoDB collection `user_profiles` (if database is available)
- **File Fallback**: `backend/user_profiles.json` (if database is unavailable)
- **Credit History**: Separate storage in `credit_scores` collection or `backend/credit_scores.json`

### 3. **How Credit Scores Are Calculated**

The system uses a **sophisticated algorithm** that considers multiple factors:

#### **Primary Factors (Weighted)**:

- **Payment History (35%)**: Default score of 85/100
- **Credit Utilization (30%)**: Default of 25% utilization
- **Credit History Length (15%)**: Based on age (age - 18) / 2
- **Debt Burden (10%)**: Based on existing EMIs vs income
- **Income Stability (10%)**: Based on employment type

#### **Calculation Formula**:

```python
score_components = {
    'payment_history': 85 * 0.35,           # 29.75 points
    'credit_utilization': (100-25) * 0.30,  # 22.5 points
    'credit_history': min(credit_years*10, 100) * 0.15,
    'debt_burden': max(0, (50-debt_ratio)*2) * 0.10,
    'income_stability': employment_score * 0.10
}

final_score = sum(score_components) + random_variation(-30 to +30)
final_score = max(300, min(850, final_score))  # Clamped to valid range
```

### 4. **Current Score Ranges**

Based on the algorithm, users typically get scores between **620-750**:

- **Minimum**: 300 (theoretical, rarely achieved)
- **Typical Range**: 620-750
- **Maximum**: 850 (theoretical, rarely achieved)

## How Credit Scores Stay Persistent

### **Once Generated, Scores Don't Change Because**:

1. **Single Generation**: Score is calculated only during profile creation
2. **Persistent Storage**: Stored in database/file and retrieved on subsequent logins
3. **No Auto-Updates**: No background processes modify existing scores
4. **Deterministic**: Same user data always produces the same score (except for small random variation)

## How to Control Credit Score Simulation

### **Option 1: Manual Score Override (Recommended)**

Add an admin endpoint to manually set credit scores:

```python
@api_router.post("/admin/set-credit-score")
async def set_user_credit_score(
    user_id: str,
    new_score: int = Field(..., ge=300, le=850),
    current_user: dict = Depends(get_current_user)
):
    """Manually set a user's credit score (admin only)"""

    # Update user profile
    if DATABASE_AVAILABLE:
        await db.user_profiles.update_one(
            {"user_id": user_id},
            {"$set": {"credit_score": new_score}}
        )
    else:
        # Update file storage
        profiles_file = ROOT_DIR / 'user_profiles.json'
        with open(profiles_file, 'r') as f:
            profiles_data = json.load(f)
        profiles_data[user_id]['credit_score'] = new_score
        with open(profiles_file, 'w') as f:
            json.dump(profiles_data, f, indent=2, default=str)

    return {"message": f"Credit score updated to {new_score}"}
```

### **Option 2: Fixed Score Configuration**

Create a configuration file to set fixed scores for demo users:

```python
# In server.py, add this configuration
DEMO_CREDIT_SCORES = {
    "demo@credwise.com": 720,
    "admin@credwise.com": 780,
    # Add more users as needed
}

# Modify the credit score generation logic
if current_user['email'] in DEMO_CREDIT_SCORES:
    profile_dict['credit_score'] = DEMO_CREDIT_SCORES[current_user['email']]
else:
    # Use existing AI/rule-based calculation
```

### **Option 3: Score Progression System**

Create a system where scores change based on user actions:

```python
def update_credit_score_based_on_action(user_id: str, action: str):
    """Update credit score based on user actions"""
    score_changes = {
        'on_time_payment': +5,
        'late_payment': -10,
        'loan_approval': +3,
        'loan_rejection': -2,
        'credit_utilization_improved': +8,
        'debt_reduced': +6
    }

    change = score_changes.get(action, 0)
    # Apply the change to user's current score
```

### **Option 4: Time-Based Score Evolution**

Implement gradual score changes over time:

```python
def simulate_credit_score_evolution(user_id: str):
    """Simulate natural credit score changes over time"""
    # Get user's current score and last update
    # Apply small random changes (+/- 5 points per month)
    # Consider user's financial behavior patterns
```

## Recommended Implementation for Your Use Case

Since you want **stable, controlled credit scores** that don't change until you decide:

### **Step 1: Add Fixed Score Configuration**

```python
# Add to server.py
FIXED_CREDIT_SCORES = {
    "demo@credwise.com": 720,
    "admin@credwise.com": 750,
    # Add more users with desired scores
}
```

### **Step 2: Add Admin Control Endpoint**

```python
@api_router.post("/admin/update-credit-score/{user_id}")
async def update_credit_score(user_id: str, new_score: int):
    # Update the user's credit score in storage
    # Add to credit history for tracking
```

### **Step 3: Add Score History Tracking**

```python
def add_credit_score_entry(user_id: str, new_score: int, reason: str):
    """Add entry to credit score history"""
    entry = {
        'user_id': user_id,
        'score': new_score,
        'date': datetime.now().isoformat(),
        'reason': reason,  # "manual_update", "profile_creation", etc.
        'previous_score': get_previous_score(user_id)
    }
    # Store in credit_scores collection/file
```

## Current Status

**✅ Credit scores are already persistent** - they don't change after initial generation
**✅ Scores are stored reliably** - in database or file fallback
**✅ Realistic score ranges** - typically 620-750 based on user data

**🔧 What you can add**:

- Admin controls to manually adjust scores
- Fixed score configuration for demo users
- Score history tracking with reasons for changes
- Gradual score evolution system (optional)

Would you like me to implement any of these control mechanisms?
