from __future__ import annotations

import asyncio
import json
import os
import sys
from collections.abc import AsyncIterator

from dotenv import load_dotenv

from luna_agent.config import Settings, build_system_prompt, load_persona
from luna_agent.emotion import strip_emotion_tag
from luna_agent.llm import build_llm_provider
from luna_agent.memory import MemoryStore
from luna_agent.metrics import TurnMetrics
from luna_agent.metrics import now_ms
from luna_agent.tts.base import sentence_chunks
from luna_agent.tts.providers import build_tts_chain

load_dotenv("../../.env")
load_dotenv()


async def send_state(room: object, wake_state: str, emotion: str = "neutral") -> None:
    payload = json.dumps({"type": "luna_state", "wakeState": wake_state, "emotion": emotion}, ensure_ascii=False).encode("utf-8")
    local_participant = getattr(room, "local_participant", None)
    if local_participant and hasattr(local_participant, "publish_data"):
        await local_participant.publish_data(payload, reliable=True)
    else:
        print(payload.decode("utf-8"), flush=True)


async def generate_text_stream(settings: Settings, user_text: str, metrics: TurnMetrics) -> AsyncIterator[str]:
    persona = load_persona()
    memory = MemoryStore(settings.qdrant_url, settings.memory_collection, settings.memory_top_k)
    memory_started = now_ms()
    memories = await memory.search(user_text)
    metrics.memory_search_ms = now_ms() - memory_started
    system_prompt = build_system_prompt(persona, memories)
    llm = build_llm_provider(settings)
    metrics.llm_provider = llm.name

    first = True
    async for token in llm.stream(system_prompt, user_text):
        if first:
            metrics.mark_since_start("ttft_ms")
            first = False
        yield token


async def handle_transcript(room: object, user_text: str) -> str:
    settings = Settings()
    metrics = TurnMetrics()
    metrics.mark_since_start("stt_final_ms")
    metrics.log("turn_start", stt_mode=settings.stt_mode, user_text=user_text)
    await send_state(room, "thinking", "thinking")

    raw_text = ""
    async for token in generate_text_stream(settings, user_text, metrics):
        raw_text += token
        if len(raw_text) > 24 and metrics.ttft_ms:
            parsed = strip_emotion_tag(raw_text)
            await send_state(room, "thinking", parsed.emotion)

    parsed = strip_emotion_tag(raw_text)
    tts = build_tts_chain(settings)
    await send_state(room, "speaking", parsed.emotion)

    spoken = parsed.text or "すみません、うまく言葉にできませんでした。"
    first_audio = True
    for sentence in sentence_chunks(spoken):
        async for audio in tts.synthesize(sentence):
            metrics.tts_provider = audio.provider
            if first_audio:
                metrics.mark_since_start("first_audio_out_ms")
                first_audio = False
            # In the production LiveKit media path this byte chunk should be written
            # to an AudioSource/track. For the scaffold we publish metadata so the
            # Android client can confirm streaming events before hardware testing.
            local_participant = getattr(room, "local_participant", None)
            if local_participant and hasattr(local_participant, "publish_data"):
                await local_participant.publish_data(
                    json.dumps(
                        {
                            "type": "luna_audio_chunk",
                            "provider": audio.provider,
                            "mimeType": audio.mime_type,
                            "bytes": len(audio.data),
                        },
                        ensure_ascii=False,
                    ).encode("utf-8"),
                    reliable=False,
                )

    MemoryStore(settings.qdrant_url, settings.memory_collection, settings.memory_top_k).add_turn_async(user_text, spoken)
    await send_state(room, "idle", parsed.emotion)
    metrics.log("turn_complete", assistant_text=spoken)
    return spoken


async def run_console() -> None:
    print("Luna console mode. Type Japanese text and press Enter.", flush=True)
    class ConsoleRoom:
        local_participant = None

    room = ConsoleRoom()
    while True:
        line = await asyncio.to_thread(sys.stdin.readline)
        if not line:
            break
        await handle_transcript(room, line.strip())


def run_livekit_worker() -> None:
    from livekit import agents

    async def entrypoint(ctx: agents.JobContext) -> None:
        await ctx.connect()
        await send_state(ctx.room, "idle", "neutral")

        @ctx.room.on("data_received")
        def on_data(packet: object) -> None:
            try:
                data = json.loads(packet.data.decode("utf-8"))
            except Exception:
                return
            if data.get("type") == "user_transcript":
                asyncio.create_task(handle_transcript(ctx.room, str(data.get("text", ""))))
            if data.get("type") == "barge_in":
                asyncio.create_task(send_state(ctx.room, "listening", "thinking"))

    agents.cli.run_app(agents.WorkerOptions(entrypoint_fnc=entrypoint))


def main() -> None:
    mode = sys.argv[1] if len(sys.argv) > 1 else os.getenv("LUNA_AGENT_RUN_MODE", "console")
    if mode in {"dev", "worker", "livekit"}:
        run_livekit_worker()
    else:
        asyncio.run(run_console())


if __name__ == "__main__":
    main()
