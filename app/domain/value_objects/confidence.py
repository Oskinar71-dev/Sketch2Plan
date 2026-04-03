"""Confidence score value object."""

from __future__ import annotations

from typing import Annotated

from pydantic import Field

# A confidence score is a float in [0.0, 1.0].
ConfidenceScore = Annotated[float, Field(ge=0.0, le=1.0)]
