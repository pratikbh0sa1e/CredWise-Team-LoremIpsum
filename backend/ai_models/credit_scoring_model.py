"""
Advanced Credit Scoring Model using Machine Learning
Implements multiple algorithms for credit risk assessment
"""

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier, GradientBoostingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from sklearn.model_selection import train_test_split
from sklearn.metrics import classification_report, roc_auc_score
import joblib
from typing import Dict, List, Tuple, Optional
import logging
from datetime import datetime, timedelta
import json

logger = logging.getLogger(__name__)

class CreditScoringModel:
    """
    Advanced Credit Scoring Model with Explainable AI capabilities
    """
    
    def __init__(self):
        self.models = {
            'random_forest': RandomForestClassifier(n_estimators=100, random_state=42),
            'gradient_boosting': GradientBoostingClassifier(n_estimators=100, random_state=42),
            'logistic_regression': LogisticRegression(random_state=42)
        }
        self.scaler = StandardScaler()
        self.feature_names = [
            'monthly_income', 'monthly_expenses', 'existing_emis', 'age',
            'employment_stability', 'credit_history_length', 'payment_history_score',
            'credit_utilization_ratio', 'debt_to_income_ratio', 'loan_amount_ratio'
        ]
        self.is_trained = False
        
    def generate_synthetic_data(self, n_samples: int = 10000) -> pd.DataFrame:
        """Generate synthetic credit data for training"""
        np.random.seed(42)
        
        data = []
        for _ in range(n_samples):
            # Generate realistic financial profiles
            monthly_income = np.random.normal(75000, 25000)
            monthly_income = max(25000, monthly_income)  # Minimum income
            
            # Expenses correlated with income but with variation
            expense_ratio = np.random.beta(2, 3) * 0.7  # Most people spend 20-70% of income
            monthly_expenses = monthly_income * expense_ratio
            
            # Existing EMIs
            existing_emis = np.random.exponential(5000) if np.random.random() > 0.3 else 0
            existing_emis = min(existing_emis, monthly_income * 0.4)  # Cap at 40% of income
            
            age = np.random.normal(35, 10)
            age = max(18, min(65, age))
            
            # Employment stability (years in current job)
            employment_stability = np.random.exponential(3)
            employment_stability = min(employment_stability, 20)
            
            # Credit history length
            credit_history_length = max(0, age - 18 - np.random.exponential(2))
            
            # Payment history score (0-100)
            payment_history_score = np.random.beta(8, 2) * 100
            
            # Credit utilization ratio
            credit_utilization_ratio = np.random.beta(2, 5) * 100
            
            # Debt to income ratio
            debt_to_income_ratio = (existing_emis / monthly_income) * 100
            
            # Loan amount ratio (requested loan / annual income)
            requested_loan = np.random.uniform(100000, 2000000)
            loan_amount_ratio = (requested_loan / (monthly_income * 12)) * 100
            
            # Calculate credit score based on factors
            score_components = {
                'payment_history': payment_history_score * 0.35,
                'credit_utilization': max(0, (100 - credit_utilization_ratio)) * 0.30,
                'credit_history': min(credit_history_length * 10, 100) * 0.15,
                'debt_burden': max(0, (50 - debt_to_income_ratio) * 2) * 0.10,
                'income_stability': min(employment_stability * 10, 100) * 0.10
            }
            
            credit_score = sum(score_components.values())
            # Map 0-100 weighted score to FICO range (300-850)
            credit_score = 300 + (credit_score / 100) * 550
            credit_score = max(300, min(850, credit_score + np.random.normal(0, 30)))
            
            # Determine default risk (target variable)
            risk_factors = [
                debt_to_income_ratio > 40,  # High debt burden
                credit_utilization_ratio > 70,  # High credit utilization
                payment_history_score < 60,  # Poor payment history
                credit_score < 600,  # Low credit score
                loan_amount_ratio > 300,  # Requesting too much loan
                employment_stability < 1  # Job instability
            ]
            
            # Higher risk if multiple factors present
            risk_score = sum(risk_factors) + np.random.normal(0, 0.5)
            default_risk = 1 if risk_score > 2.5 else 0
            
            data.append({
                'monthly_income': monthly_income,
                'monthly_expenses': monthly_expenses,
                'existing_emis': existing_emis,
                'age': age,
                'employment_stability': employment_stability,
                'credit_history_length': credit_history_length,
                'payment_history_score': payment_history_score,
                'credit_utilization_ratio': credit_utilization_ratio,
                'debt_to_income_ratio': debt_to_income_ratio,
                'loan_amount_ratio': loan_amount_ratio,
                'credit_score': credit_score,
                'default_risk': default_risk
            })
        
        return pd.DataFrame(data)
    
    def prepare_features(self, data: pd.DataFrame) -> np.ndarray:
        """Prepare features for model training/prediction"""
        features = data[self.feature_names].copy()
        
        # Handle missing values
        features = features.fillna(features.median())
        
        return features.values
    
    def train_models(self, data: Optional[pd.DataFrame] = None) -> Dict[str, float]:
        """Train all credit scoring models"""
        if data is None:
            logger.info("Generating synthetic training data...")
            data = self.generate_synthetic_data()
        
        # Prepare features and target
        X = self.prepare_features(data)
        y = data['default_risk'].values
        
        # Split data
        X_train, X_test, y_train, y_test = train_test_split(
            X, y, test_size=0.2, random_state=42, stratify=y
        )
        
        # Scale features
        X_train_scaled = self.scaler.fit_transform(X_train)
        X_test_scaled = self.scaler.transform(X_test)
        
        results = {}
        
        # Train each model
        for name, model in self.models.items():
            logger.info(f"Training {name}...")
            
            if name == 'logistic_regression':
                model.fit(X_train_scaled, y_train)
                y_pred_proba = model.predict_proba(X_test_scaled)[:, 1]
            else:
                model.fit(X_train, y_train)
                y_pred_proba = model.predict_proba(X_test)[:, 1]
            
            # Calculate AUC score
            auc_score = roc_auc_score(y_test, y_pred_proba)
            results[name] = auc_score
            
            logger.info(f"{name} AUC Score: {auc_score:.4f}")
        
        self.is_trained = True
        logger.info("Model training completed successfully!")
        
        return results
    
    def predict_credit_score(self, user_data: Dict) -> Dict[str, float]:
        """Predict credit score based on user financial data"""
        
        # Extract user data with defaults
        monthly_income = user_data.get('monthly_income', 50000)
        monthly_expenses = user_data.get('monthly_expenses', 25000)
        existing_emis = user_data.get('existing_emis', 0)
        age = user_data.get('age', 30)
        employment_stability = user_data.get('employment_stability', 2)
        credit_history_length = user_data.get('credit_history_length', 5)
        payment_history_score = user_data.get('payment_history_score', 85)
        credit_utilization_ratio = user_data.get('credit_utilization_ratio', 25)
        debt_to_income_ratio = user_data.get('debt_to_income_ratio', 20)
        
        # Calculate credit score using the same algorithm as synthetic data
        score_components = {
            'payment_history': payment_history_score * 0.35,
            'credit_utilization': max(0, (100 - credit_utilization_ratio)) * 0.30,
            'credit_history': min(credit_history_length * 10, 100) * 0.15,
            'debt_burden': max(0, (50 - debt_to_income_ratio) * 2) * 0.10,
            'income_stability': min(employment_stability * 10, 100) * 0.10
        }
        
        base_score = sum(score_components.values())
        
        # Map weighted score (0-100 range) to Indian CIBIL range (300-900)
        # base_score of 0 → 300, base_score of 100 → 900
        cibil_score = 300 + (base_score / 100) * 600
        predicted_score = round(max(300, min(900, cibil_score)), 1)
        
        return {
            'predicted_score': predicted_score,
            'base_score': base_score,
            'score_components': score_components,
            'factors': {
                'payment_history': f"{payment_history_score}/100",
                'credit_utilization': f"{credit_utilization_ratio}%",
                'credit_history_length': f"{credit_history_length} years",
                'debt_to_income_ratio': f"{debt_to_income_ratio:.1f}%",
                'employment_stability': f"{employment_stability} years"
            }
        }
    
    def predict_default_probability(self, user_data: Dict) -> Dict[str, float]:
        """Predict default probability using ensemble of models"""
        if not self.is_trained:
            logger.warning("Models not trained. Training with synthetic data...")
            self.train_models()
        
        # Convert user data to feature vector
        features = np.array([[
            user_data.get('monthly_income', 50000),
            user_data.get('monthly_expenses', 25000),
            user_data.get('existing_emis', 0),
            user_data.get('age', 30),
            user_data.get('employment_stability', 2),
            user_data.get('credit_history_length', 5),
            user_data.get('payment_history_score', 75),
            user_data.get('credit_utilization_ratio', 30),
            user_data.get('debt_to_income_ratio', 20),
            user_data.get('loan_amount_ratio', 200)
        ]])
        
        predictions = {}
        
        # Get predictions from each model
        for name, model in self.models.items():
            if name == 'logistic_regression':
                features_scaled = self.scaler.transform(features)
                prob = model.predict_proba(features_scaled)[0, 1]
            else:
                prob = model.predict_proba(features)[0, 1]
            
            predictions[name] = float(prob)
        
        # Ensemble prediction (weighted average)
        ensemble_prob = (
            predictions['random_forest'] * 0.4 +
            predictions['gradient_boosting'] * 0.4 +
            predictions['logistic_regression'] * 0.2
        )
        
        predictions['ensemble'] = ensemble_prob
        
        return predictions
    
    def get_feature_importance(self, model_name: str = 'random_forest') -> Dict[str, float]:
        """Get feature importance for explainability"""
        if not self.is_trained:
            raise ValueError("Models must be trained first")
        
        if model_name not in self.models:
            raise ValueError(f"Model {model_name} not found")
        
        model = self.models[model_name]
        
        if hasattr(model, 'feature_importances_'):
            importances = model.feature_importances_
            return dict(zip(self.feature_names, importances))
        else:
            # For logistic regression, use coefficient magnitudes
            importances = np.abs(model.coef_[0])
            return dict(zip(self.feature_names, importances))
    
    def explain_prediction(self, user_data: Dict) -> Dict:
        """Provide detailed explanation for credit decision"""
        predictions = self.predict_default_probability(user_data)
        feature_importance = self.get_feature_importance()
        
        # Calculate user's feature values
        user_features = {
            'monthly_income': user_data.get('monthly_income', 50000),
            'monthly_expenses': user_data.get('monthly_expenses', 25000),
            'existing_emis': user_data.get('existing_emis', 0),
            'age': user_data.get('age', 30),
            'employment_stability': user_data.get('employment_stability', 2),
            'credit_history_length': user_data.get('credit_history_length', 5),
            'payment_history_score': user_data.get('payment_history_score', 75),
            'credit_utilization_ratio': user_data.get('credit_utilization_ratio', 30),
            'debt_to_income_ratio': user_data.get('debt_to_income_ratio', 20),
            'loan_amount_ratio': user_data.get('loan_amount_ratio', 200)
        }
        
        # Risk assessment
        risk_level = "Low"
        if predictions['ensemble'] > 0.7:
            risk_level = "High"
        elif predictions['ensemble'] > 0.3:
            risk_level = "Medium"
        
        # Generate explanations
        explanations = []
        recommendations = []
        
        # Analyze each factor
        if user_features['debt_to_income_ratio'] > 40:
            explanations.append("High debt-to-income ratio increases risk")
            recommendations.append("Consider reducing existing debts or increasing income")
        
        if user_features['credit_utilization_ratio'] > 70:
            explanations.append("High credit utilization indicates financial stress")
            recommendations.append("Reduce credit card balances to below 30% of limits")
        
        if user_features['payment_history_score'] < 70:
            explanations.append("Poor payment history is a major risk factor")
            recommendations.append("Focus on making all payments on time")
        
        if user_features['employment_stability'] < 2:
            explanations.append("Short employment history increases uncertainty")
            recommendations.append("Build employment stability before applying for large loans")
        
        # Positive factors
        if user_features['payment_history_score'] > 80:
            explanations.append("Excellent payment history reduces risk")
        
        if user_features['debt_to_income_ratio'] < 30:
            explanations.append("Low debt burden is favorable")
        
        return {
            'default_probability': predictions['ensemble'],
            'risk_level': risk_level,
            'model_predictions': predictions,
            'feature_importance': feature_importance,
            'explanations': explanations,
            'recommendations': recommendations,
            'user_features': user_features
        }
    
    def save_models(self, filepath: str):
        """Save trained models to disk"""
        if not self.is_trained:
            raise ValueError("Models must be trained before saving")
        
        model_data = {
            'models': self.models,
            'scaler': self.scaler,
            'feature_names': self.feature_names,
            'is_trained': self.is_trained
        }
        
        joblib.dump(model_data, filepath)
        logger.info(f"Models saved to {filepath}")
    
    def load_models(self, filepath: str):
        """Load trained models from disk"""
        try:
            model_data = joblib.load(filepath)
            self.models = model_data['models']
            self.scaler = model_data['scaler']
            self.feature_names = model_data['feature_names']
            self.is_trained = model_data['is_trained']
            logger.info(f"Models loaded from {filepath}")
        except Exception as e:
            logger.error(f"Error loading models: {e}")
            raise

# Global model instance
credit_model = CreditScoringModel()

def initialize_credit_model():
    """Initialize and train the credit scoring model"""
    from pathlib import Path
    model_path = str(Path(__file__).parent.parent / 'credit_models.pkl')
    try:
        # Try to load pre-trained models using absolute path
        credit_model.load_models(model_path)
        logger.info(f"Loaded pre-trained credit models from {model_path}")
    except Exception as load_err:
        # Train new models if loading fails
        logger.info(f"Training new credit models (reason: {load_err})...")
        credit_model.train_models()
        try:
            credit_model.save_models(model_path)
        except Exception as e:
            logger.warning(f"Could not save models: {e}")
    
    return credit_model