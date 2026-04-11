"""
Credit Score Improvement Advisor — Factor Calculation & Enriched Payload

All FICO factor scores and improvement rankings are computed here.
Gemini only receives pre-calculated data and narrates it.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from typing import Any, AsyncGenerator, Dict, List, Optional, Tuple

logger = logging.getLogger(__name__)

# ── FICO factor weights ────────────────────────────────────────────────────────
FACTOR_WEIGHTS: Dict[str, float] = {
    "payment_history":    0.35,
    "credit_utilization": 0.30,
    "credit_age":         0.15,
    "hard_inquiries":     0.10,
    "credit_mix":         0.10,
}

FACTOR_LABELS: Dict[str, str] = {
    "payment_history":    "Payment History",
    "credit_utilization": "Credit Utilization",
    "credit_age":         "Credit Age",
    "hard_inquiries":     "Hard Inquiries",
    "credit_mix":         "Credit Mix",
}

QUICK_WIN_FACTORS = {"credit_utilization", "hard_inquiries"}
LONG_GAME_FACTORS = {"payment_history", "credit_age", "credit_mix"}

# (band_label, band_min_inclusive, band_max_exclusive)
SCORE_BANDS: List[Tuple[str, int, int]] = [
    ("Poor",      500, 580),
    ("Fair",      580, 670),
    ("Good",      670, 740),
    ("Very Good", 740, 800),
    ("Excellent", 800, 851),   # 851 is sentinel — no next band
]


# ── Data classes ───────────────────────────────────────────────────────────────

@dataclass
class RankedFactor:
    name: str
    label: str
    score: float            # 0–100
    contribution: float     # signed delta contribution (pts)
    classification: str     # "quick_win" | "long_game"


@dataclass
class EnrichedPayload:
    factor_scores: Dict[str, float]
    score_delta: int
    ranked_factors: List[RankedFactor]
    quick_wins: List[RankedFactor]
    long_game_items: List[RankedFactor]
    current_band: str
    current_band_range: Tuple[int, int]
    next_threshold: Optional[int]
    points_to_next: Optional[int]
    simulator_context: Dict[str, Any]
    current_score: int
    projected_score: int


# ── Factor score computation ───────────────────────────────────────────────────

def _clamp(value: float, lo: float = 0.0, hi: float = 100.0) -> float:
    return max(lo, min(hi, value))


def compute_factor_scores(
    current_score: int,
    action_type: str,
    parameters: Dict[str, Any],
    user_profile: Dict[str, Any],
) -> Dict[str, float]:
    """
    Compute a 0–100 score for each of the five FICO factors.
    Scores reflect the *projected* state after the simulated action.
    """
    scores: Dict[str, float] = {}

    # ── Payment History (35%) ──────────────────────────────────────────────────
    if action_type == "missed_emi":
        missed = int(parameters.get("missed_count", 1))
        # Each missed payment degrades payment history significantly
        scores["payment_history"] = _clamp(85 - missed * 20)
    elif action_type == "timely_payments":
        months = int(parameters.get("payment_months", 6))
        scores["payment_history"] = _clamp(60 + months * 1.5)
    else:
        # Neutral — derive from current score as proxy
        scores["payment_history"] = _clamp((current_score - 500) / 350 * 100 * 0.9)

    # ── Credit Utilization (30%) ───────────────────────────────────────────────
    if action_type == "credit_utilization":
        util = float(parameters.get("new_utilization", 30))
        # 0% util → 100 score; 100% util → 0 score; sweet spot <30%
        scores["credit_utilization"] = _clamp(100 - util)
    else:
        # Assume moderate utilization derived from profile
        scores["credit_utilization"] = _clamp(70 - (current_score < 650) * 20)

    # ── Credit Age (15%) ──────────────────────────────────────────────────────
    if action_type == "card_closure":
        age_years = float(parameters.get("card_age_years", 3))
        # Closing an old card reduces average age
        scores["credit_age"] = _clamp(50 - age_years * 5)
    else:
        age_months = user_profile.get("credit_age_months", 36)
        scores["credit_age"] = _clamp(min(100, age_months / 120 * 100))

    # ── Hard Inquiries (10%) ──────────────────────────────────────────────────
    if action_type == "new_loan":
        # New loan = hard inquiry
        scores["hard_inquiries"] = _clamp(60)
    else:
        scores["hard_inquiries"] = _clamp(80)

    # ── Credit Mix (10%) ──────────────────────────────────────────────────────
    account_types = user_profile.get("account_types", ["credit_card"])
    mix_score = min(100.0, len(set(account_types)) * 25.0)
    scores["credit_mix"] = _clamp(mix_score)

    return scores


def compute_projected_score(factor_scores: Dict[str, float], current_score: int = 500, simulation_score_change: Optional[int] = None) -> int:
    """
    If a real simulation score change is provided, use it directly.
    Otherwise fall back to mapping weighted factor scores to FICO range.
    """
    if simulation_score_change is not None:
        return int(max(300, min(850, current_score + simulation_score_change)))
    weighted_avg = sum(
        factor_scores[f] * w for f, w in FACTOR_WEIGHTS.items()
    )
    projected = weighted_avg / 100 * 350 + 500
    return int(round(max(500, min(850, projected))))


def compute_score_delta(current_score: int, projected_score: int) -> int:
    return projected_score - current_score


def rank_factors(
    factor_scores: Dict[str, float],
    current_score: int,
) -> List[RankedFactor]:
    """
    Rank factors by their individual weighted contribution to the score.
    Sorted descending (highest positive contribution first).
    """
    ranked: List[RankedFactor] = []
    for name, score in factor_scores.items():
        weight = FACTOR_WEIGHTS[name]
        # Contribution = how many FICO points this factor contributes
        contribution = score * weight / 100 * 350
        ranked.append(RankedFactor(
            name=name,
            label=FACTOR_LABELS[name],
            score=score,
            contribution=contribution,
            classification=classify_quick_win_or_long_game(name),
        ))
    ranked.sort(key=lambda f: f.contribution, reverse=True)
    return ranked


def classify_quick_win_or_long_game(factor: str) -> str:
    return "quick_win" if factor in QUICK_WIN_FACTORS else "long_game"


def get_score_band(score: int) -> Tuple[str, Tuple[int, int], Optional[int]]:
    """
    Returns (band_label, (band_min, band_max), next_threshold).
    next_threshold is None for Excellent band.
    """
    for i, (label, lo, hi) in enumerate(SCORE_BANDS):
        if lo <= score < hi:
            next_threshold = SCORE_BANDS[i + 1][1] if i + 1 < len(SCORE_BANDS) else None
            return label, (lo, hi - 1), next_threshold
    # Fallback for score == 850
    label, lo, hi = SCORE_BANDS[-1]
    return label, (lo, hi - 1), None


def build_enriched_payload(
    current_score: int,
    action_type: str,
    parameters: Dict[str, Any],
    user_profile: Dict[str, Any],
) -> EnrichedPayload:
    # Extract actual simulation result if passed through parameters
    simulation_score_change = parameters.pop("_simulation_score_change", None)
    simulation_predicted_score = parameters.pop("_simulation_predicted_score", None)

    factor_scores = compute_factor_scores(current_score, action_type, parameters, user_profile)

    if simulation_score_change is not None:
        projected_score = int(max(300, min(850, current_score + simulation_score_change)))
        score_delta = simulation_score_change
    else:
        projected_score = compute_projected_score(factor_scores, current_score)
        score_delta = compute_score_delta(current_score, projected_score)

    ranked = rank_factors(factor_scores, current_score)
    band_label, band_range, next_threshold = get_score_band(current_score)
    points_to_next = (next_threshold - current_score) if next_threshold else None

    quick_wins = [f for f in ranked if f.classification == "quick_win"]
    long_game_items = [f for f in ranked if f.classification == "long_game"]

    return EnrichedPayload(
        factor_scores=factor_scores,
        score_delta=score_delta,
        ranked_factors=ranked,
        quick_wins=quick_wins,
        long_game_items=long_game_items,
        current_band=band_label,
        current_band_range=band_range,
        next_threshold=next_threshold,
        points_to_next=points_to_next,
        simulator_context={"action_type": action_type, "parameters": parameters},
        current_score=current_score,
        projected_score=projected_score,
    )


async def generate_advice_stream(
    current_score: int,
    action_type: str,
    parameters: Dict[str, Any],
    user_profile: Dict[str, Any],
) -> AsyncGenerator[str, None]:
    """Build enriched payload then stream advice from Gemini (or fallback)."""
    from .gemini_client import gemini_advisor_client

    payload = build_enriched_payload(current_score, action_type, parameters, user_profile)
    async for chunk in gemini_advisor_client.stream_advice(payload):
        yield chunk
