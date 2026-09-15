"""Provider-agnostic LLM client.

Any OpenAI-compatible chat endpoint works here (DeepSeek by default, but also
OpenAI, Groq, local vLLM, etc.) purely via config -- the graph layer never
imports a provider SDK directly, only this client.
"""

from __future__ import annotations

import json
from functools import lru_cache
from typing import TypeVar

from openai import OpenAI
from pydantic import BaseModel, ValidationError
from tenacity import retry, retry_if_exception_type, stop_after_attempt, wait_exponential

from triage_agent.config import Settings, get_settings

SchemaT = TypeVar("SchemaT", bound=BaseModel)


class StructuredGenerationError(RuntimeError):
    """Raised when the LLM couldn't be coerced into the requested schema after all retries."""


class LLMClient:
    def __init__(self, settings: Settings | None = None) -> None:
        self._settings = settings or get_settings()
        self._client = OpenAI(
            api_key=self._settings.llm_api_key or "not-set",
            base_url=self._settings.llm_base_url,
            timeout=self._settings.llm_request_timeout_s,
        )

    def generate_structured(
        self,
        schema: type[SchemaT],
        *,
        system_prompt: str,
        user_prompt: str,
    ) -> SchemaT:
        """Ask the model to fill `schema` and validate the result.

        Raises StructuredGenerationError if every retry fails to parse/validate.
        """
        try:
            return self._call_and_validate(schema, system_prompt=system_prompt, user_prompt=user_prompt)
        except ValidationError as exc:
            raise StructuredGenerationError(
                f"Model output failed schema validation after retries: {exc}"
            ) from exc

    @retry(
        retry=retry_if_exception_type(ValidationError),
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=0.5, max=4),
        reraise=True,
    )
    def _call_and_validate(
        self,
        schema: type[SchemaT],
        *,
        system_prompt: str,
        user_prompt: str,
    ) -> SchemaT:
        format_instructions = (
            "Respond with a single JSON object only, matching this JSON schema exactly "
            "(no prose, no markdown fences):\n"
            f"{json.dumps(schema.model_json_schema())}"
        )
        try:
            completion = self._client.chat.completions.create(
                model=self._settings.llm_model,
                messages=[
                    {"role": "system", "content": f"{system_prompt}\n\n{format_instructions}"},
                    {"role": "user", "content": user_prompt},
                ],
                response_format={"type": "json_object"},
                temperature=0.1,
            )
            raw = completion.choices[0].message.content or "{}"
            return schema.model_validate_json(raw)
        except ValidationError:
            raise
        except Exception as exc:  # network/provider errors -> not retried, surfaced immediately
            raise StructuredGenerationError(f"LLM call failed: {exc}") from exc


@lru_cache
def get_llm_client() -> LLMClient:
    return LLMClient()
