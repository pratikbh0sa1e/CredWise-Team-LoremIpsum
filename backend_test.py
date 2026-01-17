#!/usr/bin/env python3

import requests
import sys
import json
from datetime import datetime

class CreditCoachAPITester:
    def __init__(self, base_url="https://finwizard-12.preview.emergentagent.com"):
        self.base_url = base_url
        self.api_url = f"{base_url}/api"
        self.tests_run = 0
        self.tests_passed = 0
        self.test_results = []
        self.user_profile = None

    def log_test(self, name, success, details="", response_data=None):
        """Log test result"""
        self.tests_run += 1
        if success:
            self.tests_passed += 1
            print(f"✅ {name} - PASSED")
        else:
            print(f"❌ {name} - FAILED: {details}")
        
        self.test_results.append({
            "test": name,
            "success": success,
            "details": details,
            "response_data": response_data
        })

    def test_api_health(self):
        """Test API health endpoint"""
        try:
            response = requests.get(f"{self.api_url}/", timeout=10)
            success = response.status_code == 200
            details = f"Status: {response.status_code}"
            if success:
                details += f", Response: {response.json()}"
            self.log_test("API Health Check", success, details, response.json() if success else None)
            return success
        except Exception as e:
            self.log_test("API Health Check", False, f"Exception: {str(e)}")
            return False

    def test_create_profile(self):
        """Test creating user profile"""
        try:
            profile_data = {
                "name": "Test User",
                "email": "test@example.com",
                "age": 30,
                "monthly_income": 75000,
                "monthly_expenses": 35000,
                "existing_emis": 5000,
                "employment_type": "salaried"
            }
            
            response = requests.post(f"{self.api_url}/profile", json=profile_data, timeout=10)
            success = response.status_code == 200
            
            if success:
                self.user_profile = response.json()
                details = f"Profile created with ID: {self.user_profile['id']}"
            else:
                details = f"Status: {response.status_code}, Response: {response.text}"
            
            self.log_test("Create User Profile", success, details, self.user_profile)
            return success
        except Exception as e:
            self.log_test("Create User Profile", False, f"Exception: {str(e)}")
            return False

    def test_get_profile(self):
        """Test getting user profile"""
        if not self.user_profile:
            self.log_test("Get User Profile", False, "No profile created to retrieve")
            return False
        
        try:
            response = requests.get(f"{self.api_url}/profile/{self.user_profile['id']}", timeout=10)
            success = response.status_code == 200
            
            if success:
                profile = response.json()
                details = f"Retrieved profile for: {profile['name']}"
            else:
                details = f"Status: {response.status_code}, Response: {response.text}"
            
            self.log_test("Get User Profile", success, details, profile if success else None)
            return success
        except Exception as e:
            self.log_test("Get User Profile", False, f"Exception: {str(e)}")
            return False

    def test_get_all_profiles(self):
        """Test getting all profiles"""
        try:
            response = requests.get(f"{self.api_url}/profiles", timeout=10)
            success = response.status_code == 200
            
            if success:
                profiles = response.json()
                details = f"Retrieved {len(profiles)} profiles"
            else:
                details = f"Status: {response.status_code}, Response: {response.text}"
            
            self.log_test("Get All Profiles", success, details, profiles if success else None)
            return success
        except Exception as e:
            self.log_test("Get All Profiles", False, f"Exception: {str(e)}")
            return False

    def test_update_profile(self):
        """Test updating user profile"""
        if not self.user_profile:
            self.log_test("Update User Profile", False, "No profile created to update")
            return False
        
        try:
            update_data = {
                "monthly_income": 80000,
                "monthly_expenses": 40000
            }
            
            response = requests.put(f"{self.api_url}/profile/{self.user_profile['id']}", json=update_data, timeout=10)
            success = response.status_code == 200
            
            if success:
                updated_profile = response.json()
                details = f"Updated income to ₹{updated_profile['monthly_income']}"
            else:
                details = f"Status: {response.status_code}, Response: {response.text}"
            
            self.log_test("Update User Profile", success, details, updated_profile if success else None)
            return success
        except Exception as e:
            self.log_test("Update User Profile", False, f"Exception: {str(e)}")
            return False

    def test_emi_calculation(self):
        """Test EMI calculation"""
        try:
            emi_data = {
                "loan_type": "personal",
                "principal": 500000,
                "interest_rate": 12.5,
                "tenure_months": 36
            }
            
            response = requests.post(f"{self.api_url}/emi/calculate", json=emi_data, timeout=10)
            success = response.status_code == 200
            
            if success:
                emi_result = response.json()
                details = f"EMI: ₹{emi_result['monthly_emi']}, Total Interest: ₹{emi_result['total_interest']}"
            else:
                details = f"Status: {response.status_code}, Response: {response.text}"
            
            self.log_test("EMI Calculation", success, details, emi_result if success else None)
            return success
        except Exception as e:
            self.log_test("EMI Calculation", False, f"Exception: {str(e)}")
            return False

    def test_loan_eligibility(self):
        """Test loan eligibility check"""
        if not self.user_profile:
            self.log_test("Loan Eligibility Check", False, "No profile created for eligibility check")
            return False
        
        try:
            eligibility_data = {
                "user_id": self.user_profile['id'],
                "loan_amount": 500000,
                "tenure_months": 36,
                "loan_type": "personal"
            }
            
            response = requests.post(f"{self.api_url}/loan/eligibility", json=eligibility_data, timeout=10)
            success = response.status_code == 200
            
            if success:
                eligibility = response.json()
                details = f"Status: {eligibility['status']}, Eligible: {eligibility['eligible']}, Reasons: {len(eligibility['reasons'])}"
            else:
                details = f"Status: {response.status_code}, Response: {response.text}"
            
            self.log_test("Loan Eligibility Check", success, details, eligibility if success else None)
            return success
        except Exception as e:
            self.log_test("Loan Eligibility Check", False, f"Exception: {str(e)}")
            return False

    def test_whatif_simulation(self):
        """Test what-if simulation"""
        try:
            simulation_data = {
                "current_income": 75000,
                "current_expenses": 35000,
                "loan_amount": 500000,
                "tenure_months": 36,
                "existing_emis": 5000,
                "interest_rate": 12.5
            }
            
            response = requests.post(f"{self.api_url}/simulate/whatif", json=simulation_data, timeout=10)
            success = response.status_code == 200
            
            if success:
                simulation = response.json()
                details = f"EMI: ₹{simulation['monthly_emi']}, EMI Ratio: {simulation['emi_to_income_ratio']}%, Status: {simulation['eligibility_status']}"
            else:
                details = f"Status: {response.status_code}, Response: {response.text}"
            
            self.log_test("What-If Simulation", success, details, simulation if success else None)
            return success
        except Exception as e:
            self.log_test("What-If Simulation", False, f"Exception: {str(e)}")
            return False

    def test_credit_score_tracking(self):
        """Test credit score tracking"""
        if not self.user_profile:
            self.log_test("Credit Score Tracking", False, "No profile created for credit score tracking")
            return False
        
        try:
            response = requests.get(f"{self.api_url}/credit/score/{self.user_profile['id']}", timeout=10)
            success = response.status_code == 200
            
            if success:
                scores = response.json()
                details = f"Retrieved {len(scores)} credit score entries"
                if scores:
                    latest_score = scores[-1]
                    details += f", Latest score: {latest_score['score']}"
            else:
                details = f"Status: {response.status_code}, Response: {response.text}"
            
            self.log_test("Credit Score Tracking", success, details, scores if success else None)
            return success
        except Exception as e:
            self.log_test("Credit Score Tracking", False, f"Exception: {str(e)}")
            return False

    def test_different_loan_types(self):
        """Test EMI calculation for different loan types"""
        loan_types = ["personal", "education", "home"]
        all_passed = True
        
        for loan_type in loan_types:
            try:
                emi_data = {
                    "loan_type": loan_type,
                    "principal": 1000000,
                    "interest_rate": 12.5 if loan_type == "personal" else (9.5 if loan_type == "education" else 8.5),
                    "tenure_months": 60
                }
                
                response = requests.post(f"{self.api_url}/emi/calculate", json=emi_data, timeout=10)
                success = response.status_code == 200
                
                if success:
                    emi_result = response.json()
                    details = f"{loan_type.title()} Loan - EMI: ₹{emi_result['monthly_emi']}"
                else:
                    details = f"Status: {response.status_code}"
                    all_passed = False
                
                self.log_test(f"EMI Calculation - {loan_type.title()} Loan", success, details)
            except Exception as e:
                self.log_test(f"EMI Calculation - {loan_type.title()} Loan", False, f"Exception: {str(e)}")
                all_passed = False
        
        return all_passed

    def run_all_tests(self):
        """Run all API tests"""
        print("🚀 Starting CreditCoach AI Backend API Tests")
        print(f"📍 Testing API at: {self.api_url}")
        print("=" * 60)
        
        # Test API health first
        if not self.test_api_health():
            print("❌ API is not accessible. Stopping tests.")
            return False
        
        # Core functionality tests
        self.test_create_profile()
        self.test_get_profile()
        self.test_get_all_profiles()
        self.test_update_profile()
        self.test_emi_calculation()
        self.test_loan_eligibility()
        self.test_whatif_simulation()
        self.test_credit_score_tracking()
        self.test_different_loan_types()
        
        # Print summary
        print("=" * 60)
        print(f"📊 Test Summary: {self.tests_passed}/{self.tests_run} tests passed")
        success_rate = (self.tests_passed / self.tests_run * 100) if self.tests_run > 0 else 0
        print(f"📈 Success Rate: {success_rate:.1f}%")
        
        if self.tests_passed == self.tests_run:
            print("🎉 All tests passed! Backend API is working correctly.")
        else:
            print("⚠️  Some tests failed. Check the details above.")
        
        return self.tests_passed == self.tests_run

    def get_test_summary(self):
        """Get test summary for reporting"""
        return {
            "total_tests": self.tests_run,
            "passed_tests": self.tests_passed,
            "success_rate": (self.tests_passed / self.tests_run * 100) if self.tests_run > 0 else 0,
            "test_results": self.test_results
        }

def main():
    tester = CreditCoachAPITester()
    success = tester.run_all_tests()
    
    # Save detailed results
    summary = tester.get_test_summary()
    with open('/app/backend_test_results.json', 'w') as f:
        json.dump(summary, f, indent=2)
    
    return 0 if success else 1

if __name__ == "__main__":
    sys.exit(main())