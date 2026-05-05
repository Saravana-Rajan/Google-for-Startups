"""Resume Scorer agent.

Defines :data:`resume_scorer_agent`, an ADK :class:`LlmAgent` that reads a
candidate's resume PDF natively using Gemini 2.5 multimodal input (no OCR
required) and emits a structured :class:`ResumeScore` against a refined JD.

Also exposes the convenience helper :func:`score_resume`, which wraps the
agent in an in-memory ADK ``Runner`` so callers can pass raw PDF bytes plus a
JD dict and get a typed :class:`ResumeScore` back.

Vertex AI is configured via environment variables expected at process startup:

  * ``GOOGLE_GENAI_USE_VERTEXAI=true``
  * ``GOOGLE_CLOUD_PROJECT=gemini-enterprise-475109``
  * ``GOOGLE_CLOUD_LOCATION=us-central1``

These are set in the project's deployment manifests; the hackathon rules
require the Vertex AI client (not AI Studio).
"""

from __future__ import annotations

import json
import uuid
from typing import Any

from google.adk.agents import LlmAgent
from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.genai import types

from .prompts import SCORER_SYSTEM_PROMPT
from .scoring import ResumeScore

_APP_NAME = "aanya-resume-scorer"
_USER_ID = "aanya-system"
_MODEL = "gemini-2.5-flash"

resume_scorer_agent: LlmAgent = LlmAgent(
    name="resume_scorer_agent",
    model=_MODEL,
    instruction=SCORER_SYSTEM_PROMPT,
    output_schema=ResumeScore,
    description=(
        "Scores a candidate's resume PDF (0-100) against a refined JD using "
        "Gemini multimodal native PDF reading."
    ),
    # The scorer is a leaf agent: it must not transfer control elsewhere.
    disallow_transfer_to_parent=True,
    disallow_transfer_to_peers=True,
)


def _build_user_message(pdf_bytes: bytes, refined_jd: dict[str, Any]) -> types.Content:
    """Construct the multimodal user turn: PDF + JD JSON.

    Gemini 2.5 reads PDFs natively when given an ``inline_data`` part with
    ``mime_type='application/pdf'``. The JD is sent as a separate text part
    serialised as JSON so the model can reference structured fields.

    Args:
        pdf_bytes: Raw bytes of the resume PDF.
        refined_jd: Refined Job Description dict (the output of the JD Refiner
            agent).

    Returns:
        A ``types.Content`` user message containing the PDF as inline data and
        the JD as a JSON-stringified text part.
    """
    return types.Content(
        role="user",
        parts=[
            types.Part(
                inline_data=types.Blob(
                    mime_type="application/pdf",
                    data=pdf_bytes,
                ),
            ),
            types.Part(
                text=(
                    "Refined Job Description (JSON):\n"
                    + json.dumps(refined_jd, indent=2, ensure_ascii=False)
                    + "\n\nScore the attached resume PDF against this JD and "
                    "return a single JSON object matching the ResumeScore "
                    "schema."
                ),
            ),
        ],
    )


async def score_resume(pdf_bytes: bytes, refined_jd: dict[str, Any]) -> ResumeScore:
    """Score a single resume PDF against a refined JD.

    Spins up an in-memory ADK ``Runner`` around :data:`resume_scorer_agent`,
    sends the PDF + JD as a multimodal user turn, drains the event stream,
    and parses the final response into a :class:`ResumeScore`.

    Args:
        pdf_bytes: Raw bytes of the resume PDF (must be a real PDF; Gemini
            inspects the file content, not just the MIME type).
        refined_jd: Refined Job Description dict produced upstream by the
            JD Refiner agent.

    Returns:
        A validated :class:`ResumeScore`.

    Raises:
        RuntimeError: If the agent does not produce a final response, or if
            the final response is not parseable as a ``ResumeScore``.
    """
    session_service = InMemorySessionService()
    session = await session_service.create_session(
        app_name=_APP_NAME,
        user_id=_USER_ID,
    )
    runner = Runner(
        app_name=_APP_NAME,
        agent=resume_scorer_agent,
        session_service=session_service,
    )

    user_message = _build_user_message(pdf_bytes, refined_jd)

    final_text: str | None = None
    async for event in runner.run_async(
        user_id=_USER_ID,
        session_id=session.id,
        new_message=user_message,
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
        raise RuntimeError(
            "resume_scorer_agent produced no final text response."
        )

    try:
        return ResumeScore.model_validate_json(final_text)
    except Exception as exc:  # pragma: no cover - defensive path
        raise RuntimeError(
            f"Failed to parse ResumeScore from model output: {exc!r}\n"
            f"Raw output: {final_text[:1000]}"
        ) from exc


# A unique invocation id helper, exported for callers that want to correlate
# scorer runs with broader pipeline traces.
def new_invocation_id() -> str:
    """Return a fresh invocation id for use in pipeline-level tracing."""
    return f"score-{uuid.uuid4()}"
