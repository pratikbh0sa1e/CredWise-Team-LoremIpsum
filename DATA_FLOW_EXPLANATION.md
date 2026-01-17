# 📊 CredWise Data Flow: Users vs User_Profiles Collections

## 🗂️ **Collection Responsibilities**

### **`users` Collection** 🔐

**Purpose**: Authentication, account management, and basic user identity

**Contains**:

- `id` - Unique user identifier
- `email` - Login email (unique)
- `hashed_password` - Encrypted password
- `full_name` - User's display name
- `is_active` - Account status
- `is_verified` - Email verification status
- `created_at` - Account creation date
- `last_login` - Last login timestamp
- `login_attempts` - Failed login counter
- `locked_until` - Account lockout timestamp

### **`user_profiles` Collection** 💰

**Purpose**: Financial information, onboarding data, and AI-generated insights

**Contains**:

- `id` - Unique profile identifier
- `user_id` - **Foreign Key** → `users.id`
- `name` - Financial profile name
- `email` - Copied from user account
- `age` - User's age for financial calculations
- `monthly_income` - Monthly income amount
- `monthly_expenses` - Monthly expense amount
- `existing_emis` - Current EMI obligations
- `employment_type` - Employment category
- `credit_score` - **AI-generated credit score**
- `created_at` - Profile creation timestamp
- `updated_at` - Last profile update timestamp

---

## 🔄 **Data Flow by User Journey**

### **1. User Registration/Signup** 📝

**Data Source**: `users` collection ONLY

```javascript
// Frontend: SignupForm.jsx
const signupData = {
  email: "john@example.com",
  password: "SecurePass123!",
  full_name: "John Doe",
  confirm_password: "SecurePass123!"
}

// Backend: Creates record in `users` collection
{
  "id": "user-12345",
  "email": "john@example.com",
  "hashed_password": "$2b$12$...",
  "full_name": "John Doe",
  "is_active": true,
  "created_at": "2026-01-17T..."
}
```

**What shows on UI**:

- ✅ User's display name from `users.full_name`
- ✅ Email from `users.email`
- ❌ NO financial data (not created yet)

---

### **2. User Login** 🔑

**Data Source**: `users` collection ONLY

```javascript
// Frontend: LoginForm.jsx
const loginData = {
  email: "john@example.com",
  password: "SecurePass123!",
};

// Backend: Queries `users` collection
const user = await db.users.find_one({ email: email });
// Verifies password against users.hashed_password
```

**What shows on UI**:

- ✅ Navbar shows `users.full_name`
- ✅ User avatar shows first letter of `users.full_name`
- ✅ Profile dropdown shows `users.email`
- ❌ NO financial data yet

---

### **3. Dashboard Load (First Time)** 📊

**Data Sources**: `users` + `user_profiles` (check)

```javascript
// Frontend: Dashboard.jsx + useOnboarding.js
// Step 1: Get user info from JWT token (users collection)
const { user } = useAuth(); // Contains users.id, users.email, users.full_name

// Step 2: Check for financial profiles
const profilesResponse = await apiEndpoints.getAllProfiles();
// Backend queries: user_profiles WHERE user_id = users.id

// If NO profiles found:
const hasProfile = false;
// Shows: EmptyDashboard or OnboardingWizard
```

**What shows on UI**:

- ✅ Welcome message: `users.full_name`
- ✅ Navbar: `users.full_name` and `users.email`
- ❌ Dashboard stats: All zeros (no financial data)
- ✅ Onboarding form appears

---

### **4. Onboarding Completion** 🎯

**Data Sources**: `users` (read) + `user_profiles` (create)

