from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import AsyncIterator
from dataclasses import dataclass


@dataclass(frozen=True)
class AudioChunk:
    data: bytes
    mime_type: str = "audio/wav"
    sample_rate: int = 24000
    provider: str = ""


class TTSProvider(ABC):
    name: str

    @abstractmethod
    async def synthesize(self, text: str) -> AsyncIterator[AudioChunk]:
        raise NotImplementedError


def sentence_chunks(text: str, max_chars: int = 80) -> list[str]:
    chunks: list[str] = []
    current = ""
    for char in text:
        current += char
        if char in "。！？!?、" or len(current) >= max_chars:
            if current.strip():
                chunks.append(current.strip())
            current = ""
    if current.strip():
        chunks.append(current.strip())
    return chunks
