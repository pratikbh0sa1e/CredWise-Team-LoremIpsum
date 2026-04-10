"""
reCAPTCHA v3 Verification Service
Verifies tokens server-side before processing auth requests.
"""
import os
import logging
import requests

logger = logging.getLogger(__name__)

RECAPTCHA_SECRET = os.environ.get("RECAPTCHA_SECRET_KEY", "")
RECAPTCHA_VERIFY_URL = "https://www.google.com/recaptcha/api/siteverify"

# Minimum score to accept (0.0 = bot, 1.0 = human)
# 0.5 is Google's recommended threshold
MIN_SCORE = float(os.environ.get("RECAPTCHA_MIN_SCORE", "0.5"))


def verify_recaptcha(token: str, action: str = None) -> dict:
    """
    Verify a reCAPTCHA v3 token with Google.
    Returns dict with 'success', 'score', 'action'.
    If RECAPTCHA_SECRET_KEY is not set, skips verification (dev mode).
    """
    if not RECAPTCHA_SECRET:
        logger.debug("reCAPTCHA secret not set — skipping verification (dev mode)")
        return {"success": True, "score": 1.0, "action": action, "skipped": True}

    if not token:
        return {"success": False, "score": 0.0, "error": "No token provided"}

    try:
        resp = requests.post(
            RECAPTCHA_VERIFY_URL,
            data={"secret": RECAPTCHA_SECRET, "response": token},
            timeout=5,
        )
        result = resp.json()

        score = result.get("score", 0.0)
        success = result.get("success", False) and score >= MIN_SCORE

        # Optionally validate action matches expected
        if action and result.get("action") and result["action"] != action:
            logger.warning(
                f"reCAPTCHA action mismatch: expected '{action}', got '{result['action']}'"
            )
            success = False

        if not success:
            logger.warning(
                f"reCAPTCHA failed: success={result.get('success')}, "
                f"score={score}, errors={result.get('error-codes', [])}"
            )

        return {
            "success": success,
            "score": score,
            "action": result.get("action"),
            "errors": result.get("error-codes", []),
        }

    except Exception as e:
        logger.error(f"reCAPTCHA verification error: {e}")
        # Fail open in case of network issues — don't block legitimate users
        return {"success": True, "score": 0.5, "error": str(e), "fail_open": True}
