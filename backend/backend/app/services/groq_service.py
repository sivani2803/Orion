"""Groq LLM client service with structured-output support and resilient offline fallback."""

from __future__ import annotations

import json
from typing import Any, Type, TypeVar

from groq import Groq
from pydantic import BaseModel

from app.config import get_settings
from app.utils.logger import get_logger

logger = get_logger("groq")
ModelT = TypeVar("ModelT", bound=BaseModel)


class GroqService:
    """Wrapper over the Groq API for schema-grounded planning and analytical narratives."""

    def __init__(self) -> None:
        self._settings = get_settings()

    @property
    def is_configured(self) -> bool:
        return bool(self._settings.GROQ_API_KEY and self._settings.GROQ_API_KEY.strip())

    @property
    def model_name(self) -> str:
        return self._settings.GROQ_MODEL

    def _get_client(self) -> Groq:
        return Groq(
            api_key=self._settings.GROQ_API_KEY.strip(),
            timeout=float(self._settings.GROQ_TIMEOUT_SECONDS),
        )

    def generate_structured_json(
        self,
        *,
        system_prompt: str,
        user_prompt: str,
        response_model: Type[ModelT],
        temperature: float = 0.1,
    ) -> tuple[ModelT | None, str]:
        """Call Groq to generate JSON validated against a Pydantic schema.

        Returns (parsed_model_or_none, model_label). Falls back gracefully on any API/parse error.
        """
        if not self.is_configured:
            return None, "local-fallback"

        caps = self._settings.groq_model_capabilities
        client = self._get_client()

        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ]

        try:
            if caps.get("json_schema"):
                schema = response_model.model_json_schema()
                response = client.chat.completions.create(
                    model=self.model_name,
                    messages=messages,
                    temperature=temperature,
                    response_format={
                        "type": "json_schema",
                        "json_schema": {
                            "name": response_model.__name__,
                            "strict": False,
                            "schema": schema,
                        },
                    },
                )
            else:
                response = client.chat.completions.create(
                    model=self.model_name,
                    messages=messages,
                    temperature=temperature,
                    response_format={"type": "json_object"},
                )

            raw_content = response.choices[0].message.content or "{}"
            parsed_dict = self._extract_json_dict(raw_content)
            validated = response_model.model_validate(parsed_dict)
            return validated, self.model_name
        except Exception as exc:
            logger.warning("Groq structured generation failed (%s); falling back locally.", exc)
            return None, "local-fallback"

    def generate_text(
        self,
        *,
        system_prompt: str,
        user_prompt: str,
        temperature: float = 0.25,
        max_tokens: int = 1200,
    ) -> tuple[str | None, str]:
        """Generate narrative text from computed analytical outputs via Groq."""
        if not self.is_configured:
            return None, "local-fallback"

        client = self._get_client()
        try:
            response = client.chat.completions.create(
                model=self.model_name,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
                temperature=temperature,
                max_tokens=max_tokens,
            )
            text = (response.choices[0].message.content or "").strip()
            if not text:
                return None, "local-fallback"
            return text, self.model_name
        except Exception as exc:
            logger.warning("Groq text generation failed (%s); using deterministic narrative.", exc)
            return None, "local-fallback"

    @staticmethod
    def _extract_json_dict(raw: str) -> dict[str, Any]:
        cleaned = raw.strip()
        if cleaned.startswith("```"):
            lines = cleaned.splitlines()
            if lines and lines[0].startswith("```"):
                lines = lines[1:]
            if lines and lines[-1].strip() == "```":
                lines = lines[:-1]
            cleaned = "\n".join(lines).strip()
        return json.loads(cleaned)
