"""
Feature Flags Configuration

Centralized feature flag management for v2+ features.
All new features should be registered here and start disabled.
"""

import os
import random
from typing import Optional, Dict, List

# Feature Flag Registry
FEATURE_FLAGS: Dict[str, Dict] = {
    "v2_ai_loan_recommendations": {
        "enabled": True,  # Enable for development/demo
        "rollout_percentage": 100,  # 100% rollout when enabled
        "allowed_users": [],  # Whitelist for testing (empty = all users when enabled)
        "description": "AI-powered personalized loan recommendations with GROQ LLM",
        "feature_id": "F014",
        "version": "v2.0.0"
    },
    "v2_langgraph_ai_assistant": {
        "enabled": True,  # Enable for development/demo
        "rollout_percentage": 100,  # 100% rollout when enabled
        "allowed_users": [],  # Whitelist for testing
        "description": "LangGraph-based AI Financial Assistant with streaming chat and RAG",
        "feature_id": "F015",
        "version": "v1.0.0"
    },
    "v2_credit_advisor": {
        "enabled": True,
        "rollout_percentage": 100,
        "allowed_users": [],
        "description": "Real-time AI credit score improvement advisor powered by Gemini",
        "feature_id": "F016",
        "version": "v1.0.0"
    }
}


def is_feature_enabled(feature_name: str, user_id: Optional[str] = None) -> bool:
    """
    Check if a feature is enabled.
    
    Args:
        feature_name: Name of the feature flag
        user_id: Optional user ID for user-specific rollout
        
    Returns:
        True if feature is enabled for this context
    """
    flag = FEATURE_FLAGS.get(feature_name)
    
    if not flag:
        return False
    
    if not flag.get("enabled", False):
        return False
    
    # Check user whitelist
    allowed_users = flag.get("allowed_users", [])
    if allowed_users and user_id:
        if user_id in allowed_users:
            return True
        # If whitelist exists but user not in it, check rollout percentage
    
    # Check rollout percentage
    rollout = flag.get("rollout_percentage", 0)
    if rollout >= 100:
        return True
    elif rollout <= 0:
        return False
    else:
        # Random rollout based on percentage
        return random.random() * 100 < rollout


def get_feature_info(feature_name: str) -> Optional[Dict]:
    """Get information about a feature flag"""
    return FEATURE_FLAGS.get(feature_name)


def get_all_features() -> Dict[str, Dict]:
    """Get all registered feature flags"""
    return FEATURE_FLAGS.copy()


def set_feature_enabled(feature_name: str, enabled: bool) -> bool:
    """
    Set feature enabled state (for admin use).
    
    Note: This only affects runtime state, not persisted.
    For production, use environment variables or database.
    """
    if feature_name in FEATURE_FLAGS:
        FEATURE_FLAGS[feature_name]["enabled"] = enabled
        return True
    return False


# Environment variable overrides
# Example: FEATURE_V2_AI_LOAN_RECOMMENDATIONS=true
def _apply_env_overrides():
    """Apply environment variable overrides for feature flags"""
    for feature_name in FEATURE_FLAGS:
        env_key = f"FEATURE_{feature_name.upper()}"
        env_value = os.environ.get(env_key)
        
        if env_value is not None:
            FEATURE_FLAGS[feature_name]["enabled"] = env_value.lower() in ('true', '1', 'yes')


# Apply overrides on module load
_apply_env_overrides()
