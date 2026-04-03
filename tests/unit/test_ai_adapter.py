"""Unit tests for the AI infrastructure."""

from __future__ import annotations

import json

import pytest

from app.infrastructure.ai.base import AIError, Err, Ok
from app.infrastructure.ai.response_parser import parse_ai_response
from app.infrastructure.ai.schemas.ai_response import AIResponse, WallHypothesis


# ── response_parser ───────────────────────────────────────────────────────────

_VALID_RESPONSE: dict[str, object] = {
    "walls": [
        {
            "id": "w1",
            "stroke_refs": ["s0", "s1"],
            "wall_type": "partition",
            "estimated_thickness_mm": 120.0,
            "confidence": 0.9,
        }
    ],
    "openings": [],
    "dimensions": [],
    "rooms": [],
    "constraints": [],
}


class TestResponseParser:
    def test_parses_valid_json(self) -> None:
        raw = json.dumps(_VALID_RESPONSE)
        result = parse_ai_response(raw)
        assert isinstance(result, Ok)
        assert len(result.value.walls) == 1
        assert result.value.walls[0].id == "w1"

    def test_parses_json_in_markdown_fence(self) -> None:
        raw = f"```json\n{json.dumps(_VALID_RESPONSE)}\n```"
        result = parse_ai_response(raw)
        assert isinstance(result, Ok)

    def test_parses_json_in_plain_fence(self) -> None:
        raw = f"```\n{json.dumps(_VALID_RESPONSE)}\n```"
        result = parse_ai_response(raw)
        assert isinstance(result, Ok)

    def test_parses_json_with_surrounding_text(self) -> None:
        raw = f"Here is the analysis:\n{json.dumps(_VALID_RESPONSE)}\nDone."
        result = parse_ai_response(raw)
        assert isinstance(result, Ok)

    def test_returns_err_for_invalid_json(self) -> None:
        result = parse_ai_response("This is not JSON at all!")
        assert isinstance(result, Err)
        assert "parse" in result.error.message.lower() or "decode" in result.error.message.lower()

    def test_returns_err_for_schema_invalid_json(self) -> None:
        # walls must be a list, not a string
        raw = json.dumps({"walls": "invalid", "openings": []})
        result = parse_ai_response(raw)
        assert isinstance(result, Err)

    def test_empty_walls_is_valid(self) -> None:
        raw = json.dumps({"walls": [], "openings": [], "dimensions": [], "rooms": [], "constraints": []})
        result = parse_ai_response(raw)
        assert isinstance(result, Ok)
        assert result.value.walls == []

    def test_confidence_out_of_range_is_invalid(self) -> None:
        bad = dict(_VALID_RESPONSE)
        bad["walls"] = [
            {
                "id": "w1",
                "stroke_refs": [],
                "wall_type": "partition",
                "estimated_thickness_mm": 120.0,
                "confidence": 1.5,  # invalid
            }
        ]
        result = parse_ai_response(json.dumps(bad))
        assert isinstance(result, Err)


# ── AIResponse schema ─────────────────────────────────────────────────────────

class TestAIResponseSchema:
    def test_defaults_applied(self) -> None:
        response = AIResponse()
        assert response.walls == []
        assert response.openings == []

    def test_wall_hypothesis_immutable(self) -> None:
        wall = WallHypothesis(id="w1", confidence=0.9)
        with pytest.raises(Exception):
            wall.id = "w2"  # type: ignore[misc]

    def test_wall_confidence_boundary_values(self) -> None:
        WallHypothesis(id="w1", confidence=0.0)
        WallHypothesis(id="w2", confidence=1.0)
        with pytest.raises(Exception):
            WallHypothesis(id="w3", confidence=-0.1)
        with pytest.raises(Exception):
            WallHypothesis(id="w4", confidence=1.1)


# ── prompt_builder ────────────────────────────────────────────────────────────

class TestPromptBuilder:
    def test_prompt_contains_schema_version(self, rectangle_primitive_set: "PrimitiveSet") -> None:  # noqa: F821
        from app.domain.value_objects.coordinates import Point2D
        from app.domain.value_objects.scale import ScaleReference
        from app.infrastructure.ai.prompt_builder import (
            PROMPT_SCHEMA_VERSION,
            build_system_prompt,
        )
        scale = ScaleReference(
            pixel_start=Point2D(x=0, y=0),
            pixel_end=Point2D(x=200, y=0),
            real_length_mm=4000.0,
        )
        prompt = build_system_prompt(rectangle_primitive_set, scale)
        assert PROMPT_SCHEMA_VERSION in prompt

    def test_prompt_contains_segment_count(self, rectangle_primitive_set: "PrimitiveSet") -> None:  # noqa: F821
        from app.domain.value_objects.coordinates import Point2D
        from app.domain.value_objects.scale import ScaleReference
        from app.infrastructure.ai.prompt_builder import build_system_prompt

        scale = ScaleReference(
            pixel_start=Point2D(x=0, y=0),
            pixel_end=Point2D(x=200, y=0),
            real_length_mm=4000.0,
        )
        prompt = build_system_prompt(rectangle_primitive_set, scale)
        assert str(len(rectangle_primitive_set.segments)) in prompt
