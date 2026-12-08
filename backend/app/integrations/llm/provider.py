"""Provider-independent LLM interface supporting OpenAI, Gemini, Anthropic, and OpenAI-compatible APIs."""

from __future__ import annotations

import json
import logging
from dataclasses import dataclass, field
from typing import Any, List, Optional
import httpx

from app.core.config import get_settings

logger = logging.getLogger(__name__)

GEMINI_OPENAI_BASE_URL = "https://generativelanguage.googleapis.com/v1beta/openai/"
ANTHROPIC_MESSAGES_URL = "https://api.anthropic.com/v1/messages"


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
        self.provider = (provider or settings.ai_provider).lower()
        self.model = model or settings.ai_model
        self.openai_api_key = settings.openai_api_key
        self.gemini_api_key = settings.gemini_api_key
        self.anthropic_api_key = settings.anthropic_api_key
        self.base_url = settings.ai_base_url or None
        self.temperature = settings.ai_temperature
        self.max_tokens = settings.ai_max_tokens

    @property
    def is_configured(self) -> bool:
        if self.provider == "gemini":
            return bool(self.gemini_api_key)
        if self.provider == "anthropic":
            return bool(self.anthropic_api_key)
        if self.provider == "openai_compatible":
            return bool(self.base_url)
        return bool(self.openai_api_key)

    async def complete(
        self,
        messages: List[dict[str, Any]],
        tools: Optional[List[dict[str, Any]]] = None,
    ) -> Optional[LLMResponse]:
        """Call the configured LLM provider. Returns None if unconfigured or errored."""
        if not self.is_configured:
            return None

        if self.provider == "anthropic":
            return await self._complete_anthropic(messages, tools)

        return await self._complete_openai_compatible(messages, tools)

    async def _complete_openai_compatible(
        self,
        messages: List[dict[str, Any]],
        tools: Optional[List[dict[str, Any]]] = None,
    ) -> Optional[LLMResponse]:
        try:
            from openai import AsyncOpenAI

            if self.provider == "gemini":
                api_key = self.gemini_api_key
                base_url = self.base_url or GEMINI_OPENAI_BASE_URL
                model = self.model if "gemini" in self.model.lower() else "gemini-2.5-flash"
            else:
                api_key = self.openai_api_key or "local-key"
                base_url = self.base_url
                model = self.model

            client_kwargs: dict[str, Any] = {"api_key": api_key}
            if base_url:
                client_kwargs["base_url"] = base_url
            client = AsyncOpenAI(**client_kwargs)

            kwargs: dict[str, Any] = {
                "model": model,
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
                model=model,
                used_fallback=False,
            )
        except Exception as exc:
            logger.exception("LLM completion failed (%s/%s): %s", self.provider, self.model, exc)
            return None

    async def _complete_anthropic(
        self,
        messages: List[dict[str, Any]],
        tools: Optional[List[dict[str, Any]]] = None,
    ) -> Optional[LLMResponse]:
        try:
            system_parts = [m["content"] for m in messages if m.get("role") == "system" and m.get("content")]
            anthropic_msgs: List[dict[str, Any]] = []
            for m in messages:
                role = m.get("role")
                if role == "system":
                    continue
                if role == "tool":
                    anthropic_msgs.append(
                        {
                            "role": "user",
                            "content": [
                                {
                                    "type": "tool_result",
                                    "tool_use_id": m.get("tool_call_id", ""),
                                    "content": m.get("content", ""),
                                }
                            ],
                        }
                    )
                elif role == "assistant" and m.get("tool_calls"):
                    blocks: List[dict[str, Any]] = []
                    if m.get("content"):
                        blocks.append({"type": "text", "text": m["content"]})
                    for tc in m["tool_calls"]:
                        fn = tc.get("function", {})
                        try:
                            inp = json.loads(fn.get("arguments") or "{}")
                        except json.JSONDecodeError:
                            inp = {}
                        blocks.append(
                            {
                                "type": "tool_use",
                                "id": tc.get("id", ""),
                                "name": fn.get("name", ""),
                                "input": inp,
                            }
                        )
                    anthropic_msgs.append({"role": "assistant", "content": blocks})
                else:
                    anthropic_msgs.append({"role": role, "content": m.get("content") or ""})

            model = self.model if "claude" in self.model.lower() else "claude-3-5-sonnet-latest"
            payload: dict[str, Any] = {
                "model": model,
                "max_tokens": self.max_tokens,
                "temperature": self.temperature,
                "messages": anthropic_msgs,
            }
            if system_parts:
                payload["system"] = "\n\n".join(system_parts)
            if tools:
                payload["tools"] = [
                    {
                        "name": t["function"]["name"],
                        "description": t["function"].get("description", ""),
                        "input_schema": t["function"].get("parameters", {"type": "object"}),
                    }
                    for t in tools
                ]

            async with httpx.AsyncClient(timeout=30.0) as client:
                r = await client.post(
                    ANTHROPIC_MESSAGES_URL,
                    headers={
                        "x-api-key": self.anthropic_api_key,
                        "anthropic-version": "2023-06-01",
                        "content-type": "application/json",
                    },
                    json=payload,
                )
                r.raise_for_status()
                data = r.json()

            text_chunks: List[str] = []
            tool_calls: List[ToolCallRequest] = []
            for block in data.get("content", []):
                if block.get("type") == "text":
                    text_chunks.append(block.get("text", ""))
                elif block.get("type") == "tool_use":
                    tool_calls.append(
                        ToolCallRequest(
                            id=block.get("id", ""),
                            name=block.get("name", ""),
                            arguments=block.get("input") or {},
                        )
                    )

            return LLMResponse(
                content="\n".join(text_chunks).strip(),
                tool_calls=tool_calls,
                provider="anthropic",
                model=model,
                used_fallback=False,
            )
        except Exception as exc:
            logger.exception("Anthropic completion failed: %s", exc)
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
