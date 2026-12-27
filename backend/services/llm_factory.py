"""
LLM Factory — Gemini primary, Groq fallback
Controlled via LLM_PROVIDER env var: "gemini" | "groq"

Usage:
    from services.llm_factory import get_llm, get_llm_with_tools
"""
import os
import logging
from typing import Optional

logger = logging.getLogger(__name__)

# Read config once at import time
LLM_PROVIDER = os.environ.get("LLM_PROVIDER", "gemini").lower()
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "")
GROQ_API_KEY = os.environ.get("GROQ_API_KEY", "")

# Model names
GEMINI_MODEL = os.environ.get("GEMINI_MODEL", "gemini-3.1-flash-lite-preview")
GROQ_MODEL = os.environ.get("GROQ_MODEL", "llama-3.3-70b-versatile")


def _build_gemini(temperature: float = 0.3):
    """Build Gemini LLM instance from GEMINI_MODEL env var."""
    from langchain_google_genai import ChatGoogleGenerativeAI
    return ChatGoogleGenerativeAI(
        model=GEMINI_MODEL,
        google_api_key=GEMINI_API_KEY,
        temperature=temperature,
        convert_system_message_to_human=True,  # Gemini doesn't support system role natively
    )


def _build_groq(temperature: float = 0.3):
    """Build Groq LLM instance."""
    from langchain_groq import ChatGroq
    return ChatGroq(
        api_key=GROQ_API_KEY,
        model=GROQ_MODEL,
        temperature=temperature,
    )


def get_llm(temperature: float = 0.3):
    """
    Get the configured LLM.
    - LLM_PROVIDER=gemini → Gemini (GEMINI_MODEL, default)
    - LLM_PROVIDER=groq   → Groq
    Falls back to Groq if Gemini key is missing.
    """
    if LLM_PROVIDER == "groq":
        logger.info(f"LLM: Using Groq ({GROQ_MODEL})")
        return _build_groq(temperature)

    # Default: Gemini
    if not GEMINI_API_KEY:
        logger.warning("GEMINI_API_KEY not set — falling back to Groq")
        return _build_groq(temperature)

    logger.info(f"LLM: Using Gemini ({GEMINI_MODEL})")
    return _build_gemini(temperature)


def get_llm_with_tools(tools: list, temperature: float = 0.3):
    """
    Get LLM with tools bound.
    Tries primary provider, falls back to Groq on failure.
    """
    try:
        llm = get_llm(temperature)
        return llm.bind_tools(tools), LLM_PROVIDER
    except Exception as e:
        logger.error(f"Primary LLM init failed ({LLM_PROVIDER}): {e}")
        if LLM_PROVIDER != "groq":
            logger.warning("Falling back to Groq for tool binding")
            groq_llm = _build_groq(temperature)
            return groq_llm.bind_tools(tools), "groq"
        raise


async def invoke_with_fallback(llm_with_tools, messages: list, config=None):
    """
    Invoke LLM with automatic fallback to Groq if Gemini fails.
    Use this in nodes instead of direct ainvoke.
    """
    try:
        return await llm_with_tools.ainvoke(messages, config=config)
    except Exception as e:
        error_str = str(e).lower()
        # Gemini-specific errors that warrant a fallback
        is_quota_error = any(k in error_str for k in [
            "quota", "rate limit", "resource_exhausted", "429", "503"
        ])

        if is_quota_error and LLM_PROVIDER == "gemini" and GROQ_API_KEY:
            logger.warning(f"Gemini quota/rate error — falling back to Groq: {e}")
            from langchain_groq import ChatGroq
            from .llm_factory import _build_groq
            # Get tools from the bound llm if possible
            try:
                tools = llm_with_tools.kwargs.get("tools", [])
                fallback = _build_groq().bind_tools(tools)
            except Exception:
                fallback = _build_groq()
            return await fallback.ainvoke(messages, config=config)

        raise
