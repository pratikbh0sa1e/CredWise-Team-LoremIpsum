# Login Error Testing Guide

## 🧪 **How to Test Login Errors**

### **Step 1: Open the Application**

1. Go to `http://localhost:3001` (frontend should be running)
2. Navigate to the login page (should be the default page or click "Sign In")

### **Step 2: Open Browser Developer Tools**

1. Press `F12` or right-click → "Inspect"
2. Go to the "Console" tab
3. Keep it open to see debug messages

### **Step 3: Test Different Error Scenarios**

#### **Test 1: Wrong Email**

- Email: `wrong@email.com`
- Password: `demo123`
- **Expected**:
  - Console logs showing the error flow
  - Toast notification saying "Incorrect email or password"
  - Red error banner above the form

#### **Test 2: Wrong Password**

- Email: `demo@credwise.com`
- Password: `wrongpassword`
- **Expected**: Same as Test 1

#### **Test 3: Invalid Email Format**

- Email: `notanemail`
- Password: `demo123`
- **Expected**:
  - Validation error about email format
  - Red error banner with validation message

#### **Test 4: Empty Fields**

- Leave email or password empty
- **Expected**:
  - Form validation prevents submission
  - Field-level error messages

### **Step 4: Check Console Output**

Look for these console messages:

```
AuthContext: Login attempt started
AuthContext: Login error occurred
AuthContext: Error response data: {detail: "Incorrect email or password"}
AuthContext: Final error message: Incorrect email or password
LoginForm: Login result received: {success: false, error: "..."}
LoginForm: Setting login error: Incorrect email or password
```

### **Step 5: Verify Visual Elements**

- ✅ Toast notification appears at top-right
- ✅ Red error banner appears above form fields
- ✅ Error banner has red background and alert icon
- ✅ Error message is clear and specific

## 🔍 **Troubleshooting**

### **If No Errors Show:**

1. **Check Console**: Are there any JavaScript errors?
2. **Check Network**: Are API calls reaching the backend?
3. **Check Backend**: Is the backend server running on port 8000?
4. **Check CORS**: Are there CORS errors in the console?

### **If Only Toast Shows (No Banner):**

1. Check if `loginError` state is being set in LoginForm
2. Check if the error banner JSX is rendering
3. Look for CSS issues hiding the error banner

### **If No Toast Shows:**

1. Check if `react-hot-toast` is properly configured
2. Check if `toast.error()` is being called
3. Look for console errors related to toast

## 🎯 **Expected Working Flow**

1. **User enters wrong credentials**
2. **Form submits** → `LoginForm.handleSubmit()`
3. **Calls AuthContext** → `login()` function
4. **API call fails** → Backend returns 401 error
5. **Error handling** → Extract error message
6. **Display errors**:
   - `toast.error()` → Shows toast notification
   - `setLoginError()` → Shows red banner
7. **User sees both** toast and banner with error message

## 🚀 **Quick Test Commands**

Open browser console and run:

```javascript
// Test API directly
fetch("http://127.0.0.1:8000/api/auth/login", {
  method: "POST",
  headers: { "Content-Type": "application/json" },
  body: JSON.stringify({ email: "wrong@email.com", password: "wrong" }),
})
  .then((r) => r.json())
  .then(console.log);
```

This should return: `{detail: "Incorrect email or password"}`

If this works, the backend is fine and the issue is in the frontend error handling.
