"""Multi-Source Sourcer agent package.

Public surface:

* :data:`sourcer_agent` - the ADK ``LlmAgent`` that orchestrates the
  four sub-sourcers and exposes them through a single tool.
* :data:`sourcer_parallel_agent` - an ADK ``ParallelAgent`` wrapping
  the four channels as sibling branches (best-effort; may be ``None``
  if the installed ADK lacks ``ParallelAgent``).
* :func:`run_sourcer` - the plain async fan-out used by tests and by
  callers who do not want to go through an LlmAgent.
* :class:`Candidate` - the canonical candidate schema.
* :func:`dedup_candidates` - the dedup helper.
"""

from .agent import (
    MODEL_NAME,
    run_sourcer,
    source_candidates_tool,
    sourcer_agent,
    sourcer_parallel_agent,
)
from .dedup import dedup_candidates
from .models import Candidate, CandidateSource

__all__ = [
    "Candidate",
    "CandidateSource",
    "MODEL_NAME",
    "dedup_candidates",
    "run_sourcer",
    "source_candidates_tool",
    "sourcer_agent",
    "sourcer_parallel_agent",
]
