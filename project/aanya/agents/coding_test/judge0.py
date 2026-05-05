"""Judge0 integration for the Coding Test Engine.

Judge0 (https://judge0.com) is a sandboxed code-execution service that
compiles, runs, and returns stdout/stderr/runtime/memory for arbitrary
source code. We use the RapidAPI-hosted ``judge0-ce`` plan because it
ships with a generous free tier and requires no self-hosting.

Two modes:
    * **Live**: when ``JUDGE0_RAPIDAPI_KEY`` is present in the environment,
      submissions are POSTed to RapidAPI with ``wait=true`` so we get a
      synchronous verdict. ``httpx.AsyncClient`` is used to keep the
      coroutine fully async.
    * **Stub**: when no API key is present, :func:`run_code` returns a
      synthetic :class:`TestCaseResult` that randomly accepts ~70% of
      cases. This lets the dev/demo loop work end-to-end without burning
      Judge0 quota and keeps the unit tests deterministic when seeded.

Language mapping (Judge0 CE language ids):

    +------------+----+
    | python     | 71 |
    | javascript | 63 |
    | java       | 62 |
    | cpp        | 54 |
    +------------+----+
"""

from __future__ import annotations

import base64
import logging
import os
import random
from typing import Any

import httpx

from .schemas import CodingLanguage, CodingTestStatus, TestCaseResult

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

#: Map of supported language identifier -> Judge0 CE language id.
JUDGE0_LANGUAGE_IDS: dict[CodingLanguage, int] = {
    "python": 71,  # Python (3.8.1)
    "javascript": 63,  # JavaScript (Node.js 12.14.0)
    "java": 62,  # Java (OpenJDK 13.0.1)
    "cpp": 54,  # C++ (GCC 9.2.0)
}

#: RapidAPI host for the Judge0 CE plan.
_RAPIDAPI_HOST = "judge0-ce.p.rapidapi.com"
_RAPIDAPI_BASE_URL = f"https://{_RAPIDAPI_HOST}"

#: Environment variable that holds the RapidAPI key. Absent -> stub mode.
_API_KEY_ENV = "JUDGE0_RAPIDAPI_KEY"

#: Seed env var to make stub mode deterministic in tests.
_STUB_SEED_ENV = "JUDGE0_STUB_SEED"

#: Probability a stub-mode test case is marked as accepted.
_STUB_PASS_PROBABILITY = 0.70

#: Map from Judge0 status id to our CodingTestStatus literal.
#: Reference: https://ce.judge0.com/statuses
_JUDGE0_STATUS_MAP: dict[int, CodingTestStatus] = {
    1: "wrong_answer",  # In Queue
    2: "wrong_answer",  # Processing
    3: "accepted",  # Accepted
    4: "wrong_answer",  # Wrong Answer
    5: "time_limit",  # Time Limit Exceeded
    6: "compile_error",  # Compilation Error
    7: "runtime_error",  # Runtime Error (SIGSEGV)
    8: "runtime_error",  # Runtime Error (SIGXFSZ)
    9: "runtime_error",  # Runtime Error (SIGFPE)
    10: "runtime_error",  # Runtime Error (SIGABRT)
    11: "runtime_error",  # Runtime Error (NZEC)
    12: "runtime_error",  # Runtime Error (Other)
    13: "runtime_error",  # Internal Error
    14: "runtime_error",  # Exec Format Error
}


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------


def is_stub_mode() -> bool:
    """Return ``True`` when no Judge0 API key is configured.

    Returns:
        ``True`` if the engine should use synthetic results, ``False`` if
        a live RapidAPI call should be made.
    """

    return not os.getenv(_API_KEY_ENV)


