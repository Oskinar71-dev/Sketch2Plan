"""Parse and validate LLM JSON responses.

Handles common LLM failure modes:
- JSON wrapped in markdown code fences
- Minor type coercions (int where float expected)
- Schema validation errors

Always returns Ok[AIResponse] | Err[AIError] — never raises.
"""

from __future__ import annotations

import json
import re

from pydantic import ValidationError

from app.infrastructure.ai.base import AIError, Err, Ok
from app.infrastructure.ai.schemas.ai_response import AIResponse

# Pattern for ```json ... ``` or ``` ... ``` fences
_FENCE_RE = re.compile(r"```(?:json)?\s*([\s\S]+?)\s*```", re.IGNORECASE)


def parse_ai_response(raw: str) -> Ok[AIResponse] | Err[AIError]:
    """Parse a raw LLM response string into a typed AIResponse.

    Tries:
    1. Direct JSON parse
    2. JSON extracted from markdown fences
    3. Partial JSON recovery (outermost ``{}`` block)

    Args:
        raw: Raw text returned by the LLM.

    Returns:
        Ok(AIResponse) on success, Err(AIError) on failure.
    """
    candidates = _extract_json_candidates(raw)

    for candidate in candidates:
        result = _try_parse(candidate, raw)
        if isinstance(result, Ok):
            return result

    return Err(
        AIError(
            message="Could not parse a valid AIResponse from LLM output.",
            raw_response=raw,
        )
    )


def _extract_json_candidates(raw: str) -> list[str]:
    """Return candidate JSON strings to attempt parsing, in priority order."""
    candidates: list[str] = []

    # 1. The raw string as-is
    candidates.append(raw.strip())

    # 2. JSON inside markdown fences
    for match in _FENCE_RE.finditer(raw):
        candidates.append(match.group(1).strip())

    # 3. The outermost {...} block
    brace_candidate = _extract_outermost_object(raw)
    if brace_candidate:
        candidates.append(brace_candidate)

    # Deduplicate while preserving order
    seen: set[str] = set()
    unique: list[str] = []
    for c in candidates:
        if c not in seen:
            seen.add(c)
            unique.append(c)
    return unique


def _try_parse(text: str, raw_for_error: str) -> Ok[AIResponse] | Err[AIError]:
    """Attempt to parse *text* as an AIResponse."""
    try:
        data = json.loads(text)
    except json.JSONDecodeError as exc:
        return Err(
            AIError(
                message=f"JSON decode error: {exc}",
                raw_response=raw_for_error,
            )
        )

    try:
        response = AIResponse.model_validate(data)
        return Ok(value=response)
    except ValidationError as exc:
        return Err(
            AIError(
                message=f"Schema validation error: {exc.error_count()} error(s).",
                raw_response=raw_for_error,
            )
        )


def _extract_outermost_object(text: str) -> str | None:
    """Extract the content of the outermost {...} block from *text*."""
    start = text.find("{")
    end = text.rfind("}")
    if start == -1 or end == -1 or end <= start:
        return None
    return text[start : end + 1]