```javascript
// Frontend: SimpleOnboarding.jsx
const profileData = {
  name: "John Doe",           // Can be different from users.full_name
  age: 32,
  monthly_income: 75000,
  monthly_expenses: 35000,
  existing_emis: 5000,
  employment_type: "salaried"
}

// Backend: Creates record in `user_profiles` collection
{
  "id": "profile-user-12345-1768658690",
  "user_id": "user-12345",        // ← Links to users.id
  "name": "John Doe",
  "email": "john@example.com",    // ← Copied from users.email
  "age": 32,
  "monthly_income": 75000,
  "monthly_expenses": 35000,
  "existing_emis": 5000,
  "employment_type": "salaried",
  "credit_score": 720,            // ← AI-generated!
  "created_at": "2026-01-17T..."
}
```

**What shows on UI**:

- ✅ Success message with AI-generated credit score
- ✅ Redirects to dashboard with real data

---

### **5. Dashboard Load (After Onboarding)** 🏠

**Data Sources**: `users` + `user_profiles` (both)

```javascript
// Frontend: Dashboard.jsx
// Step 1: User info from JWT (users collection)
const { user } = useAuth();
// user.id = "user-12345", user.full_name = "John Doe", user.email = "john@example.com"

// Step 2: Financial data (user_profiles collection)
const profilesResponse = await apiEndpoints.getAllProfiles();
// Returns profiles WHERE user_id = "user-12345"

const userProfile = profiles[0];
// userProfile contains all financial data from user_profiles collection
```

**What shows on UI**:

| UI Element           | Data Source                     | Example Value                           |
| -------------------- | ------------------------------- | --------------------------------------- |
| **Welcome Message**  | `users.full_name`               | "Welcome back, John Doe!"               |
| **Navbar Name**      | `users.full_name`               | "John Doe"                              |
| **Navbar Email**     | `users.email`                   | "john@example.com"                      |
| **Credit Score**     | `user_profiles.credit_score`    | 720                                     |
| **Monthly Income**   | `user_profiles.monthly_income`  | ₹75,000                                 |
| **Employment Type**  | `user_profiles.employment_type` | "Salaried Employee"                     |
| **Available EMI**    | Calculated from `user_profiles` | ₹25,000 (40% of income - existing EMIs) |
| **Financial Health** | Calculated from `user_profiles` | 85% (based on ratios)                   |

---

### **6. AI Recommendations** 🤖

**Data Sources**: `user_profiles` ONLY

```javascript
// Frontend: Dashboard.jsx
const aiRecommendations = await apiEndpoints.aiPersonalizedRecommendations({
  user_profile: userProfile, // ← All data from user_profiles collection
});

// Backend: AI models use user_profiles data
const aiInput = {
  monthly_income: userProfile.monthly_income, // From user_profiles
  monthly_expenses: userProfile.monthly_expenses, // From user_profiles
  existing_emis: userProfile.existing_emis, // From user_profiles
  age: userProfile.age, // From user_profiles
  employment_type: userProfile.employment_type, // From user_profiles
  credit_score: userProfile.credit_score, // From user_profiles
};
```

**What shows on UI**:

- ✅ Personalized recommendations based on financial profile
- ✅ AI credit analysis using profile data
- ✅ Risk assessment from financial ratios

---

### **7. EMI Calculator** 🧮

**Data Sources**: `user_profiles` (for personalization) + User Input

```javascript
// Frontend: EMICalculator.jsx
// User inputs loan parameters
const loanData = {
  principal: 500000,
  interest_rate: 12.5,
  tenure_months: 36,
};

// AI enhancement uses profile data
const aiRecommendations = await apiEndpoints.aiLoanProductRecommendations({
  user_profile: userProfile, // ← From user_profiles collection
  loan_purpose: "personal",
});
```

**What shows on UI**:

- ✅ Basic EMI calculation (from user input)
- ✅ Personalized loan recommendations (from `user_profiles`)
- ✅ Eligibility hints based on profile income/expenses

---

### **8. Profile Settings** ⚙️

**Data Sources**: `users` (read-only) + `user_profiles` (editable)

```javascript
// Frontend: ProfileSetup.jsx
const { user } = useAuth(); // From users collection
const userProfile = await getProfile(); // From user_profiles collection

// Form shows:
// - Email: users.email (read-only, pre-filled)
// - Name: user_profiles.name (editable)
// - Financial data: user_profiles.* (all editable)
```