async def run_code(
    language: CodingLanguage,
    code: str,
    stdin: str,
    expected_stdout: str,
    time_limit: int = 2,
    memory_limit_mb: int = 256,
    test_case_index: int = 0,
) -> TestCaseResult:
    """Compile and run ``code`` against ``stdin``, comparing to ``expected_stdout``.

    In live mode this performs a single synchronous Judge0 submission via
    the RapidAPI ``judge0-ce`` host (``?wait=true``). In stub mode it
    fabricates a plausible :class:`TestCaseResult` so the rest of the
    pipeline can run without hitting the Judge0 quota.

    Args:
        language: One of ``python``/``javascript``/``java``/``cpp``.
        code: Candidate source code to compile and execute.
        stdin: Input fed to the candidate program on stdin.
        expected_stdout: Expected stdout used to set ``passed`` and to
            populate the ``expected_output`` field on the result.
        time_limit: Per-test wall-clock limit in seconds.
        memory_limit_mb: Per-test memory cap in megabytes.
        test_case_index: Index of this test inside its parent problem;
            propagated into the returned :class:`TestCaseResult`.

    Returns:
        A populated :class:`TestCaseResult`.
    """

    if is_stub_mode():
        return _stub_result(
            test_case_index=test_case_index,
            expected_stdout=expected_stdout,
        )

    return await _live_result(
        language=language,
        code=code,
        stdin=stdin,
        expected_stdout=expected_stdout,
        time_limit=time_limit,
        memory_limit_mb=memory_limit_mb,
        test_case_index=test_case_index,
    )


# ---------------------------------------------------------------------------
# Stub mode
# ---------------------------------------------------------------------------


def _stub_rng() -> random.Random:
    """Return a freshly seeded RNG for stub-mode results.

    Reads :envvar:`JUDGE0_STUB_SEED` to make tests deterministic; falls
    back to system entropy in normal dev usage.

    Returns:
        Configured :class:`random.Random` instance.
    """

    seed_str = os.getenv(_STUB_SEED_ENV)
    if seed_str is not None:
        try:
            return random.Random(int(seed_str))
        except ValueError:
            return random.Random(seed_str)
    return random.Random()


def _stub_result(test_case_index: int, expected_stdout: str) -> TestCaseResult:
    """Synthesise a :class:`TestCaseResult` without calling Judge0.

    Args:
        test_case_index: Index of the test inside its parent problem.
        expected_stdout: Echoed back as both ``expected_output`` and
            (when accepted) ``actual_output``.

    Returns:
        A :class:`TestCaseResult` that passes ~70% of the time.
    """

    rng = _stub_rng()
    passed = rng.random() < _STUB_PASS_PROBABILITY
    runtime_ms = round(rng.uniform(5.0, 250.0), 2)
    memory_kb = round(rng.uniform(8_000.0, 60_000.0), 2)

    if passed:
        return TestCaseResult(
            test_case_index=test_case_index,
            passed=True,
            actual_output=expected_stdout,
            expected_output=expected_stdout,
            runtime_ms=runtime_ms,
            memory_kb=memory_kb,
            status="accepted",
            error_message=None,
        )

    return TestCaseResult(
        test_case_index=test_case_index,
        passed=False,
        actual_output="<stub mismatch>",
        expected_output=expected_stdout,
        runtime_ms=runtime_ms,
        memory_kb=memory_kb,
        status="wrong_answer",
        error_message="Stub mode: synthetic wrong answer.",
    )


# ---------------------------------------------------------------------------
# Live mode
# ---------------------------------------------------------------------------


