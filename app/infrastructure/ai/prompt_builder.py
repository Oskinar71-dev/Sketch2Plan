"""Build the structured prompt sent to the AI provider.

Prompts are stored as Jinja2 templates in docs/prompts/.
The template version is embedded in the prompt for auditability (principle 4.3).
"""

from __future__ import annotations

from pathlib import Path

from jinja2 import Environment, FileSystemLoader, select_autoescape

from app.domain.entities.primitive_set import PrimitiveSet
from app.domain.value_objects.scale import ScaleReference

# Version of the prompt schema — bump this when changing the JSON contract.
PROMPT_SCHEMA_VERSION = "1.0.0"

_TEMPLATE_DIR = Path(__file__).parent.parent.parent.parent / "docs" / "prompts"
_SYSTEM_TEMPLATE = "system_prompt_v1.j2"


def build_system_prompt(
    primitives: PrimitiveSet,
    scale: ScaleReference,
) -> str:
    """Render the system prompt for the AI interpreter.

    Args:
        primitives: Detected CV primitives.
        scale:      Scale reference for context.

    Returns:
        Rendered prompt string.
    """
    env = _get_jinja_env()

    # Fall back to embedded default if template file is missing
    try:
        template = env.get_template(_SYSTEM_TEMPLATE)
        return template.render(
            schema_version=PROMPT_SCHEMA_VERSION,
            segment_count=len(primitives.segments),
            corner_count=len(primitives.corners),
            pixels_per_mm=f"{scale.pixels_per_mm:.4f}",
            mm_per_pixel=f"{scale.mm_per_pixel:.4f}",
            real_length_mm=scale.real_length_mm,
        )
    except Exception:  # noqa: BLE001
        return _default_system_prompt(primitives, scale)


def _get_jinja_env() -> Environment:
    if _TEMPLATE_DIR.is_dir():
        return Environment(
            loader=FileSystemLoader(str(_TEMPLATE_DIR)),
            autoescape=select_autoescape(),
        )
    # Return an environment that will always raise TemplateNotFound
    return Environment(autoescape=select_autoescape())


def _default_system_prompt(
    primitives: PrimitiveSet,
    scale: ScaleReference,
) -> str:
    """Fallback system prompt when Jinja2 template is unavailable."""
    return f"""You are an architectural floor plan interpreter (schema v{PROMPT_SCHEMA_VERSION}).

The user provides a sketch image of a floor plan.
CV preprocessing detected {len(primitives.segments)} line segments
and {len(primitives.corners)} corner points.
Scale: {scale.mm_per_pixel:.4f} mm/pixel.

Your task: analyse the image and return ONLY a JSON object matching this schema:
{{
  "walls": [
    {{
      "id": "<string>",
      "stroke_refs": ["<segment_id>", ...],
      "wall_type": "exterior|partition|structural|unknown",
      "estimated_thickness_mm": <float>,
      "confidence": <0.0-1.0>
    }}
  ],
  "openings": [
    {{
      "id": "<string>",
      "kind": "door|window|archway",
      "wall_id": "<wall_id>",
      "opening_width_mm": <float>,
      "confidence": <0.0-1.0>
    }}
  ],
  "dimensions": [],
  "rooms": [],
  "constraints": []
}}

Rules:
- Return ONLY the JSON object, no markdown, no explanation.
- Use the segment IDs (s0, s1, ...) as stroke_refs.
- All lengths in millimetres.
- Confidence scores between 0.0 and 1.0.
"""
