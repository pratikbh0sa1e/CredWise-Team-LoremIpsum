"""
Firebase Auth Service
Verifies Firebase ID tokens and bridges to CredWise JWT system.
"""
import os
import logging
from pathlib import Path
from typing import Optional, Dict

logger = logging.getLogger(__name__)

_firebase_initialized = False


def init_firebase():
    """Initialize Firebase Admin SDK."""
    global _firebase_initialized
    if _firebase_initialized:
        return True

    try:
        import firebase_admin
        from firebase_admin import credentials

        # Try service account file first
        service_account_path = Path(__file__).parent.parent / "firebase-service-account.json"

        if service_account_path.exists():
            cred = credentials.Certificate(str(service_account_path))
            firebase_admin.initialize_app(cred)
            _firebase_initialized = True
            logger.info("Firebase initialized with service account file")
            return True

        # Fallback: use FIREBASE_SERVICE_ACCOUNT env var (for production/Render)
        service_account_json = os.environ.get("FIREBASE_SERVICE_ACCOUNT")
        if service_account_json:
            import json
            cred = credentials.Certificate(json.loads(service_account_json))
            firebase_admin.initialize_app(cred)
            _firebase_initialized = True
            logger.info("Firebase initialized with env var")
            return True

        logger.warning("Firebase service account not found — Firebase auth disabled")
        return False

    except Exception as e:
        logger.error(f"Firebase init failed: {e}")
        return False


def verify_firebase_token(id_token: str) -> Optional[Dict]:
    """
    Verify a Firebase ID token.
    Returns decoded token dict or None if invalid.
    """
    if not _firebase_initialized:
        if not init_firebase():
            return None

    try:
        from firebase_admin import auth
        decoded = auth.verify_id_token(id_token)
        return decoded
    except Exception as e:
        logger.warning(f"Firebase token verification failed: {e}")
        return None


def get_or_create_firebase_user(decoded_token: Dict) -> Dict:
    """
    Extract user info from decoded Firebase token.
    Returns a normalized user dict compatible with CredWise user schema.
    """
    uid = decoded_token.get("uid")
    email = decoded_token.get("email", "")
    name = decoded_token.get("name") or decoded_token.get("display_name") or email.split("@")[0]
    picture = decoded_token.get("picture", "")
    provider = decoded_token.get("firebase", {}).get("sign_in_provider", "password")

    return {
        "firebase_uid": uid,
        "email": email.lower(),
        "full_name": name,
        "picture": picture,
        "provider": provider,  # "password", "google.com", etc.
        "is_verified": decoded_token.get("email_verified", False),
    }