async def _live_result(
    language: CodingLanguage,
    code: str,
    stdin: str,
    expected_stdout: str,
    time_limit: int,
    memory_limit_mb: int,
    test_case_index: int,
) -> TestCaseResult:
    """POST the submission to Judge0 (RapidAPI) and parse the response.

    Args:
        language: Supported language identifier.
        code: Candidate source code.
        stdin: Standard input piped to the program.
        expected_stdout: Used as both the expected output and Judge0's
            built-in diff target (``expected_output`` field on the
            submission body).
        time_limit: Per-test wall-clock seconds.
        memory_limit_mb: Per-test memory cap in MB.
        test_case_index: Position of the test in its problem.

    Returns:
        Parsed :class:`TestCaseResult` reflecting Judge0's verdict.

    Raises:
        ValueError: If the language is not in the supported map.
    """

    if language not in JUDGE0_LANGUAGE_IDS:
        raise ValueError(f"Unsupported language for Judge0: {language!r}")

    api_key = os.environ[_API_KEY_ENV]
    headers = {
        "content-type": "application/json",
        "X-RapidAPI-Key": api_key,
        "X-RapidAPI-Host": _RAPIDAPI_HOST,
    }
    # base64 encoding sidesteps Judge0's strict UTF-8 sniffing on
    # multi-line / non-ASCII payloads. We pair it with the
    # ``base64_encoded=true`` query param below.
    payload: dict[str, Any] = {
        "language_id": JUDGE0_LANGUAGE_IDS[language],
        "source_code": _b64(code),
        "stdin": _b64(stdin),
        "expected_output": _b64(expected_stdout),
        "cpu_time_limit": float(time_limit),
        "memory_limit": memory_limit_mb * 1024,  # Judge0 wants KB.
    }
    params = {"base64_encoded": "true", "wait": "true", "fields": "*"}

    url = f"{_RAPIDAPI_BASE_URL}/submissions"
    async with httpx.AsyncClient(timeout=httpx.Timeout(30.0)) as client:
        response = await client.post(url, headers=headers, params=params, json=payload)

    if response.status_code >= 400:
        logger.warning(
            "Judge0 returned %s for test %d: %s",
            response.status_code,
            test_case_index,
            response.text[:300],
        )
        return TestCaseResult(
            test_case_index=test_case_index,
            passed=False,
            actual_output=None,
            expected_output=expected_stdout,
            runtime_ms=None,
            memory_kb=None,
            status="runtime_error",
            error_message=f"Judge0 HTTP {response.status_code}",
        )

    return _parse_judge0_payload(
        body=response.json(),
        expected_stdout=expected_stdout,
        test_case_index=test_case_index,
    )


def _b64(value: str) -> str:
    """Base64-encode a UTF-8 string for the Judge0 API.

    Args:
        value: Source text.

    Returns:
        Standard base64-encoded ASCII string.
    """

    return base64.b64encode(value.encode("utf-8")).decode("ascii")


def _b64_decode(value: str | None) -> str | None:
    """Decode a base64-encoded Judge0 response field.

    Args:
        value: Base64 ASCII string from the API response (may be
            ``None`` when Judge0 omits the field).

    Returns:
        Decoded UTF-8 text, or ``None`` when the input was ``None``.
    """

    if value is None:
        return None
    try:
        return base64.b64decode(value).decode("utf-8", errors="replace")
    except Exception:  # pragma: no cover - defensive
        return None


def _parse_judge0_payload(
    body: dict[str, Any],
    expected_stdout: str,
    test_case_index: int,
) -> TestCaseResult:
    """Convert a Judge0 ``GET /submissions/{token}`` body into our schema.

    Args:
        body: Parsed JSON returned by Judge0.
        expected_stdout: Echoed onto the result for downstream display.
        test_case_index: Index of the test in its problem.

    Returns:
        Populated :class:`TestCaseResult`.
    """

    status_obj = body.get("status") or {}
    status_id = int(status_obj.get("id", 0))
    status: CodingTestStatus = _JUDGE0_STATUS_MAP.get(status_id, "runtime_error")

    actual = _b64_decode(body.get("stdout"))
    stderr = _b64_decode(body.get("stderr"))
    compile_output = _b64_decode(body.get("compile_output"))
    error_message: str | None = stderr or compile_output

    runtime_ms: float | None
    if (raw_time := body.get("time")) is not None:
        try:
            runtime_ms = float(raw_time) * 1000.0
        except (TypeError, ValueError):
            runtime_ms = None
    else:
        runtime_ms = None

    memory_kb: float | None
    raw_mem = body.get("memory")
    if raw_mem is None:
        memory_kb = None
    else:
        try:
            memory_kb = float(raw_mem)
        except (TypeError, ValueError):
            memory_kb = None

    passed = status == "accepted"

    return TestCaseResult(
        test_case_index=test_case_index,
        passed=passed,
        actual_output=actual,
        expected_output=expected_stdout,
        runtime_ms=runtime_ms,
        memory_kb=memory_kb,
        status=status,
        error_message=error_message if not passed else None,
    )


__all__: list[str] = [
    "JUDGE0_LANGUAGE_IDS",
    "is_stub_mode",
    "run_code",
]