**What shows on UI**:

| Field          | Data Source                      | Editable? | Notes                           |
| -------------- | -------------------------------- | --------- | ------------------------------- |
| **Email**      | `users.email`                    | ❌ No     | Pre-filled, read-only           |
| **Name**       | `user_profiles.name`             | ✅ Yes    | Can differ from users.full_name |
| **Age**        | `user_profiles.age`              | ✅ Yes    | For financial calculations      |
| **Income**     | `user_profiles.monthly_income`   | ✅ Yes    | Financial data                  |
| **Expenses**   | `user_profiles.monthly_expenses` | ✅ Yes    | Financial data                  |
| **EMIs**       | `user_profiles.existing_emis`    | ✅ Yes    | Financial data                  |
| **Employment** | `user_profiles.employment_type`  | ✅ Yes    | Financial data                  |

---

## 🔍 **Key Data Flow Rules**

### **Authentication Data** (`users` collection):

- ✅ **Used for**: Login, JWT tokens, navbar display, account management
- ✅ **Never changes**: After account creation (except password resets)
- ✅ **Security critical**: Passwords, account status, login attempts

### **Financial Data** (`user_profiles` collection):

- ✅ **Used for**: Dashboard stats, AI recommendations, calculations, onboarding
- ✅ **Frequently updated**: Users can modify income, expenses, etc.
- ✅ **Business critical**: Credit scores, financial health, loan eligibility

### **Linking Rule**:

```sql
-- Every profile query includes this filter:
WHERE user_profiles.user_id = authenticated_user.id
```

---

## 🎯 **Practical Examples**

### **Example 1: User "John Doe" logs in**

**Step 1**: Login uses `users` collection

```json
{
  "id": "user-12345",
  "email": "john@example.com",
  "full_name": "John Doe"
}
```

**Step 2**: Dashboard loads `user_profiles` collection

```json
{
  "user_id": "user-12345",
  "name": "John Doe",
  "monthly_income": 75000,
  "credit_score": 720
}
```

**Result**: Dashboard shows "Welcome back, John Doe!" with ₹75,000 income and 720 credit score.

### **Example 2: User updates profile**

**What changes**: Only `user_profiles` collection

```json
// Before
{ "monthly_income": 75000, "monthly_expenses": 35000 }

// After update
{ "monthly_income": 85000, "monthly_expenses": 40000 }
```

**What stays same**: `users` collection unchanged

```json
{ "email": "john@example.com", "full_name": "John Doe" }
```

### **Example 3: User changes password**

**What changes**: Only `users` collection

```json
// Before
{ "hashed_password": "$2b$12$old_hash..." }

// After
{ "hashed_password": "$2b$12$new_hash..." }
```

**What stays same**: `user_profiles` collection unchanged

```json
{ "monthly_income": 85000, "credit_score": 720 }
```

---

## 🚀 **Summary**

| **UI Component**       | **Primary Data Source**   | **When Used**          |
| ---------------------- | ------------------------- | ---------------------- |
| **Login/Signup**       | `users`                   | Authentication         |
| **Navbar**             | `users`                   | Always (user identity) |
| **Dashboard Stats**    | `user_profiles`           | After onboarding       |
| **AI Recommendations** | `user_profiles`           | Financial analysis     |
| **EMI Calculator**     | `user_profiles` + Input   | Loan calculations      |
| **Profile Settings**   | `users` + `user_profiles` | Account management     |
| **Credit Tracking**    | `user_profiles`           | Credit history         |

**The beauty of this architecture**:

- 🔐 **Security**: Authentication data separate from business data
- 📊 **Performance**: Only load financial data when needed
- 🔄 **Flexibility**: Users can have multiple financial profiles
- 🛡️ **Data Integrity**: Clear separation of concerns

This is why the two-collection approach is perfect for CredWise! 🎊
