"""Resume Scorer agent package.

Ranks resumes against the refined JD using Gemini 2.5 multimodal native PDF
reading. Exports the ADK ``LlmAgent`` :data:`resume_scorer_agent`, the
convenience helper :func:`score_resume`, and the structured-output schema
:class:`ResumeScore`.
"""

from .agent import resume_scorer_agent, score_resume
from .scoring import ResumeScore

__all__ = ["resume_scorer_agent", "score_resume", "ResumeScore"]
