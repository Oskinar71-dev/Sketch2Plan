"""AI provider protocol and Result type."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Generic, Protocol, TypeVar

from app.domain.entities.primitive_set import PrimitiveSet
from app.domain.value_objects.scale import ScaleReference

# Lazily imported to avoid circular deps at module load time
# (AIResponse is defined in schemas/ which imports domain types)


T = TypeVar("T")
E = TypeVar("E")


@dataclass(frozen=True)
class Ok(Generic[T]):
    """Successful result."""

    value: T


@dataclass(frozen=True)
class Err(Generic[E]):
    """Failed result."""

    error: E


# Result[T, E] is a union of Ok[T] and Err[E]
# Usage: Result[AIResponse, AIError]
# Cannot be defined as a type alias with generics in 3.11 directly,
# so callers annotate as Ok[T] | Err[E] or use the helpers below.


@dataclass(frozen=True)
class AIError:
    """Describes an AI provider failure.

    Attributes:
        message: Human-readable error description.
        raw_response: The raw text returned by the provider (for debugging).
        status_code: HTTP status code if applicable (0 = not an HTTP error).
    """

    message: str
    raw_response: str = ""
    status_code: int = 0


class AIProvider(Protocol):
    """Protocol that all AI provider adapters must implement."""

    async def interpret(
        self,
        image_bytes: bytes,
        primitives: PrimitiveSet,
        scale_reference: ScaleReference,
    ) -> Ok["AIResponse"] | Err[AIError]:  # type: ignore[name-defined]  # noqa: F821
        """Interpret a sketch image and return structured hypotheses.

        Args:
            image_bytes: Raw bytes of the normalised image (PNG or JPEG).
            primitives:  Detected geometric primitives from the CV pipeline.
            scale_reference: Pixel-to-mm calibration.

        Returns:
            Ok(AIResponse) on success, Err(AIError) on failure.
        """
        ...
