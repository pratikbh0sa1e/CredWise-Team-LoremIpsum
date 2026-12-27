"""
Gemini AI Client for Credit Score Improvement Advisor

Wraps google-generativeai SDK with streaming support and rule-based fallback.
"""

import os
import asyncio
import logging
from typing import AsyncGenerator, TYPE_CHECKING

if TYPE_CHECKING:
    from .gemini_advisor import EnrichedPayload

logger = logging.getLogger(__name__)

NO_ARITHMETIC_INSTRUCTION = (
    "You are a credit score improvement advisor. "
    "You will receive pre-calculated financial data. "
    "Do NOT perform any arithmetic or recalculate any numbers. "
    "Only interpret and explain the provided data in plain, friendly, actionable language. "
    "Structure your response with: a brief summary, 'Do This' tips (positive actions), "
    "'Don't Do That' warnings (behaviours to avoid), and a motivational closing line. "
    "Use bullet points. Keep it concise and practical."
)


class GeminiAdvisorClient:
    """Thin wrapper around google-generativeai SDK with fallback mode."""

    def __init__(self):
        self.api_key = os.environ.get("GEMINI_API_KEY")
        self.model_name = os.environ.get("GEMINI_MODEL", "gemini-3.1-flash-lite-preview")
        self._client = None
        self._available = False
        self._initialize()

    def _initialize(self):
        if not self.api_key:
            logger.warning("GEMINI_API_KEY not set — credit advisor will use rule-based fallback")
            return
        try:
            import google.generativeai as genai
            genai.configure(api_key=self.api_key)
            self._client = genai.GenerativeModel(
                model_name=self.model_name,
                system_instruction=NO_ARITHMETIC_INSTRUCTION,
            )
            self._available = True
            logger.info("Gemini advisor client initialised (model: %s)", self.model_name)
        except ImportError:
            logger.warning("google-generativeai not installed — using fallback mode")
        except Exception as exc:
            logger.error("Failed to initialise Gemini client: %s", exc)

    def is_available(self) -> bool:
        return self._available

    def _build_prompt(self, payload: "EnrichedPayload") -> str:
        """Build a structured prompt from the enriched payload. No arithmetic delegated to Gemini."""
        band_info = (
            f"next milestone: {payload.next_threshold} ({payload.points_to_next} points away)"
            if payload.next_threshold
            else "already in the Excellent band — congratulations!"
        )

        quick_wins = ", ".join(f.label for f in payload.quick_wins) or "none identified"
        long_game = ", ".join(f.label for f in payload.long_game_items) or "none identified"
        top_issues = "\n".join(
            f"  - {f.label}: score {f.score:.0f}/100, contribution {f.contribution:+.1f} pts"
            for f in payload.ranked_factors[:3]
        )

        return (
            f"Current credit score: {payload.current_score}\n"
            f"Projected score after simulated action: {payload.projected_score}\n"
            f"Score change: {payload.score_delta:+d} points\n\n"
            f"Score band: {payload.current_band} ({payload.current_band_range[0]}–{payload.current_band_range[1]})\n"
            f"Next milestone: {band_info}\n\n"
            f"Top factors dragging the score (pre-calculated):\n{top_issues}\n\n"
            f"Quick wins (improvable within 30 days): {quick_wins}\n"
            f"Long-game improvements (30+ days): {long_game}\n\n"
            f"Simulated action: {payload.simulator_context.get('action_type', 'unknown')} "
            f"with parameters {payload.simulator_context.get('parameters', {})}\n\n"
            "Based solely on the pre-calculated data above, provide personalised credit improvement advice."
        )

    async def stream_advice(self, payload: "EnrichedPayload") -> AsyncGenerator[str, None]:
        """Stream advice from Gemini. Falls back to rule-based on error/timeout."""
        if not self.is_available():
            async for chunk in self._fallback_stream(payload):
                yield chunk
            return

        prompt = self._build_prompt(payload)
        try:
            import google.generativeai as genai

            loop = asyncio.get_event_loop()

            def _generate():
                return self._client.generate_content(prompt, stream=True)

            response = await asyncio.wait_for(
                loop.run_in_executor(None, _generate),
                timeout=15.0,
            )

            for chunk in response:
                if chunk.text:
                    yield chunk.text

        except asyncio.TimeoutError:
            logger.warning("Gemini API timed out — switching to fallback")
            async for chunk in self._fallback_stream(payload):
                yield chunk
        except Exception as exc:
            logger.error("Gemini API error: %s — switching to fallback", exc)
            async for chunk in self._fallback_stream(payload):
                yield chunk

    async def _fallback_stream(self, payload: "EnrichedPayload") -> AsyncGenerator[str, None]:
        """Rule-based fallback that yields the same SSE-compatible text chunks."""
        delta_sign = "+" if payload.score_delta >= 0 else ""
        top_factor = payload.ranked_factors[0] if payload.ranked_factors else None

        band_line = (
            f"You need **{payload.points_to_next} more points** to reach the **{payload.next_threshold}** threshold."
            if payload.next_threshold
            else "You're already in the **Excellent** band — keep it up!"
        )

        lines = [
            f"## Credit Score Advisor\n\n",
            f"Your simulated action results in a **{delta_sign}{payload.score_delta} point** change "
            f"(from **{payload.current_score}** → **{payload.projected_score}**).\n\n",
            f"You are currently in the **{payload.current_band}** band. {band_line}\n\n",
        ]

        if top_factor:
            lines.append(
                f"### Top Priority\n"
                f"**{top_factor.label}** is your biggest opportunity "
                f"(current score: {top_factor.score:.0f}/100).\n\n"
            )

        if payload.quick_wins:
            lines.append("### ⚡ Quick Wins (within 30 days)\n")
            for f in payload.quick_wins:
                lines.append(f"- Improve **{f.label}** for a fast score boost.\n")
            lines.append("\n")

        if payload.long_game_items:
            lines.append("### 📈 Long Game (30+ days)\n")
            for f in payload.long_game_items:
                lines.append(f"- Work on **{f.label}** for sustained improvement.\n")
            lines.append("\n")

        lines.append(
            "### ❌ Don't Do That\n"
            "- Avoid missing EMI payments — payment history is 35% of your score.\n"
            "- Don't close old credit cards; they help your credit age.\n"
            "- Avoid applying for multiple loans in a short period.\n\n"
        )

        lines.append("_Keep making consistent, positive financial decisions and your score will follow._\n")

        for line in lines:
            yield line
            await asyncio.sleep(0)  # yield control to event loop


# Module-level singleton
gemini_advisor_client = GeminiAdvisorClient()
