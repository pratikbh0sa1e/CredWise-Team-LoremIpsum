# 👥 Users vs User Profiles - Database Architecture

## 🔍 **Key Difference**

The CredWise system uses **two separate data models** for different purposes:

- **`users`** = **Authentication & Account Management**
- **`user_profiles`** = **Financial Information & Onboarding Data**

## 📊 **Detailed Comparison**

### **1. `users` Collection/Table**

**Purpose**: Authentication, account management, and basic user information

```json
{
  "id": "demo-user-1",
  "email": "demo@credwise.com",
  "hashed_password": "$2b$12$QxoVAyrdjZLJ7D8B929BqubSbUp8NWq8qI1EpDzKP4rQ.1iw0k3KO",
  "full_name": "Demo User",
  "is_active": true,
  "is_verified": true,
  "created_at": "2026-01-17T10:30:00Z",
  "last_login": null,
  "login_attempts": 0,
  "locked_until": null
}
```

**Fields:**

- `id` - Unique user identifier
- `email` - Login email (unique)
- `hashed_password` - Encrypted password
- `full_name` - User's display name
- `is_active` - Account status
- `is_verified` - Email verification status
- `created_at` - Account creation timestamp
- `last_login` - Last login timestamp
- `login_attempts` - Failed login counter
- `locked_until` - Account lockout timestamp

### **2. `user_profiles` Collection/Table**

**Purpose**: Financial information, onboarding data, and personalization

```json
{
  "id": "profile-demo-user-1-1768658690",
  "user_id": "demo-user-1",
  "name": "John Doe",
  "email": "demo@credwise.com",
  "age": 32,
  "monthly_income": 95000.0,
  "monthly_expenses": 45000.0,
  "existing_emis": 12000.0,
  "employment_type": "salaried",
  "credit_score": 720,
  "created_at": "2026-01-17T14:04:50.014761+00:00",
  "updated_at": "2026-01-17T14:04:50.014761+00:00"
}
```

**Fields:**

- `id` - Unique profile identifier
- `user_id` - **Foreign key** linking to `users.id`
- `name` - Financial profile name (can differ from account name)
- `email` - Copied from user account
- `age` - User's age for financial calculations
- `monthly_income` - Monthly income amount
- `monthly_expenses` - Monthly expense amount
- `existing_emis` - Current EMI obligations
- `employment_type` - Employment category
- `credit_score` - Current credit score
- `created_at` - Profile creation timestamp
- `updated_at` - Last profile update timestamp

## 🔗 **Relationship**

```
users (1) ←→ (0..n) user_profiles
```

- **One user** can have **multiple financial profiles**
- **Each profile** belongs to **exactly one user**
- **Linked by**: `user_profiles.user_id` → `users.id`

## 🎯 **Why Separate Tables?**

### **1. Separation of Concerns**

- **Authentication logic** separate from **business logic**
- **Security-sensitive data** (passwords) isolated from **financial data**
- **Different update frequencies** (profiles change more often than accounts)

### **2. Multiple Profiles Support**

- Users can have **multiple financial profiles** (personal, business, family)
- Each profile can have **different financial scenarios**
- **Future feature**: Joint accounts, family profiles, business profiles

### **3. Data Security**

- **Authentication data** has different security requirements
- **Financial data** can be encrypted/anonymized separately
- **Audit trails** can be maintained independently

### **4. Performance Optimization**

- **Login queries** don't need to load heavy financial data
- **Financial calculations** don't need authentication fields
- **Caching strategies** can be different for each type

## 🔄 **Data Flow**

### **User Registration:**

```
1. Create record in `users` table
   ↓
2. User logs in successfully
   ↓
3. Onboarding creates record in `user_profiles` table
   ↓
4. Profile linked via `user_id` foreign key
```

### **Login Process:**

```
1. Query `users` table for authentication
   ↓
2. Validate password and account status
   ↓
3. Generate JWT token with `user.id`
   ↓
4. Frontend uses token to access profile data
```

### **Profile Access:**

```
1. JWT token contains `user.id`
   ↓
2. Query `user_profiles` WHERE `user_id = token.user_id`
   ↓
3. Return financial data for AI processing
```

## 📋 **Practical Examples**

### **Scenario 1: New User**

```sql
-- Step 1: User signs up
INSERT INTO users (id, email, hashed_password, full_name, ...)
VALUES ('user-123', 'john@example.com', '$2b$12$...', 'John Doe', ...)

-- Step 2: User completes onboarding
INSERT INTO user_profiles (id, user_id, name, age, monthly_income, ...)
VALUES ('profile-456', 'user-123', 'John Doe', 32, 95000, ...)
```

### **Scenario 2: Login & Dashboard**

```sql
-- Step 1: Authentication
SELECT * FROM users WHERE email = 'john@example.com'

-- Step 2: Get financial data for dashboard
SELECT * FROM user_profiles WHERE user_id = 'user-123'
```

### **Scenario 3: Multiple Profiles**

```sql
-- User creates business profile
INSERT INTO user_profiles (id, user_id, name, employment_type, ...)
VALUES ('profile-789', 'user-123', 'John Doe Business', 'self_employed', ...)

-- Query all profiles for user
SELECT * FROM user_profiles WHERE user_id = 'user-123'
-- Returns: [personal_profile, business_profile]
```

## 🎯 **Current Implementation**

### **In CredWise:**

- **`users`**: Handles signup, login, password management
- **`user_profiles`**: Created during onboarding, used by AI models
- **One-to-one relationship** currently (one profile per user)
- **Future extensible** to one-to-many (multiple profiles per user)

### **API Endpoints:**

- **Authentication**: `/api/auth/*` → Works with `users` table
- **Profiles**: `/api/user/profile*` → Works with `user_profiles` table
- **AI**: `/api/ai/*` → Uses data from `user_profiles` table

## 🚀 **Benefits of This Architecture**

1. **Scalability**: Can add more profile types without affecting auth
2. **Security**: Sensitive auth data separate from business data
3. **Flexibility**: Users can have multiple financial scenarios
4. **Performance**: Optimized queries for different use cases
5. **Maintainability**: Clear separation of concerns

This architecture follows **database normalization principles** and **microservices patterns** for clean, scalable data management! 🎊
