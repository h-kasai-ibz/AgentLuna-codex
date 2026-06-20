from __future__ import annotations

import json
import os
from abc import ABC, abstractmethod
from collections.abc import AsyncIterator

import httpx

from luna_agent.config import Settings


class LLMProvider(ABC):
    name: str

    @abstractmethod
    async def stream(self, system_prompt: str, user_text: str) -> AsyncIterator[str]:
        raise NotImplementedError


class GeminiProvider(LLMProvider):
    name = "gemini"

    def __init__(self, model: str) -> None:
        self.model = model
        self.api_key = os.getenv("GEMINI_API_KEY", "")

    async def stream(self, system_prompt: str, user_text: str) -> AsyncIterator[str]:
        if not self.api_key:
            yield "<emotion:concerned> Gemini APIキーが未設定です。.env の GEMINI_API_KEY を確認してください。"
            return

        url = f"https://generativelanguage.googleapis.com/v1beta/models/{self.model}:streamGenerateContent"
        payload = {
            "system_instruction": {"parts": [{"text": system_prompt}]},
            "contents": [{"role": "user", "parts": [{"text": user_text}]}],
            "generationConfig": {"temperature": 0.7, "maxOutputTokens": 220},
        }
        async with httpx.AsyncClient(timeout=20.0) as client:
            async with client.stream("POST", url, params={"key": self.api_key, "alt": "sse"}, json=payload) as response:
                response.raise_for_status()
                async for line in response.aiter_lines():
                    if not line.startswith("data: "):
                        continue
                    for text in gemini_text_parts(json.loads(line[6:])):
                        yield text


class LocalOpenAIProvider(LLMProvider):
    name = "local_openai"

    def __init__(self, base_url: str, model: str) -> None:
        self.base_url = base_url.rstrip("/")
        self.model = model
        self.api_key = os.getenv("LOCAL_OPENAI_API_KEY", "ollama")

    async def stream(self, system_prompt: str, user_text: str) -> AsyncIterator[str]:
        payload = {
            "model": self.model,
            "stream": True,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_text},
            ],
        }
        async with httpx.AsyncClient(timeout=30.0) as client:
            async with client.stream(
                "POST",
                f"{self.base_url}/chat/completions",
                headers={"Authorization": f"Bearer {self.api_key}"},
                json=payload,
            ) as response:
                response.raise_for_status()
                async for line in response.aiter_lines():
                    if not line.startswith("data: "):
                        continue
                    data = line[6:]
                    if data == "[DONE]":
                        break
                    payload = json.loads(data)
                    chunk = payload.get("choices", [{}])[0].get("delta", {}).get("content")
                    if chunk:
                        yield str(chunk)


def gemini_text_parts(payload: dict) -> list[str]:
    parts: list[str] = []
    for candidate in payload.get("candidates", []):
        content = candidate.get("content") or {}
        for part in content.get("parts", []):
            text = part.get("text")
            if text:
                parts.append(str(text))
    return parts


def build_llm_provider(settings: Settings) -> LLMProvider:
    if settings.llm_provider == "local_openai":
        return LocalOpenAIProvider(settings.local_openai_base_url, settings.local_openai_model)
    return GeminiProvider(settings.gemini_model)
