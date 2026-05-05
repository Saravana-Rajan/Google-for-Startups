"""Multi-Source Sourcer agent for HireJays.

Given a refined JD (the output of the JD Refiner agent), this agent
fans out four independent sub-sourcers in parallel and returns a
deduplicated list of candidates.

The four channels are:

* **LinkedIn** - via the Apify ``apify/linkedin-jobs-scraper`` actor
* **Naukri**   - via Naukri's RSS application feed (``feedparser``)
* **Email**    - via the configured Gmail / IMAP inbox
* **GitHub**   - via the GitHub user search API

Two orchestration strategies are exposed:

1. :func:`run_sourcer` - a plain ``asyncio.gather`` fan-out. This is
   what callers use programmatically; it is the easiest to test.
2. :data:`sourcer_agent` - the ADK ``LlmAgent`` exported by this
   module. It exposes the dedup / scoring / orchestration as a tool
   and uses ``gemini-2.5-flash``. Internally it delegates to the same
   async functions.

We *also* attempt to construct an ADK :class:`ParallelAgent` over the
four sub-sourcers (each wrapped as a tiny :class:`BaseAgent`) and
expose it as :data:`sourcer_parallel_agent`. ADK ships
:class:`ParallelAgent` (in ``google.adk.agents``), so the import works
in the supported environment. If for any reason the import fails (older
ADK release, partial install) we fall back to ``None`` and callers
should use :func:`run_sourcer` directly.
"""

from __future__ import annotations

import asyncio
import json
import logging
from typing import Any, AsyncGenerator, Optional

from .dedup import dedup_candidates
from .models import Candidate
from .sources import (
    search_email_applications,
    search_github,
    search_linkedin,
    search_naukri,
)

logger = logging.getLogger(__name__)

MODEL_NAME = "gemini-2.5-flash"

# ---------------------------------------------------------------------------
# Plain-Python orchestrator (asyncio.gather fan-out)
# ---------------------------------------------------------------------------


async def run_sourcer(jd: dict[str, Any]) -> list[Candidate]:
    """Run all four sub-sourcers in parallel and return deduped candidates.

    Args:
        jd: Refined job description from the JD Refiner agent. Each
            sub-sourcer reads the keys it needs (``title``, ``location``,
            ``primary_skill``, etc.) and ignores the rest.

    Returns:
        Deduplicated list of :class:`Candidate` objects.
    """
    logger.info("Sourcer fan-out starting for JD title=%r", jd.get("title"))

    results = await asyncio.gather(
        search_linkedin(jd),
        search_naukri(jd),
        search_email_applications(jd),
        search_github(jd),
        return_exceptions=True,
    )

    flat: list[Candidate] = []
    for source_name, result in zip(
        ("linkedin", "naukri", "email", "github"), results, strict=True
    ):
        if isinstance(result, BaseException):
            logger.warning(
                "Sourcer channel %s failed: %s", source_name, result
            )
            continue
        flat.extend(result)

    deduped = dedup_candidates(flat)
    logger.info(
        "Sourcer fan-out done: %d raw -> %d unique candidates",
        len(flat),
        len(deduped),
    )
    return deduped


# ---------------------------------------------------------------------------
# ADK tool wrapper - exposes run_sourcer to an LlmAgent
# ---------------------------------------------------------------------------


async def source_candidates_tool(jd_json: str) -> str:
    """ADK tool wrapper around :func:`run_sourcer`.

    The LlmAgent passes the refined JD as a JSON string; we parse it,
    fan out, and return the deduplicated candidate list as JSON.

    Args:
        jd_json: JSON-encoded refined JD.

    Returns:
        JSON-encoded list of candidate dicts (one per unique person).
    """
    try:
        jd = json.loads(jd_json) if jd_json else {}
    except json.JSONDecodeError as exc:
        return json.dumps({"error": f"invalid jd_json: {exc}"})

    candidates = await run_sourcer(jd)
    return json.dumps([c.model_dump(mode="json") for c in candidates])


# ---------------------------------------------------------------------------
# ADK LlmAgent and (best-effort) ParallelAgent wiring
# ---------------------------------------------------------------------------

