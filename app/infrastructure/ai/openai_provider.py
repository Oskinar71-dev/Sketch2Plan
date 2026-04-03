"""OpenAI multimodal AI provider implementation.

Uses httpx directly (no OpenAI SDK) for fine-grained timeout and retry control.
The image is sent as a base64-encoded data URI.
"""

from __future__ import annotations

import base64
import os

import httpx

from app.domain.entities.primitive_set import PrimitiveSet
from app.domain.value_objects.scale import ScaleReference
from app.infrastructure.ai.base import AIError, Err, Ok
from app.infrastructure.ai.prompt_builder import build_system_prompt
from app.infrastructure.ai.response_parser import parse_ai_response
from app.infrastructure.ai.schemas.ai_response import AIResponse

_DEFAULT_MODEL = "gpt-4.1"
_API_URL = "https://api.openai.com/v1/chat/completions"
_TIMEOUT_SECONDS = 120.0


class OpenAIProvider:
    """Calls the OpenAI chat completions API with vision support.

    Attributes:
        model: Model name (default from MODEL_NAME env var).
        api_key: OpenAI API key (default from OPENAI_API_KEY env var).
    """

    def __init__(
        self,
        model: str | None = None,
        api_key: str | None = None,
    ) -> None:
        self._model = model or os.environ.get("MODEL_NAME", _DEFAULT_MODEL)
        self._api_key = api_key or os.environ.get("OPENAI_API_KEY", "")

    async def interpret(
        self,
        image_bytes: bytes,
        primitives: PrimitiveSet,
        scale_reference: ScaleReference,
    ) -> Ok[AIResponse] | Err[AIError]:
        """Send the sketch image + primitives to OpenAI and parse the response.

        Args:
            image_bytes:     Raw bytes of the normalised image.
            primitives:      CV-detected primitives.
            scale_reference: Pixel-to-mm calibration.

        Returns:
            Ok(AIResponse) on success, Err(AIError) on failure.
        """
        if not self._api_key:
            return Err(AIError(message="OPENAI_API_KEY is not set."))

        system_prompt = build_system_prompt(primitives, scale_reference)
        b64_image = base64.b64encode(image_bytes).decode("ascii")

        payload = {
            "model": self._model,
            "max_tokens": 2048,
            "messages": [
                {"role": "system", "content": system_prompt},
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "image_url",
                            "image_url": {
                                "url": f"data:image/png;base64,{b64_image}",
                                "detail": "high",
                            },
                        },
                        {
                            "type": "text",
                            "text": (
                                "Analyse the floor plan sketch and return the JSON response "
                                "according to the schema in the system prompt."
                            ),
                        },
                    ],
                },
            ],
        }

        headers = {
            "Authorization": f"Bearer {self._api_key}",
            "Content-Type": "application/json",
        }

        try:
            async with httpx.AsyncClient(timeout=_TIMEOUT_SECONDS) as client:
                response = await client.post(_API_URL, json=payload, headers=headers)
        except httpx.TimeoutException:
            return Err(AIError(message="OpenAI request timed out.", status_code=0))
        except httpx.RequestError as exc:
            return Err(AIError(message=f"HTTP request failed: {exc}", status_code=0))

        if response.status_code != 200:
            return Err(
                AIError(
                    message=f"OpenAI API error {response.status_code}.",
                    raw_response=response.text,
                    status_code=response.status_code,
                )
            )

        try:
            data = response.json()
            content: str = data["choices"][0]["message"]["content"]
        except (KeyError, IndexError, ValueError) as exc:
            return Err(
                AIError(
                    message=f"Unexpected API response structure: {exc}",
                    raw_response=response.text,
                )
            )

        return parse_ai_response(content)


def get_ai_provider() -> OpenAIProvider:
    """Factory: return the AI provider selected by MODEL_PROVIDER env var.

    Currently only supports 'openai'. Extend here to add more providers.
    """
    provider_name = os.environ.get("MODEL_PROVIDER", "openai").lower()
    if provider_name == "openai":
        return OpenAIProvider()
    raise ValueError(
        f"Unknown MODEL_PROVIDER: {provider_name!r}. Supported: 'openai'."
    )
