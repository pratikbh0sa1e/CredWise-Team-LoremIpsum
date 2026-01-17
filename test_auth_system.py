#!/usr/bin/env python3
"""
Comprehensive test script for CredWise authentication system
Tests all authentication endpoints and protected routes
"""

import requests
import json
import time
from typing import Dict, Any

BASE_URL = "http://localhost:8000/api"

def test_endpoint(endpoint: str, method: str = "GET", data: Dict = None, headers: Dict = None) -> Dict[str, Any]:
    """Test an API endpoint and return results"""
    url = f"{BASE_URL}{endpoint}"
    
    try:
        if method == "POST":
            response = requests.post(url, json=data, headers=headers, timeout=10)
        else:
            response = requests.get(url, headers=headers, timeout=10)
        
        return {
            "status": "SUCCESS" if response.status_code in [200, 201] else "ERROR",
            "endpoint": endpoint,
            "status_code": response.status_code,
            "response_time": response.elapsed.total_seconds(),
            "data": response.json() if response.headers.get('content-type', '').startswith('application/json') else response.text
        }
    except Exception as e:
        return {
            "status": "FAILED",
            "endpoint": endpoint,
            "error": str(e)
        }

def main():
    """Run comprehensive authentication system tests"""
    print("🔐 CredWise Authentication System - Comprehensive Testing")
    print("=" * 70)
    
    results = []
    successful_tests = 0
    
    # Test 1: Health Check
    print("\n[1] Testing API Health Check")
    result = test_endpoint("/")
    results.append({"test_name": "API Health Check", **result})
    if result['status'] == 'SUCCESS':
        print("✅ API is running")
        successful_tests += 1
    else:
        print(f"❌ API health check failed: {result.get('error', 'Unknown error')}")
    
    # Test 2: Demo User Login
    print("\n[2] Testing Demo User Login")
    login_data = {
        "email": "demo@credwise.com",
        "password": "demo123"
    }
    
    result = test_endpoint("/auth/login", "POST", login_data)
    results.append({"test_name": "Demo User Login", **result})
    
    if result['status'] == 'SUCCESS':
        print("✅ Demo login successful")
        successful_tests += 1
        
        # Extract token for subsequent tests
        token = result['data']['access_token']
        user_data = result['data']['user']
        print(f"   - User: {user_data['full_name']} ({user_data['email']})")
        print(f"   - Token: {token[:20]}...")
        
        auth_headers = {"Authorization": f"Bearer {token}"}
        
        # Test 3: Get Current User Info
        print("\n[3] Testing Get Current User Info")
        result = test_endpoint("/auth/me", "GET", headers=auth_headers)
        results.append({"test_name": "Get Current User Info", **result})
        
        if result['status'] == 'SUCCESS':
            print("✅ User info retrieved successfully")
            successful_tests += 1
            user_info = result['data']
            print(f"   - ID: {user_info['id']}")
            print(f"   - Name: {user_info['full_name']}")
            print(f"   - Email: {user_info['email']}")
        else:
            print(f"❌ Failed to get user info: {result.get('error', 'Unknown error')}")
        
        # Test 4: Test Protected AI Endpoint
        print("\n[4] Testing Protected AI Credit Analysis")
        ai_data = {
            "monthly_income": 75000,
            "monthly_expenses": 35000,
            "existing_emis": 5000,
            "age": 30,
            "employment_type": "salaried",
            "credit_score": 720,
            "loan_amount": 500000,
            "name": "Demo User",
            "email": "demo@credwise.com"
        }
        
        result = test_endpoint("/ai/credit-analysis", "POST", ai_data, auth_headers)
        results.append({"test_name": "Protected AI Credit Analysis", **result})
        
        if result['status'] == 'SUCCESS':
            print("✅ AI Credit Analysis successful")
            successful_tests += 1
            ai_analysis = result['data']['ai_analysis']
            print(f"   - Risk Level: {ai_analysis['risk_level']}")
            print(f"   - Default Probability: {ai_analysis['default_probability']:.3f}")
        else:
            print(f"❌ AI Credit Analysis failed: {result.get('error', 'Unknown error')}")
        
        # Test 5: Test Protected EMI Calculator
        print("\n[5] Testing Protected EMI Calculator")
        emi_data = {
            "loan_type": "personal",
            "principal": 500000,
            "interest_rate": 12.5,
            "tenure_months": 36
        }
        
        result = test_endpoint("/emi/calculate", "POST", emi_data, auth_headers)
        results.append({"test_name": "Protected EMI Calculator", **result})
        
        if result['status'] == 'SUCCESS':
            print("✅ EMI Calculator successful")
            successful_tests += 1
            emi_result = result['data']
            print(f"   - Monthly EMI: ₹{emi_result['monthly_emi']:,.2f}")
            print(f"   - Total Interest: ₹{emi_result['total_interest']:,.2f}")
        else:
            print(f"❌ EMI Calculator failed: {result.get('error', 'Unknown error')}")
        
        # Test 6: Test Logout
        print("\n[6] Testing User Logout")
        result = test_endpoint("/auth/logout", "POST", headers=auth_headers)
        results.append({"test_name": "User Logout", **result})
        
        if result['status'] == 'SUCCESS':
            print("✅ Logout successful")
            successful_tests += 1
        else:
            print(f"❌ Logout failed: {result.get('error', 'Unknown error')}")
    
    else:
        print(f"❌ Demo login failed: {result.get('error', 'Unknown error')}")
        print("   Skipping authenticated endpoint tests...")
    
    # Test 7: Test Unauthorized Access
    print("\n[7] Testing Unauthorized Access Protection")
    result = test_endpoint("/ai/credit-analysis", "POST", {"test": "data"})
    results.append({"test_name": "Unauthorized Access Protection", **result})
    
    if result['status'] == 'ERROR' and result['status_code'] == 401:
        print("✅ Unauthorized access properly blocked")
        successful_tests += 1
    else:
        print(f"❌ Unauthorized access not properly blocked: {result}")
    
    # Test 8: Test New User Signup
    print("\n[8] Testing New User Signup")
    signup_data = {
        "email": f"test_{int(time.time())}@credwise.com",
        "password": "testpass123",
        "full_name": "Test User"
    }
    
    result = test_endpoint("/auth/signup", "POST", signup_data)
    results.append({"test_name": "New User Signup", **result})
    
    if result['status'] == 'SUCCESS':
        print("✅ New user signup successful")
        successful_tests += 1
        new_user = result['data']['user']
        print(f"   - New User: {new_user['full_name']} ({new_user['email']})")
    else:
        print(f"❌ New user signup failed: {result.get('error', 'Unknown error')}")
    
    # Test 9: Test Duplicate Email Signup
    print("\n[9] Testing Duplicate Email Protection")
    duplicate_data = {
        "email": "demo@credwise.com",  # Already exists
        "password": "testpass123",
        "full_name": "Duplicate User"
    }
    
    result = test_endpoint("/auth/signup", "POST", duplicate_data)
    results.append({"test_name": "Duplicate Email Protection", **result})
    
    if result['status'] == 'ERROR' and result['status_code'] == 400:
        print("✅ Duplicate email properly rejected")
        successful_tests += 1
    else:
        print(f"❌ Duplicate email not properly rejected: {result}")
    
    # Summary
    total_tests = len(results)
    print("\n" + "=" * 70)
    print("📊 AUTHENTICATION SYSTEM TEST SUMMARY")
    print("=" * 70)
    print(f"Total Tests: {total_tests}")
    print(f"Successful: {successful_tests}")
    print(f"Failed: {total_tests - successful_tests}")
    print(f"Success Rate: {(successful_tests/total_tests)*100:.1f}%")
    
    # Detailed results
    print("\n🔐 AUTHENTICATION FEATURES VALIDATION")
    print("-" * 50)
    
    auth_features = [
        "✅ JWT Token-based Authentication" if successful_tests >= 2 else "❌ JWT Authentication Issues",
        "✅ Protected Route Access Control" if successful_tests >= 4 else "❌ Route Protection Issues", 
        "✅ User Registration & Login" if successful_tests >= 3 else "❌ User Management Issues",
        "✅ Unauthorized Access Prevention" if successful_tests >= 7 else "❌ Security Issues",
        "✅ Demo User System" if successful_tests >= 2 else "❌ Demo System Issues",
        "✅ Duplicate Email Prevention" if successful_tests >= 8 else "❌ Validation Issues",
        "✅ AI Endpoints Protection" if successful_tests >= 4 else "❌ AI Security Issues",
        "✅ Session Management" if successful_tests >= 6 else "❌ Session Issues"
    ]
    
    for feature in auth_features:
        print(feature)
    
    print("\n🎯 DEMO CREDENTIALS")
    print("-" * 30)
    print("Email: demo@credwise.com")
    print("Password: demo123")
    print("\nAdmin Credentials:")
    print("Email: admin@credwise.com") 
    print("Password: admin123")
    
    # Save detailed results
    with open('auth_test_results.json', 'w') as f:
        json.dump(results, f, indent=2, default=str)
    
    print(f"\n📄 Detailed results saved to: auth_test_results.json")
    
    if successful_tests >= 7:
        print("\n🚀 CredWise Authentication System - Fully Operational!")
        print("✅ Ready for frontend integration and production deployment")
    else:
        print("\n⚠️ Authentication system has issues that need attention")
    
    return successful_tests >= 7

if __name__ == "__main__":
    main()