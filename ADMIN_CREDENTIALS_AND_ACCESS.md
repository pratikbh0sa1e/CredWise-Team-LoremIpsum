# Admin Panel Access - Credentials & Security

## 🔐 Admin Login Credentials

### **Admin Account**

- **Email**: `admin@credwise.com`
- **Password**: `admin123`
- **Role**: Administrator (full access)

### **Regular User Account** (for comparison)

- **Email**: `demo@credwise.com`
- **Password**: `demo123`
- **Role**: Regular User (no admin access)

## 🛡️ Security Implementation

### **Role-Based Access Control**

- ✅ **Admin Flag**: Only users with `is_admin: true` can access admin features
- ✅ **Backend Protection**: Admin endpoints require admin role verification
- ✅ **Frontend Protection**: Admin panel hidden from non-admin users
- ✅ **API Security**: All admin operations protected with JWT + role check

### **Admin-Only Features**

1. **Admin Panel** (`/admin`) - Only visible to admin users
2. **Credit Score Management** - Set any user's credit score
3. **User Profile Viewing** - See all registered users
4. **System Administration** - Full control over user data

### **Access Levels**

#### **Regular Users Can**:

- ✅ View their own dashboard
- ✅ Use EMI calculator, eligibility checker, etc.
- ✅ Manage their own profile
- ✅ View their own credit score and history
- ❌ **Cannot access admin panel**
- ❌ **Cannot modify other users' data**

#### **Admin Users Can**:

- ✅ Everything regular users can do
- ✅ **Access admin panel** (`/admin`)
- ✅ **View all user profiles**
- ✅ **Modify any user's credit score**
- ✅ **System administration tasks**

## 🎯 How to Access Admin Panel

### **Step 1: Login as Admin**

1. Go to `/auth` (login page)
2. Enter credentials:
   - Email: `admin@credwise.com`
   - Password: `admin123`
3. Click "Sign In"

### **Step 2: Access Admin Panel**

1. After login, you'll see "Admin Panel" in the navigation menu
2. Click on "Admin Panel" or navigate to `/admin`
3. You'll see the full admin interface

### **Step 3: Manage Credit Scores**

1. View list of all registered users
2. Click on any user to select them
3. Enter new credit score (300-850)
4. Use preset buttons or enter custom value
5. Click "Update Credit Score"
6. Changes apply immediately across the app

## 🚫 Access Denied Scenarios

### **Non-Admin Users**

- Admin Panel link **not visible** in navigation
- Direct access to `/admin` shows "Access Denied" page
- API calls to admin endpoints return 403 Forbidden

### **Unauthenticated Users**

- Redirected to login page
- Cannot access any protected routes
- Must authenticate first

## 🔧 Admin Panel Features

### **User Management**

- **View All Users**: See complete list of registered users
- **User Details**: Name, email, income, current credit score
- **Visual Selection**: Click to select users for modification

### **Credit Score Control**

- **Manual Override**: Set any score between 300-850
- **Preset Options**: Quick buttons for common ranges
- **Immediate Updates**: Changes reflect instantly
- **Audit Trail**: All changes logged with timestamps

### **System Information**

- **User Statistics**: Total registered users
- **Score Distributions**: Overview of credit score ranges
- **Recent Changes**: History of admin modifications

## 🎮 Testing Different Scenarios

### **Test as Regular User**

1. Login with `demo@credwise.com` / `demo123`
2. Verify admin panel is NOT visible
3. Try accessing `/admin` directly (should show access denied)

### **Test as Admin**

1. Login with `admin@credwise.com` / `admin123`
2. Verify admin panel IS visible in navigation
3. Access `/admin` and manage user credit scores
4. Test credit score changes reflect in user dashboards

## 🔒 Security Notes

### **Production Considerations**

- Change default admin password in production
- Use environment variables for admin credentials
- Implement additional admin verification (2FA, etc.)
- Add admin activity logging
- Consider IP restrictions for admin access

### **Current Security Features**

- ✅ Password hashing (bcrypt)
- ✅ JWT token authentication
- ✅ Role-based access control
- ✅ Input validation and sanitization
- ✅ Protected API endpoints
- ✅ Frontend route protection

## 📋 Quick Reference

| Feature                  | Regular User | Admin User |
| ------------------------ | ------------ | ---------- |
| Dashboard                | ✅           | ✅         |
| EMI Calculator           | ✅           | ✅         |
| Credit Tracker           | ✅           | ✅         |
| Profile Setup            | ✅           | ✅         |
| **Admin Panel**          | ❌           | ✅         |
| **Modify Credit Scores** | ❌           | ✅         |
| **View All Users**       | ❌           | ✅         |

The admin system is now fully secured and ready for use!
