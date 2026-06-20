from collections.abc import AsyncIterator

import pytest

from luna_agent.tts.base import AudioChunk, TTSProvider
from luna_agent.tts.providers import TTSChain


class FailingTTS(TTSProvider):
    name = "failing"

    def __init__(self) -> None:
        self.calls = 0

    async def synthesize(self, text: str) -> AsyncIterator[AudioChunk]:
        self.calls += 1
        if False:
            yield AudioChunk(b"")
        raise RuntimeError(text)


class WorkingTTS(TTSProvider):
    name = "working"

    async def synthesize(self, text: str) -> AsyncIterator[AudioChunk]:
        yield AudioChunk(text.encode(), provider=self.name)


@pytest.mark.asyncio
async def test_tts_chain_uses_next_provider_after_failure() -> None:
    failing = FailingTTS()
    chain = TTSChain([failing, WorkingTTS()])

    chunks = [chunk async for chunk in chain.synthesize("ルナ")]
    second = [chunk async for chunk in chain.synthesize("もう一文")]

    assert [(chunk.provider, chunk.data) for chunk in chunks] == [("working", "ルナ".encode())]
    assert [(chunk.provider, chunk.data) for chunk in second] == [("working", "もう一文".encode())]
    assert failing.calls == 1
