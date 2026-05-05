"""Pure-logic helper that runs Ananya's salary negotiation policy.

The function :func:`negotiate_salary` drives ``negotiator_agent``
through up to ``max_rounds`` of back-and-forth, applying the policy
encoded in :data:`agents.hr_negotiator.prompts.NEGOTIATOR_SYSTEM_PROMPT`.

It is deliberately separate from the live HeyGen runtime: the runtime
streams Ananya's voice; this helper produces the *structured* round
log (``list[SalaryNegotiation]``) that downstream scoring + persistence
consume.
"""

from __future__ import annotations

import json
import logging
from typing import Any

from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.genai import types

from .schemas import SalaryNegotiation

logger = logging.getLogger(__name__)

_APP_NAME = "aanya-hr-negotiator"
_USER_ID = "aanya-system"


# ---------------------------------------------------------------------------
# Public helper
# ---------------------------------------------------------------------------


async def negotiate_salary(
    jd_range_lpa: tuple[float, float],
    candidate_ask_lpa: float,
    max_rounds: int = 3,
) -> list[SalaryNegotiation]:
    """Run the salary negotiation loop and return every round.

    Drives the LLM-backed ``negotiator_agent`` through at most
    ``max_rounds`` exchanges. The candidate's *next* ask between rounds
    is approximated by linearly interpolating halfway between their
    previous ask and Ananya's previous offer -- a reasonable proxy when
    no live candidate is in the loop.

    Args:
        jd_range_lpa: ``(min, max)`` company-approved band, INR LPA.
        candidate_ask_lpa: The candidate's opening ask, INR LPA.
        max_rounds: Hard cap on rounds (policy spec is 3).

    Returns:
        Ordered list of :class:`SalaryNegotiation` rounds, terminating
        either when ``agreed`` becomes ``True`` or when ``max_rounds``
        is hit.

    Raises:
        ValueError: If ``jd_range_lpa`` is malformed or ``max_rounds``
            is non-positive.
    """

    if max_rounds < 1:
        raise ValueError("max_rounds must be >= 1")
    min_lpa, max_lpa = jd_range_lpa
    if min_lpa < 0 or max_lpa < min_lpa:
        raise ValueError(
            f"Invalid salary band: ({min_lpa}, {max_lpa}); expected non-negative min <= max."
        )

    # Imported lazily so unit tests can patch ``negotiator_agent`` on
    # the module without triggering ADK initialisation at import time.
    from .agent import negotiator_agent

    rounds: list[SalaryNegotiation] = []
    current_ask = candidate_ask_lpa

    session_service = InMemorySessionService()
    session = await session_service.create_session(
        app_name=_APP_NAME,
        user_id=_USER_ID,
    )
    runner = Runner(
        app_name=_APP_NAME,
        agent=negotiator_agent,
        session_service=session_service,
    )

    for round_no in range(1, max_rounds + 1):
        message = _build_round_message(
            jd_range_lpa=jd_range_lpa,
            candidate_ask_lpa=current_ask,
            round_no=round_no,
            max_rounds=max_rounds,
            prior_rounds=rounds,
        )

        final_text: str | None = None
        async for event in runner.run_async(
            user_id=_USER_ID,
            session_id=session.id,
            new_message=message,
        ):
            if (
                event.is_final_response()
                and event.content
                and event.content.parts
            ):
                final_text = "".join(
                    part.text
                    for part in event.content.parts
                    if part.text and not getattr(part, "thought", False)
                )

        if not final_text:
            logger.warning("negotiator_agent emitted no text on round %d", round_no)
            break

        try:
            negotiation = SalaryNegotiation.model_validate_json(final_text)
        except Exception as exc:  # pragma: no cover - defensive
            logger.warning(
                "Failed to parse SalaryNegotiation on round %d: %r; raw=%s",
                round_no,
                exc,
                final_text[:300],
            )
            break

        # Snap the offer back inside the company band if the LLM drifted.
        negotiation.ananya_offer_lpa = max(
            min_lpa, min(max_lpa, negotiation.ananya_offer_lpa)
        )
        # Force the round number to match the loop counter so the LLM
        # can never desync the transcript.
        negotiation.round_no = round_no

        rounds.append(negotiation)

        if negotiation.agreed:
            break

        # Candidate softens by half the gap between their ask and
        # Ananya's offer. If they're already at or below the offer
        # there's no further softening to do -- close the loop.
        next_ask = (current_ask + negotiation.ananya_offer_lpa) / 2.0
        if abs(next_ask - current_ask) < 0.05:
            break
        current_ask = next_ask

    return rounds


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------


def _build_round_message(
    jd_range_lpa: tuple[float, float],
    candidate_ask_lpa: float,
    round_no: int,
    max_rounds: int,
    prior_rounds: list[SalaryNegotiation],
) -> types.Content:
    """Construct the per-round user message for ``negotiator_agent``.

    Args:
        jd_range_lpa: Company-approved band ``(min, max)``.
        candidate_ask_lpa: Candidate's ask for this round.
        round_no: 1-indexed current round number.
        max_rounds: Hard cap on rounds.
        prior_rounds: Negotiation history so far.

    Returns:
        A single-part text :class:`types.Content` user message that
        embeds the policy inputs as a JSON payload.
    """

    payload: dict[str, Any] = {
        "salary_range_lpa": [jd_range_lpa[0], jd_range_lpa[1]],
        "candidate_ask_lpa": candidate_ask_lpa,
        "round_no": round_no,
        "max_rounds": max_rounds,
        "prior_rounds": [r.model_dump() for r in prior_rounds],
    }
    return types.Content(
        role="user",
        parts=[
            types.Part(
                text=(
                    "Negotiate the next round of compensation. Inputs (JSON):\n"
                    + json.dumps(payload, indent=2, ensure_ascii=False, default=str)
                    + "\n\nReturn ONE JSON object matching the SalaryNegotiation "
                    "schema for THIS round. No commentary."
                ),
            ),
        ],
    )


__all__: list[str] = ["negotiate_salary"]
