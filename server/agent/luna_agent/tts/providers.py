from __future__ import annotations

import os
from collections.abc import AsyncIterator

import httpx

from luna_agent.config import Settings, load_persona
from luna_agent.tts.base import AudioChunk, TTSProvider


class FishAudioTTS(TTSProvider):
    name = "fishaudio"

    def __init__(self) -> None:
        self.api_key = os.getenv("FISH_API_KEY", "")
        self.reference_id = os.getenv("FISH_REFERENCE_ID", "")
        self.model = os.getenv("FISH_MODEL", "s1")
        self.latency_mode = os.getenv("FISH_LATENCY_MODE", "balanced")
        self.base_url = os.getenv("FISH_BASE_URL", "https://api.fish.audio").rstrip("/")

    async def synthesize(self, text: str) -> AsyncIterator[AudioChunk]:
        if not self.api_key:
            raise RuntimeError("FISH_API_KEY is not set")
        payload = {
            "text": text,
            "reference_id": self.reference_id or None,
            "format": "wav",
            "latency": self.latency_mode,
        }
        async with httpx.AsyncClient(timeout=20.0) as client:
            response = await client.post(
                f"{self.base_url}/v1/tts",
                headers={
                    "Authorization": f"Bearer {self.api_key}",
                    "Content-Type": "application/json",
                    "model": self.model,
                },
                json={k: v for k, v in payload.items() if v is not None},
            )
            response.raise_for_status()
            yield AudioChunk(response.content, "audio/wav", 24000, self.name)


class CosyVoiceTTS(TTSProvider):
    name = "cosyvoice"

    def __init__(self) -> None:
        self.base_url = os.getenv("COSYVOICE_BASE_URL", "http://127.0.0.1:50000").rstrip("/")
        self.voice = os.getenv("COSYVOICE_VOICE", "")

    async def synthesize(self, text: str) -> AsyncIterator[AudioChunk]:
        payload = {"text": text, "voice": self.voice, "stream": False}
        async with httpx.AsyncClient(timeout=20.0) as client:
            response = await client.post(f"{self.base_url}/tts", json=payload)
            response.raise_for_status()
            yield AudioChunk(response.content, "audio/wav", 24000, self.name)


class VoiceVoxTTS(TTSProvider):
    name = "voicevox"

    def __init__(self) -> None:
        persona = load_persona()
        self.base_url = os.getenv("VOICEVOX_BASE_URL", "http://127.0.0.1:50021").rstrip("/")
        self.speaker = int(os.getenv("VOICEVOX_SPEAKER_ID", str(persona.get("voice", {}).get("voicevox_speaker_id", 0))))

    async def synthesize(self, text: str) -> AsyncIterator[AudioChunk]:
        async with httpx.AsyncClient(timeout=20.0) as client:
            query = await client.post(f"{self.base_url}/audio_query", params={"text": text, "speaker": self.speaker})
            query.raise_for_status()
            audio = await client.post(f"{self.base_url}/synthesis", params={"speaker": self.speaker}, json=query.json())
            audio.raise_for_status()
            yield AudioChunk(audio.content, "audio/wav", 24000, self.name)


class ElevenLabsTTS(TTSProvider):
    name = "elevenlabs"

    async def synthesize(self, text: str) -> AsyncIterator[AudioChunk]:
        api_key = os.getenv("ELEVENLABS_API_KEY", "")
        voice_id = os.getenv("ELEVENLABS_VOICE_ID", "")
        if not api_key or not voice_id:
            raise RuntimeError("ELEVENLABS_API_KEY or ELEVENLABS_VOICE_ID is not set")
        url = f"https://api.elevenlabs.io/v1/text-to-speech/{voice_id}/stream"
        async with httpx.AsyncClient(timeout=20.0) as client:
            async with client.stream("POST", url, headers={"xi-api-key": api_key}, json={"text": text}) as response:
                response.raise_for_status()
                async for chunk in response.aiter_bytes():
                    if chunk:
                        yield AudioChunk(chunk, "audio/mpeg", 44100, self.name)


class CartesiaTTS(TTSProvider):
    name = "cartesia"

    async def synthesize(self, text: str) -> AsyncIterator[AudioChunk]:
        api_key = os.getenv("CARTESIA_API_KEY", "")
        voice_id = os.getenv("CARTESIA_VOICE_ID", "")
        if not api_key or not voice_id:
            raise RuntimeError("CARTESIA_API_KEY or CARTESIA_VOICE_ID is not set")
        payload = {
            "model_id": "sonic-3",
            "transcript": text,
            "voice": {"mode": "id", "id": voice_id},
            "output_format": {"container": "wav", "encoding": "pcm_f32le", "sample_rate": 24000},
        }
        async with httpx.AsyncClient(timeout=20.0) as client:
            response = await client.post("https://api.cartesia.ai/tts/bytes", headers={"X-API-Key": api_key}, json=payload)
            response.raise_for_status()
            yield AudioChunk(response.content, "audio/wav", 24000, self.name)


class TTSChain(TTSProvider):
    name = "chain"

    def __init__(self, providers: list[TTSProvider]) -> None:
        self.providers = providers

    async def synthesize(self, text: str) -> AsyncIterator[AudioChunk]:
        errors: list[str] = []
        for provider in self.providers:
            try:
                async for chunk in provider.synthesize(text):
                    yield chunk
                return
            except Exception as exc:
                errors.append(f"{provider.name}: {exc}")
                continue
        raise RuntimeError("; ".join(errors) or "No TTS providers configured")


def _provider(name: str) -> TTSProvider:
    providers: dict[str, type[TTSProvider]] = {
        "fishaudio": FishAudioTTS,
        "cosyvoice": CosyVoiceTTS,
        "voicevox": VoiceVoxTTS,
        "elevenlabs": ElevenLabsTTS,
        "cartesia": CartesiaTTS,
    }
    if name not in providers:
        raise ValueError(f"Unknown TTS provider: {name}")
    return providers[name]()


def build_tts_chain(settings: Settings) -> TTSChain:
    ordered = [settings.tts_provider, *settings.tts_fallbacks]
    unique = list(dict.fromkeys(ordered))
    return TTSChain([_provider(name) for name in unique])
