import json
from collections.abc import AsyncIterator

import pytest

import luna_agent.main as agent_main
from luna_agent.tts.base import AudioChunk


class FakeParticipant:
    def __init__(self) -> None:
        self.events: list[dict] = []

    async def publish_data(self, payload: bytes, reliable: bool = True) -> None:
        event = json.loads(payload.decode())
        event["reliable"] = reliable
        self.events.append(event)


class FakeRoom:
    def __init__(self) -> None:
        self.local_participant = FakeParticipant()


class FakeTTS:
    def __init__(self) -> None:
        self.sentences: list[str] = []

    async def synthesize(self, text: str) -> AsyncIterator[AudioChunk]:
        self.sentences.append(text)
        yield AudioChunk(b"audio", provider="fake")


class FakeAudioOutput:
    def __init__(self) -> None:
        self.waited = False

    async def play(self, _chunk: AudioChunk, on_first_frame=None) -> int:
        if on_first_frame:
            on_first_frame()
        return 1

    async def interrupt(self) -> None:
        return

    async def wait_for_playout(self) -> None:
        self.waited = True


class FakeMemory:
    def add_turn_async(self, _user: str, _assistant: str) -> None:
        return


@pytest.mark.asyncio
async def test_handle_transcript_streams_sentences_and_waits_for_playout(monkeypatch) -> None:
    async def fake_text_stream(*_args) -> AsyncIterator[str]:
        yield "<emotion:happy>こんにちは。"
        yield "続きだよ。"

    tts = FakeTTS()
    monkeypatch.setattr(agent_main, "generate_text_stream", fake_text_stream)
    monkeypatch.setattr(agent_main, "build_tts_chain", lambda _settings: tts)
    monkeypatch.setattr(agent_main, "MemoryStore", lambda *_args: FakeMemory())
    room = FakeRoom()
    audio = FakeAudioOutput()

    spoken = await agent_main.handle_transcript(room, "こんにちは", audio)

    assert spoken == "こんにちは。続きだよ。"
    assert tts.sentences == ["こんにちは。", "続きだよ。"]
    assert audio.waited is True
    states = [event["wakeState"] for event in room.local_participant.events if event["type"] == "luna_state"]
    assert states[0] == "thinking"
    assert "speaking" in states
    assert states[-1] == "idle"