_INSTRUCTION = """\
You are the Sourcer agent for HireJays, an autonomous hiring platform.

You receive a refined Job Description (JD) as a JSON object. Your job:

1. Call the `source_candidates_tool` with the JD JSON. The tool fans out
   to LinkedIn, Naukri, Email, and GitHub in parallel and returns a
   deduplicated candidate list.
2. Briefly summarise the result for the coordinator: how many unique
   candidates were found, the source mix, and any obvious red flags
   (e.g. all candidates from a single source, unusually low count).
3. Return the candidate list verbatim as JSON in your final answer so
   downstream agents (resume_scorer) can consume it.

Do not invent candidates. If the tool returns an empty list, say so.
"""


sourcer_agent: Optional[Any] = None
sourcer_parallel_agent: Optional[Any] = None

try:
    from google.adk.agents import LlmAgent

    sourcer_agent = LlmAgent(
        name="sourcer",
        model=MODEL_NAME,
        description=(
            "Fans out four parallel sub-sourcers (LinkedIn, Naukri, Email, "
            "GitHub), deduplicates the results, and returns a unified "
            "candidate list for a refined JD."
        ),
        instruction=_INSTRUCTION,
        tools=[source_candidates_tool],
    )
except ImportError as exc:  # pragma: no cover - depends on install
    logger.warning(
        "google-adk not importable (%s); sourcer_agent unavailable. "
        "Use run_sourcer() directly.",
        exc,
    )


try:
    from google.adk.agents import LlmAgent as _LlmAgent  # noqa: F811
    from google.adk.agents import ParallelAgent

    def _make_channel_agent(
        channel_name: str, tool_fn: Any, description: str
    ) -> Any:
        """Wrap a single async source function as a tiny LlmAgent.

        The agent's only job is to call its bound tool and return the
        JSON result.
        """
        return _LlmAgent(
            name=f"sourcer_{channel_name}",
            model=MODEL_NAME,
            description=description,
            instruction=(
                f"Call the `{tool_fn.__name__}` tool with the JD JSON "
                "you received. Return the tool result verbatim."
            ),
            tools=[tool_fn],
        )

    async def _linkedin_tool(jd_json: str) -> str:
        """Run the LinkedIn sub-sourcer and return JSON results."""
        jd = json.loads(jd_json) if jd_json else {}
        candidates = await search_linkedin(jd)
        return json.dumps([c.model_dump(mode="json") for c in candidates])

    async def _naukri_tool(jd_json: str) -> str:
        """Run the Naukri sub-sourcer and return JSON results."""
        jd = json.loads(jd_json) if jd_json else {}
        candidates = await search_naukri(jd)
        return json.dumps([c.model_dump(mode="json") for c in candidates])

    async def _email_tool(jd_json: str) -> str:
        """Run the email-inbox sub-sourcer and return JSON results."""
        jd = json.loads(jd_json) if jd_json else {}
        candidates = await search_email_applications(jd)
        return json.dumps([c.model_dump(mode="json") for c in candidates])

    async def _github_tool(jd_json: str) -> str:
        """Run the GitHub sub-sourcer and return JSON results."""
        jd = json.loads(jd_json) if jd_json else {}
        candidates = await search_github(jd)
        return json.dumps([c.model_dump(mode="json") for c in candidates])

    sourcer_parallel_agent = ParallelAgent(
        name="sourcer_parallel",
        description=(
            "Runs the four candidate-sourcing sub-agents (LinkedIn, "
            "Naukri, Email, GitHub) in parallel branches."
        ),
        sub_agents=[
            _make_channel_agent(
                "linkedin",
                _linkedin_tool,
                "Sources Python developer profiles from LinkedIn via Apify.",
            ),
            _make_channel_agent(
                "naukri",
                _naukri_tool,
                "Sources job applications from Naukri's RSS feed.",
            ),
            _make_channel_agent(
                "email",
                _email_tool,
                "Sources applications from the recruiting inbox (Gmail/IMAP).",
            ),
            _make_channel_agent(
                "github",
                _github_tool,
                "Sources developer profiles from the GitHub user search API.",
            ),
        ],
    )
except ImportError as exc:  # pragma: no cover - depends on install
    logger.info(
        "ParallelAgent not available in this ADK install (%s); "
        "falling back to asyncio.gather via run_sourcer().",
        exc,
    )


__all__ = [
    "MODEL_NAME",
    "run_sourcer",
    "source_candidates_tool",
    "sourcer_agent",
    "sourcer_parallel_agent",
]


# Type-only helper - lets callers iterate the result of run_sourcer
# in a streaming fashion if/when we wire that in later.
async def _stream_results(  # pragma: no cover - placeholder
    jd: dict[str, Any],
) -> AsyncGenerator[Candidate, None]:
    for c in await run_sourcer(jd):
        yield c
