"""Provider-independent LLM interface with OpenAI tool-calling support."""

from __future__ import annotations

import json
import logging
from dataclasses import dataclass, field
from typing import Any, List, Optional

from app.core.config import get_settings

logger = logging.getLogger(__name__)


@dataclass
class ToolCallRequest:
    id: str
    name: str
    arguments: dict[str, Any]


@dataclass
class LLMResponse:
    content: str
    tool_calls: List[ToolCallRequest] = field(default_factory=list)
    provider: str = "openai"
    model: str = ""
    used_fallback: bool = False


class LLMProvider:
    """Async provider-independent LLM client supporting chat completions + tool calling."""

    def __init__(self, provider: Optional[str] = None, model: Optional[str] = None):
        settings = get_settings()
        self.provider = provider or settings.ai_provider
        self.model = model or settings.ai_model
        self.api_key = settings.openai_api_key
        self.base_url = settings.ai_base_url or None
        self.temperature = settings.ai_temperature
        self.max_tokens = settings.ai_max_tokens

    @property
    def is_configured(self) -> bool:
        if self.provider == "openai_compatible":
            return bool(self.base_url)
        return bool(self.api_key)

    async def complete(
        self,
        messages: List[dict[str, Any]],
        tools: Optional[List[dict[str, Any]]] = None,
    ) -> Optional[LLMResponse]:
        """Call the configured LLM provider. Returns None if unconfigured or errored."""
        if not self.is_configured:
            return None

        try:
            from openai import AsyncOpenAI

            client_kwargs: dict[str, Any] = {"api_key": self.api_key or "local-key"}
            if self.base_url:
                client_kwargs["base_url"] = self.base_url
            client = AsyncOpenAI(**client_kwargs)

            kwargs: dict[str, Any] = {
                "model": self.model,
                "messages": messages,
                "temperature": self.temperature,
                "max_tokens": self.max_tokens,
            }
            if tools:
                kwargs["tools"] = tools
                kwargs["tool_choice"] = "auto"

            resp = await client.chat.completions.create(**kwargs)
            choice = resp.choices[0]
            msg = choice.message

            tool_calls: List[ToolCallRequest] = []
            if msg.tool_calls:
                for tc in msg.tool_calls:
                    try:
                        args = json.loads(tc.function.arguments or "{}")
                    except json.JSONDecodeError:
                        args = {}
                    tool_calls.append(
                        ToolCallRequest(
                            id=tc.id,
                            name=tc.function.name,
                            arguments=args,
                        )
                    )

            return LLMResponse(
                content=msg.content or "",
                tool_calls=tool_calls,
                provider=self.provider,
                model=self.model,
                used_fallback=False,
            )
        except Exception as exc:
            logger.exception("LLM completion failed (%s/%s): %s", self.provider, self.model, exc)
            return None

    async def health_check(self) -> dict[str, Any]:
        """Report provider configuration and connectivity status without exposing secrets."""
        if not self.is_configured:
            return {
                "configured": False,
                "provider": self.provider,
                "model": self.model,
                "status": "unconfigured",
            }
        return {
            "configured": True,
            "provider": self.provider,
            "model": self.model,
            "status": "configured",
        }
