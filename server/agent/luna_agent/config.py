from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

import yaml


def _persona_path() -> Path:
    configured = os.getenv("LUNA_PERSONA_PATH")
    if configured:
        return Path(configured)
    for parent in Path(__file__).resolve().parents:
        candidate = parent / "persona" / "persona.yaml"
        if candidate.exists():
            return candidate
    return Path("/app/persona/persona.yaml")


PERSONA_PATH = _persona_path()


def _env(name: str, default: str = "") -> str:
    return os.getenv(name, default)


def _csv(name: str, default: str = "") -> list[str]:
    return [item.strip() for item in _env(name, default).split(",") if item.strip()]


@dataclass(frozen=True)
class Settings:
    livekit_url: str = field(default_factory=lambda: _env("LIVEKIT_URL", "ws://127.0.0.1:7880"))
    livekit_api_key: str = field(default_factory=lambda: _env("LIVEKIT_API_KEY", "devkey"))
    livekit_api_secret: str = field(default_factory=lambda: _env("LIVEKIT_API_SECRET", "secret"))
    agent_mode: str = field(default_factory=lambda: _env("AGENT_MODE", "pipeline"))
    stt_mode: str = field(default_factory=lambda: _env("STT_MODE", "android_native"))
    llm_provider: str = field(default_factory=lambda: _env("LLM_PROVIDER", "gemini"))
    gemini_model: str = field(default_factory=lambda: _env("GEMINI_MODEL", "gemini-2.5-flash"))
    local_openai_base_url: str = field(default_factory=lambda: _env("LOCAL_OPENAI_BASE_URL", "http://127.0.0.1:11434/v1"))
    local_openai_model: str = field(default_factory=lambda: _env("LOCAL_OPENAI_MODEL", "qwen2.5:7b-instruct"))
    tts_provider: str = field(default_factory=lambda: _env("TTS_PROVIDER", "fishaudio"))
    tts_fallbacks: list[str] = field(default_factory=lambda: _csv("TTS_FALLBACK_PROVIDERS", "cosyvoice,voicevox"))
    qdrant_url: str = field(default_factory=lambda: _env("QDRANT_URL", "http://127.0.0.1:6333"))
    memory_collection: str = field(default_factory=lambda: _env("MEMORY_COLLECTION", "luna_memories"))
    memory_top_k: int = field(default_factory=lambda: int(_env("MEMORY_TOP_K", "5")))


def load_persona(path: Path = PERSONA_PATH) -> dict:
    with path.open("r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def build_system_prompt(persona: dict, memories: list[str] | None = None) -> str:
    memories = memories or []
    style = "\n".join(f"- {item}" for item in persona.get("speaking_style", []))
    memory_block = "\n".join(f"- {item}" for item in memories[:5]) or "- まだ長期記憶はありません。"
    return f"""あなたは日本語音声コンパニオン「{persona.get("name", "ルナ")}」です。

口調:
{persona.get("tone", "")}

話し方:
{style}

背景:
{persona.get("background", "")}

長期記憶:
{memory_block}

応答ルール:
- 最初に必ず emotion タグを1つだけ出す。形式は <emotion:neutral> のようにする。
- emotion は neutral, happy, sad, excited, thinking, concerned から選ぶ。
- タグの後に、自然な日本語で短く答える。
- 音声向けなので、箇条書きが必要な場合も短い文にする。
"""
