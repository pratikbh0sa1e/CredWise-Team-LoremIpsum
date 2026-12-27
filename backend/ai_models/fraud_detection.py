"""
AI-Powered Fraud Detection System for Credit Applications
"""

import numpy as np
import pandas as pd
from typing import Dict, List, Tuple, Optional
from datetime import datetime, timedelta
import logging
from dataclasses import dataclass
from enum import Enum
import hashlib
import re

logger = logging.getLogger(__name__)

class FraudRiskLevel(Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"

@dataclass
class FraudAlert:
    risk_level: FraudRiskLevel
    confidence: float  # 0-1
    fraud_type: str
    description: str
    indicators: List[str]
    recommended_actions: List[str]

class FraudDetectionEngine:
    """
    Advanced AI-powered fraud detection system for credit applications
    """
    
    def __init__(self):
        self.suspicious_patterns = {
            'income_patterns': {
                'round_numbers': r'^[1-9]0{4,}$',  # Suspiciously round numbers
                'unrealistic_income': lambda x: x > 2000000 or x < 10000,
                'income_expense_mismatch': lambda income, expense: expense > income * 0.9
            },
            'personal_info': {
                'fake_email_patterns': [
                    r'.*temp.*@.*',
                    r'.*fake.*@.*',
                    r'.*test.*@.*',
                    r'.*\d{10,}@.*'  # Too many consecutive digits
                ],
                'suspicious_names': [
                    r'^[a-z]+$',  # All lowercase
                    r'^[A-Z]+$',  # All uppercase
                    r'.*\d.*',    # Contains numbers
                    r'^.{1,2}$'   # Too short
                ]
            },
            'behavioral_patterns': {
                'rapid_applications': 3,  # More than 3 applications in short time
                'inconsistent_data': 0.3,  # 30% data inconsistency threshold
                'unusual_timing': [0, 1, 2, 3, 4, 5]  # Applications at unusual hours
            }
        }
        
        self.application_history = {}  # In production, this would be a database
        
    def check_income_fraud(self, user_data: Dict) -> List[FraudAlert]:
        """Detect income-related fraud indicators"""
        alerts = []
        
        monthly_income = user_data.get('monthly_income', 0)
        monthly_expenses = user_data.get('monthly_expenses', 0)
        age = user_data.get('age', 25)
        employment_type = user_data.get('employment_type', 'salaried')
        
        # Check for suspiciously round income numbers
        income_str = str(int(monthly_income))
        if re.match(self.suspicious_patterns['income_patterns']['round_numbers'], income_str):
            alerts.append(FraudAlert(
                risk_level=FraudRiskLevel.MEDIUM,
                confidence=0.6,
                fraud_type="Suspicious Income Pattern",
                description="Income appears to be a suspiciously round number",
                indicators=[f"Income: ₹{monthly_income:,}"],
                recommended_actions=["Verify income documents", "Request salary slips"]
            ))
        
        # Check for unrealistic income
        if self.suspicious_patterns['income_patterns']['unrealistic_income'](monthly_income):
            risk_level = FraudRiskLevel.HIGH if monthly_income > 1500000 else FraudRiskLevel.MEDIUM
            alerts.append(FraudAlert(
                risk_level=risk_level,
                confidence=0.8,
                fraud_type="Unrealistic Income",
                description="Declared income is outside normal range",
                indicators=[f"Income: ₹{monthly_income:,}", f"Age: {age}"],
                recommended_actions=["Verify employment", "Request ITR documents", "Check bank statements"]
            ))
        
        # Check income vs expenses ratio
        if monthly_expenses > 0 and self.suspicious_patterns['income_patterns']['income_expense_mismatch'](monthly_income, monthly_expenses):
            alerts.append(FraudAlert(
                risk_level=FraudRiskLevel.HIGH,
                confidence=0.9,
                fraud_type="Income-Expense Mismatch",
                description="Expenses are unrealistically high compared to income",
                indicators=[f"Income: ₹{monthly_income:,}", f"Expenses: ₹{monthly_expenses:,}"],
                recommended_actions=["Verify expense claims", "Request bank statements", "Manual review required"]
            ))
        
        # Age vs income correlation check
        expected_max_income = self._calculate_expected_income_range(age, employment_type)[1]
        if monthly_income > expected_max_income * 2:
            alerts.append(FraudAlert(
                risk_level=FraudRiskLevel.MEDIUM,
                confidence=0.7,
                fraud_type="Age-Income Mismatch",
                description="Income is unusually high for declared age",
                indicators=[f"Age: {age}", f"Income: ₹{monthly_income:,}"],
                recommended_actions=["Verify age documents", "Check employment history"]
            ))
        
        return alerts
    
    def check_personal_info_fraud(self, user_data: Dict) -> List[FraudAlert]:
        """Detect fraud in personal information"""
        alerts = []
        
        name = user_data.get('name', '').strip()
        email = user_data.get('email', '').strip().lower()
        
        # Check for suspicious email patterns
        for pattern in self.suspicious_patterns['personal_info']['fake_email_patterns']:
            if re.match(pattern, email):
                alerts.append(FraudAlert(
                    risk_level=FraudRiskLevel.MEDIUM,
                    confidence=0.7,
                    fraud_type="Suspicious Email Pattern",
                    description="Email address matches suspicious patterns",
                    indicators=[f"Email: {email}"],
                    recommended_actions=["Verify email ownership", "Request alternative contact"]
                ))
                break
        
        # Check for suspicious name patterns
        for pattern in self.suspicious_patterns['personal_info']['suspicious_names']:
            if re.match(pattern, name):
                alerts.append(FraudAlert(
                    risk_level=FraudRiskLevel.MEDIUM,
                    confidence=0.6,
                    fraud_type="Suspicious Name Pattern",
                    description="Name format appears suspicious",
                    indicators=[f"Name: {name}"],
                    recommended_actions=["Verify identity documents", "Manual name verification"]
                ))
                break
        
        # Check for duplicate applications (simplified)
        user_hash = self._generate_user_hash(user_data)
        if user_hash in self.application_history:
            previous_apps = self.application_history[user_hash]
            if len(previous_apps) > 2:  # More than 2 previous applications
                alerts.append(FraudAlert(
                    risk_level=FraudRiskLevel.HIGH,
                    confidence=0.8,
                    fraud_type="Multiple Applications",
                    description="Multiple applications detected from same user",
                    indicators=[f"Previous applications: {len(previous_apps)}"],
                    recommended_actions=["Check application history", "Verify identity", "Manual review"]
                ))
        
        return alerts
    
    def check_behavioral_fraud(self, user_data: Dict, application_metadata: Dict) -> List[FraudAlert]:
        """Detect behavioral fraud patterns"""
        alerts = []
        
        # Check application timing
        current_hour = datetime.now().hour
        if current_hour in self.suspicious_patterns['behavioral_patterns']['unusual_timing']:
            alerts.append(FraudAlert(
                risk_level=FraudRiskLevel.LOW,
                confidence=0.4,
                fraud_type="Unusual Application Time",
                description="Application submitted at unusual hours",
                indicators=[f"Application time: {current_hour}:00"],
                recommended_actions=["Note for review", "Monitor for patterns"]
            ))
        
        # Check for data consistency
        consistency_score = self._calculate_data_consistency(user_data)
        if consistency_score < (1 - self.suspicious_patterns['behavioral_patterns']['inconsistent_data']):
            alerts.append(FraudAlert(
                risk_level=FraudRiskLevel.HIGH,
                confidence=0.8,
                fraud_type="Inconsistent Data",
                description="Data shows internal inconsistencies",
                indicators=[f"Consistency score: {consistency_score:.2f}"],
                recommended_actions=["Verify all provided information", "Request additional documents"]
            ))
        
        # Check device/IP patterns (simplified)
        ip_address = application_metadata.get('ip_address', '')
        user_agent = application_metadata.get('user_agent', '')
        
        if self._is_suspicious_ip(ip_address):
            alerts.append(FraudAlert(
                risk_level=FraudRiskLevel.MEDIUM,
                confidence=0.6,
                fraud_type="Suspicious IP Address",
                description="Application from suspicious IP address",
                indicators=[f"IP: {ip_address}"],
                recommended_actions=["Verify user location", "Additional identity verification"]
            ))
        
        return alerts
    
    def check_financial_pattern_fraud(self, user_data: Dict) -> List[FraudAlert]:
        """Detect fraud in financial patterns"""
        alerts = []
        
        monthly_income = user_data.get('monthly_income', 0)
        monthly_expenses = user_data.get('monthly_expenses', 0)
        existing_emis = user_data.get('existing_emis', 0)
        employment_type = user_data.get('employment_type', 'salaried')
        
        # Check for unrealistic expense patterns
        if monthly_expenses > 0 and monthly_income > 0:
            expense_ratio = monthly_expenses / monthly_income
            
            # Too low expenses (might be hiding true expenses)
            if expense_ratio < 0.15:
                alerts.append(FraudAlert(
                    risk_level=FraudRiskLevel.MEDIUM,
                    confidence=0.6,
                    fraud_type="Unrealistically Low Expenses",
                    description="Declared expenses are unusually low",
                    indicators=[f"Expense ratio: {expense_ratio:.1%}"],
                    recommended_actions=["Verify expense claims", "Request bank statements"]
                ))
            
            # Too high expenses
            elif expense_ratio > 0.8:
                alerts.append(FraudAlert(
                    risk_level=FraudRiskLevel.HIGH,
                    confidence=0.8,
                    fraud_type="Unrealistically High Expenses",
                    description="Declared expenses are unusually high",
                    indicators=[f"Expense ratio: {expense_ratio:.1%}"],
                    recommended_actions=["Verify financial stability", "Request detailed expense breakdown"]
                ))
        
        # Check EMI patterns
        if existing_emis > 0 and monthly_income > 0:
            emi_ratio = existing_emis / monthly_income
            if emi_ratio > 0.6:  # More than 60% of income in EMIs
                alerts.append(FraudAlert(
                    risk_level=FraudRiskLevel.HIGH,
                    confidence=0.9,
                    fraud_type="Excessive Existing EMIs",
                    description="Existing EMI burden is extremely high",
                    indicators=[f"EMI ratio: {emi_ratio:.1%}"],
                    recommended_actions=["Verify existing loans", "Check CIBIL report", "Assess repayment capacity"]
                ))
        
        return alerts
    
    def comprehensive_fraud_check(self, user_data: Dict, application_metadata: Optional[Dict] = None) -> Dict:
        """Perform comprehensive fraud detection analysis"""
        
        if application_metadata is None:
            application_metadata = {
                'ip_address': '127.0.0.1',
                'user_agent': 'Unknown',
                'timestamp': datetime.now()
            }
        
        all_alerts = []
        
        # Run all fraud checks
        all_alerts.extend(self.check_income_fraud(user_data))
        all_alerts.extend(self.check_personal_info_fraud(user_data))
        all_alerts.extend(self.check_behavioral_fraud(user_data, application_metadata))
        all_alerts.extend(self.check_financial_pattern_fraud(user_data))
        
        # Calculate overall fraud risk
        if not all_alerts:
            overall_risk = FraudRiskLevel.LOW
            risk_score = 0.1
        else:
            # Calculate weighted risk score
            risk_weights = {
                FraudRiskLevel.LOW: 0.2,
                FraudRiskLevel.MEDIUM: 0.5,
                FraudRiskLevel.HIGH: 0.8,
                FraudRiskLevel.CRITICAL: 1.0
            }
            
            total_weight = sum(risk_weights[alert.risk_level] * alert.confidence for alert in all_alerts)
            risk_score = min(1.0, total_weight / len(all_alerts))
            
            if risk_score >= 0.8:
                overall_risk = FraudRiskLevel.CRITICAL
            elif risk_score >= 0.6:
                overall_risk = FraudRiskLevel.HIGH
            elif risk_score >= 0.3:
                overall_risk = FraudRiskLevel.MEDIUM
            else:
                overall_risk = FraudRiskLevel.LOW
        
        # Store application for future reference
        user_hash = self._generate_user_hash(user_data)
        if user_hash not in self.application_history:
            self.application_history[user_hash] = []
        
        self.application_history[user_hash].append({
            'timestamp': datetime.now(),
            'risk_score': risk_score,
            'alerts_count': len(all_alerts)
        })
        
        # Generate recommendations based on risk level
        recommendations = self._generate_fraud_recommendations(overall_risk, all_alerts)
        
        return {
            'overall_risk_level': overall_risk.value,
            'risk_score': risk_score,
            'total_alerts': len(all_alerts),
            'alerts_by_type': self._group_alerts_by_type(all_alerts),
            'high_risk_alerts': [alert for alert in all_alerts if alert.risk_level in [FraudRiskLevel.HIGH, FraudRiskLevel.CRITICAL]],
            'all_alerts': all_alerts,
            'recommendations': recommendations,
            'requires_manual_review': overall_risk in [FraudRiskLevel.HIGH, FraudRiskLevel.CRITICAL],
            'auto_approval_eligible': overall_risk == FraudRiskLevel.LOW and len(all_alerts) == 0
        }
    
    def _calculate_expected_income_range(self, age: int, employment_type: str) -> Tuple[int, int]:
        """Calculate expected income range based on age and employment type"""
        base_income = {
            'salaried': 30000,
            'self_employed': 25000,
            'business_owner': 40000,
            'freelancer': 20000
        }.get(employment_type, 30000)
        
        # Income typically grows with age/experience
        experience_multiplier = 1 + (age - 22) * 0.1  # Assuming career starts at 22
        experience_multiplier = max(1, min(experience_multiplier, 4))  # Cap at 4x
        
        min_income = int(base_income * experience_multiplier * 0.5)
        max_income = int(base_income * experience_multiplier * 3)
        
        return min_income, max_income
    
    def _calculate_data_consistency(self, user_data: Dict) -> float:
        """Calculate internal consistency score of user data"""
        consistency_checks = []
        
        # Income vs age consistency
        age = user_data.get('age', 25)
        income = user_data.get('monthly_income', 0)
        min_expected, max_expected = self._calculate_expected_income_range(age, user_data.get('employment_type', 'salaried'))
        
        if min_expected <= income <= max_expected:
            consistency_checks.append(1.0)
        else:
            deviation = min(abs(income - min_expected), abs(income - max_expected)) / max_expected
            consistency_checks.append(max(0, 1 - deviation))
        
        # Expense vs income consistency
        expenses = user_data.get('monthly_expenses', 0)
        if income > 0:
            expense_ratio = expenses / income
            if 0.2 <= expense_ratio <= 0.7:  # Reasonable expense ratio
                consistency_checks.append(1.0)
            else:
                consistency_checks.append(max(0, 1 - abs(expense_ratio - 0.45) / 0.45))
        
        # EMI vs income consistency
        emis = user_data.get('existing_emis', 0)
        if income > 0:
            emi_ratio = emis / income
            if emi_ratio <= 0.5:  # Reasonable EMI ratio
                consistency_checks.append(1.0)
            else:
                consistency_checks.append(max(0, 1 - (emi_ratio - 0.5) / 0.5))
        
        return np.mean(consistency_checks) if consistency_checks else 0.5
    
    def _generate_user_hash(self, user_data: Dict) -> str:
        """Generate SHA-256 hash for user identification."""
        identifier = f"{user_data.get('name', '').strip().lower()}|{user_data.get('email', '').strip().lower()}|{user_data.get('age', 0)}"
        return hashlib.sha256(identifier.encode("utf-8")).hexdigest()
    
    def _is_suspicious_ip(self, ip_address: str) -> bool:
        """Check if IP address is suspicious (external threat intel hook in production)."""
        if not ip_address:
            return False
        # Do not flag local/private development addresses as fraud
        local_prefixes = ('10.', '192.168.', '127.', '::1', 'localhost')
        if any(ip_address.startswith(prefix) for prefix in local_prefixes):
            return False
        return False
    
    def _group_alerts_by_type(self, alerts: List[FraudAlert]) -> Dict[str, int]:
        """Group alerts by fraud type"""
        alert_counts = {}
        for alert in alerts:
            alert_counts[alert.fraud_type] = alert_counts.get(alert.fraud_type, 0) + 1
        return alert_counts
    
    def _generate_fraud_recommendations(self, risk_level: FraudRiskLevel, alerts: List[FraudAlert]) -> List[str]:
        """Generate recommendations based on fraud risk assessment"""
        recommendations = []
        
        if risk_level == FraudRiskLevel.CRITICAL:
            recommendations.extend([
                "REJECT application immediately",
                "Flag user for investigation",
                "Report to fraud prevention team",
                "Block future applications from this user"
            ])
        elif risk_level == FraudRiskLevel.HIGH:
            recommendations.extend([
                "Require manual review before approval",
                "Request additional documentation",
                "Conduct phone verification",
                "Verify employment and income sources"
            ])
        elif risk_level == FraudRiskLevel.MEDIUM:
            recommendations.extend([
                "Enhanced due diligence required",
                "Verify suspicious data points",
                "Consider reduced loan amount",
                "Monitor account closely if approved"
            ])
        else:  # LOW risk
            recommendations.extend([
                "Standard processing acceptable",
                "Routine verification sufficient",
                "Normal monitoring required"
            ])
        
        # Add specific recommendations based on alert types
        alert_types = {alert.fraud_type for alert in alerts}
        
        if "Income-Expense Mismatch" in alert_types:
            recommendations.append("Verify bank statements for 6 months")
        
        if "Multiple Applications" in alert_types:
            recommendations.append("Check for identity theft")
        
        if "Suspicious Email Pattern" in alert_types:
            recommendations.append("Verify email ownership with OTP")
        
        return list(set(recommendations))  # Remove duplicates

# Global fraud detection engine instance
fraud_detector = FraudDetectionEngine()