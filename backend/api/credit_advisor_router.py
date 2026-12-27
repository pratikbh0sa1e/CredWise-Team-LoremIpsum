"""
Credit Score Improvement Advisor — FastAPI Router

POST /api/credit/advisor  →  SSE stream of AI-generated improvement tips.

Auth:      Bearer JWT (get_current_user from server.py)
Rate:      30 requests / 60 seconds per user (in-memory sliding window)
Response:  text/event-stream  (Server-Sent Events)
"""

from __future__ import annotations

import asyncio
import logging
import time
import uuid
from collections import defaultdict, deque
from typing import Any, Dict

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import StreamingResponse
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, Field, field_validator

logger = logging.getLogger(__name__)

credit_advisor_router = APIRouter(prefix="/credit", tags=["credit-advisor"])
security = HTTPBearer()

# ── Rate limiter (in-memory sliding window) ────────────────────────────────────
_RATE_LIMIT_REQUESTS = 30
_RATE_LIMIT_WINDOW = 60  # seconds
_rate_store: Dict[str, deque] = defaultdict(deque)


def _check_rate_limit(user_id: str) -> int:
    """
    Returns 0 if within limit, or seconds until next allowed request.
    Mutates _rate_store as a side effect.
    """
    now = time.monotonic()
    window = _rate_store[user_id]

    # Evict timestamps outside the window
    while window and window[0] < now - _RATE_LIMIT_WINDOW:
        window.popleft()

    if len(window) >= _RATE_LIMIT_REQUESTS:
        retry_after = int(_RATE_LIMIT_WINDOW - (now - window[0])) + 1
        return retry_after

    window.append(now)
    return 0


# ── Pydantic models ────────────────────────────────────────────────────────────

class SimulatorInput(BaseModel):
    action_type: str = Field(..., min_length=1)
    parameters: Dict[str, Any] = Field(default_factory=dict)


class UserProfileInput(BaseModel):
    monthly_income: float = Field(..., gt=0)
    monthly_expenses: float = Field(..., ge=0)
    existing_emis: float = Field(..., ge=0)
    age: int = Field(..., ge=18, le=100)
    employment_type: str = Field(..., min_length=1)
    credit_age_months: int = Field(default=36, ge=0)
    account_types: list = Field(default_factory=lambda: ["credit_card"])


class AdvisorRequest(BaseModel):
    current_credit_score: int = Field(..., ge=500, le=850)
    simulator_input: SimulatorInput
    user_profile: UserProfileInput

    @field_validator("current_credit_score")
    @classmethod
    def validate_score(cls, v: int) -> int:
        if not (500 <= v <= 850):
            raise ValueError("current_credit_score must be between 500 and 850")
        return v


# ── Auth dependency (re-uses server.py's get_current_user) ────────────────────

async def _get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
):
    """Delegate to server.py's get_current_user via import."""
    try:
        # Import lazily to avoid circular imports at module load time
        import sys
        import os
        # Ensure backend root is on path
        backend_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        if backend_root not in sys.path:
            sys.path.insert(0, backend_root)

        from server import get_current_user  # type: ignore
        return await get_current_user(credentials)
    except ImportError:
        # Fallback: minimal JWT decode if server.py unavailable in tests
        import jwt as pyjwt
        secret = os.environ.get("JWT_SECRET_KEY")
        if not secret:
            raise HTTPException(status_code=500, detail="Server authentication is not configured")
        try:
            payload = pyjwt.decode(
                credentials.credentials,
                secret,
                algorithms=["HS256"],
            )
            return {"user_id": payload.get("sub", "unknown"), "email": payload.get("email", "")}
        except Exception:
            raise HTTPException(status_code=401, detail="Invalid or expired token")


# ── SSE generator ──────────────────────────────────────────────────────────────

async def _sse_stream(request: AdvisorRequest):
    """Yield SSE-formatted chunks from the advisor service."""
    from services.ai.credit_advisor.gemini_advisor import generate_advice_stream

    user_profile_dict = {
        "monthly_income": request.user_profile.monthly_income,
        "monthly_expenses": request.user_profile.monthly_expenses,
        "existing_emis": request.user_profile.existing_emis,
        "age": request.user_profile.age,
        "employment_type": request.user_profile.employment_type,
        "credit_age_months": request.user_profile.credit_age_months,
        "account_types": request.user_profile.account_types,
    }

    try:
        async for chunk in generate_advice_stream(
            current_score=request.current_credit_score,
            action_type=request.simulator_input.action_type,
            parameters=request.simulator_input.parameters,
            user_profile=user_profile_dict,
        ):
            # Escape newlines inside the data field so SSE framing is preserved
            safe_chunk = chunk.replace("\n", "\\n")
            yield f"data: {safe_chunk}\n\n"
    except asyncio.CancelledError:
        logger.debug("Credit advisor SSE stream cancelled by client")
        return
    except Exception as exc:
        logger.error("Credit advisor stream error: %s", exc)
        yield f"data: ⚠️ An error occurred while generating advice. Please retry.\n\n"

    yield "data: [DONE]\n\n"


# ── Endpoint ───────────────────────────────────────────────────────────────────

@credit_advisor_router.post("/advisor")
async def credit_advisor(
    request: AdvisorRequest,
    current_user: dict = Depends(_get_current_user),
):
    """
    Stream personalised credit score improvement advice via SSE.

    The backend computes all FICO factor scores before calling Gemini.
    Gemini only interprets and narrates pre-calculated data.
    """
    user_id = str(current_user.get("id") or current_user.get("user_id") or current_user.get("uid") or "unknown")

    retry_after = _check_rate_limit(user_id)
    if retry_after:
        raise HTTPException(
            status_code=429,
            detail="Rate limit exceeded",
            headers={"Retry-After": str(retry_after)},
        )

    request_id = str(uuid.uuid4())

    return StreamingResponse(
        _sse_stream(request),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
            "X-Request-Id": request_id,
        },
    )
