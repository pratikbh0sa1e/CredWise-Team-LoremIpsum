"""
v2 Router Integration

This module provides a way to integrate v2 routers with the main app
without modifying the CORE server.py file.

Usage in server.py (at the end, after app configuration):
    from api.v2_integration import integrate_v2_routers
    integrate_v2_routers(app)

Or run this file directly to test:
    python -m api.v2_integration
"""

import logging

logger = logging.getLogger(__name__)


def integrate_v2_routers(app):
    """
    Integrate all v2 routers with the FastAPI app.
    
    This function should be called from server.py after the main app configuration
    to add v2 feature routers without modifying CORE code.
    
    Args:
        app: FastAPI application instance
    """
    try:
        from api.v2.loan_recommendation_router import loan_recommendation_router
        from config.feature_flags import is_feature_enabled, get_feature_info
        
        # Only integrate if feature is enabled
        feature_info = get_feature_info("v2_ai_loan_recommendations")
        
        if feature_info and is_feature_enabled("v2_ai_loan_recommendations"):
            app.include_router(
                loan_recommendation_router,
                prefix="/api",
                tags=["v2-loan-recommendations"]
            )
            logger.info("✅ v2 Loan Recommendation router integrated")
            print("✅ v2 AI Loan Recommendations API enabled at /api/v2/loan-recommendations")
        else:
            logger.info("⏸️ v2 Loan Recommendation feature is disabled")
            print("⏸️ v2 AI Loan Recommendations API is disabled (feature flag off)")
            
    except ImportError as e:
        logger.warning(f"Could not import v2 routers: {e}")
        print(f"⚠️ v2 routers not available: {e}")
    except Exception as e:
        logger.error(f"Error integrating v2 routers: {e}")
        print(f"❌ Error integrating v2 routers: {e}")
    
    # Integrate AI Financial Assistant (F015)
    try:
        from modules.llm_financial_agent.router import router as ai_assistant_router
        from config.feature_flags import is_feature_enabled, get_feature_info
        
        feature_info = get_feature_info("v2_langgraph_ai_assistant")
        
        if feature_info and is_feature_enabled("v2_langgraph_ai_assistant"):
            app.include_router(ai_assistant_router)
            logger.info("✅ v2 AI Financial Assistant router integrated")
            print("✅ v2 AI Financial Assistant API enabled at /api/v2/ai-assistant")
        else:
            logger.info("⏸️ v2 AI Financial Assistant feature is disabled")
            print("⏸️ v2 AI Financial Assistant API is disabled (feature flag off)")
            
    except ImportError as e:
        logger.warning(f"Could not import AI Assistant router: {e}")
        print(f"⚠️ AI Assistant router not available: {e}")
    except Exception as e:
        logger.error(f"Error integrating AI Assistant router: {e}")
        print(f"❌ Error integrating AI Assistant router: {e}")

    # Integrate Credit Score Improvement Advisor (F016)
    try:
        from api.credit_advisor_router import credit_advisor_router
        from config.feature_flags import is_feature_enabled, get_feature_info

        feature_info = get_feature_info("v2_credit_advisor")

        if feature_info and is_feature_enabled("v2_credit_advisor"):
            app.include_router(credit_advisor_router, prefix="/api", tags=["credit-advisor"])
            logger.info("✅ Credit Advisor router integrated")
            print("✅ Credit Score Improvement Advisor API enabled at /api/credit/advisor")
        else:
            logger.info("⏸️ Credit Advisor feature is disabled")
            print("⏸️ Credit Score Improvement Advisor API is disabled (feature flag off)")

    except ImportError as e:
        logger.warning(f"Could not import Credit Advisor router: {e}")
        print(f"⚠️ Credit Advisor router not available: {e}")
    except Exception as e:
        logger.error(f"Error integrating Credit Advisor router: {e}")
        print(f"❌ Error integrating Credit Advisor router: {e}")


def get_v2_routes():
    """Get list of all v2 routes for documentation"""
    return {
        "v2_ai_loan_recommendations": {
            "base_path": "/api/v2/loan-recommendations",
            "endpoints": [
                {"method": "GET", "path": "/", "description": "Get personalized recommendations"},
                {"method": "POST", "path": "/analyze", "description": "Deep analysis with questionnaire"},
                {"method": "POST", "path": "/explain", "description": "Get reasoning chain explanation"},
                {"method": "GET", "path": "/behavioral-profile", "description": "Get behavioral profile"},
                {"method": "GET", "path": "/health", "description": "Health check"}
            ],
            "feature_flag": "v2_ai_loan_recommendations",
            "version": "2.0.0"
        }
    }


if __name__ == "__main__":
    # Test integration
    print("v2 Router Integration Module")
    print("=" * 40)
    
    routes = get_v2_routes()
    for feature, info in routes.items():
        print(f"\nFeature: {feature}")
        print(f"Base Path: {info['base_path']}")
        print(f"Endpoints:")
        for ep in info['endpoints']:
            print(f"  {ep['method']} {ep['path']} - {ep['description']}")
