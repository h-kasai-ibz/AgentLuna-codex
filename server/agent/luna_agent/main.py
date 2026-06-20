from __future__ import annotations

import asyncio
import json
import os
import sys
from collections.abc import AsyncIterator
from contextlib import suppress

from dotenv import load_dotenv

from luna_agent.audio import LiveKitAudioOutput, NullAudioOutput
from luna_agent.config import Settings, build_system_prompt, load_persona
from luna_agent.emotion import strip_emotion_tag
from luna_agent.llm import build_llm_provider
from luna_agent.memory import MemoryStore
from luna_agent.metrics import TurnMetrics
from luna_agent.metrics import now_ms
from luna_agent.tts.base import drain_complete_sentences
from luna_agent.tts.providers import build_tts_chain

load_dotenv("../../.env")
load_dotenv()


async def publish_event(room: object, payload: dict, reliable: bool = True) -> None:
    encoded = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    local_participant = getattr(room, "local_participant", None)
    if local_participant and hasattr(local_participant, "publish_data"):
        await local_participant.publish_data(encoded, reliable=reliable)
    else:
        print(encoded.decode("utf-8"), flush=True)


async def send_state(
    room: object,
    wake_state: str,
    emotion: str = "neutral",
    turn_id: str | None = None,
) -> None:
    payload = {"type": "luna_state", "wakeState": wake_state, "emotion": emotion}
    if turn_id:
        payload["turnId"] = turn_id
    await publish_event(room, payload)


async def generate_text_stream(settings: Settings, user_text: str, metrics: TurnMetrics) -> AsyncIterator[str]:
    persona = load_persona()
    memory = MemoryStore(settings.qdrant_url, settings.memory_collection, settings.memory_top_k)
    memory_started = now_ms()
    try:
        memories = await memory.search(user_text)
    except Exception as exc:
        memories = []
        metrics.log("memory_unavailable", error=str(exc))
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


async def handle_transcript(room: object, user_text: str, audio_output: object | None = None) -> str:
    settings = Settings()
    metrics = TurnMetrics()
    audio_output = audio_output or NullAudioOutput()
    metrics.mark_since_start("stt_final_ms")
    metrics.log("turn_start", stt_mode=settings.stt_mode, user_text=user_text)
    await send_state(room, "thinking", "thinking", metrics.turn_id)

    tts = build_tts_chain(settings)
    sentence_queue: asyncio.Queue[str | None] = asyncio.Queue()
    speaking_started = asyncio.Event()
    first_audio = True
    current_emotion = "neutral"

    def mark_first_audio() -> None:
        nonlocal first_audio
        if not first_audio:
            return
        first_audio = False
        metrics.mark_since_start("first_audio_out_ms")

    async def produce_sentences() -> str:
        nonlocal current_emotion
        raw_text = ""
        emitted_length = 0
        pending = ""
        announced_emotion = ""
        async for token in generate_text_stream(settings, user_text, metrics):
            raw_text += token
            parsed_partial = strip_emotion_tag(raw_text)
            if "<emotion:" in raw_text and ">" not in raw_text:
                continue
            current_emotion = parsed_partial.emotion
            if not speaking_started.is_set() and current_emotion != announced_emotion:
                announced_emotion = current_emotion
                await send_state(room, "thinking", current_emotion, metrics.turn_id)
            body = parsed_partial.text
            pending += body[emitted_length:]
            emitted_length = len(body)
            complete, pending = drain_complete_sentences(pending)
            for sentence in complete:
                await sentence_queue.put(sentence)

        parsed_final = strip_emotion_tag(raw_text)
        current_emotion = parsed_final.emotion
        spoken = parsed_final.text or "すみません、うまく言葉にできませんでした。"
        if not parsed_final.text:
            pending = spoken
        if pending.strip():
            await sentence_queue.put(pending.strip())
        await sentence_queue.put(None)
        return spoken

    async def speak_sentences() -> None:
        speaking_sent = False
        while True:
            sentence = await sentence_queue.get()
            if sentence is None:
                return
            if not speaking_sent:
                speaking_sent = True
                speaking_started.set()
                await send_state(room, "speaking", current_emotion, metrics.turn_id)
            async for audio in tts.synthesize(sentence):
                metrics.tts_provider = audio.provider
                if first_audio:
                    await publish_event(
                        room,
                        {
                            "type": "luna_audio_started",
                            "turnId": metrics.turn_id,
                            "provider": audio.provider,
                            "mimeType": audio.mime_type,
                        },
                        reliable=False,
                    )
                frame_count = await audio_output.play(audio, mark_first_audio)
                if frame_count == 0:
                    mark_first_audio()

    async with asyncio.TaskGroup() as group:
        producer = group.create_task(produce_sentences())
        group.create_task(speak_sentences())
    spoken = producer.result()
    await audio_output.wait_for_playout()

    MemoryStore(settings.qdrant_url, settings.memory_collection, settings.memory_top_k).add_turn_async(user_text, spoken)
    await send_state(room, "idle", current_emotion, metrics.turn_id)
    metrics.log("turn_complete", assistant_text=spoken)
    return spoken


class ConversationController:
    def __init__(self, room: object, audio_output: object) -> None:
        self.room = room
        self.audio_output = audio_output
        self.active_task: asyncio.Task | None = None

    async def submit(self, text: str) -> None:
        text = text.strip()
        if not text:
            return
        await self.cancel()
        self.active_task = asyncio.create_task(self._run(text))

    async def _run(self, text: str) -> None:
        try:
            await handle_transcript(self.room, text, self.audio_output)
        except asyncio.CancelledError:
            raise
        except Exception as exc:
            print(json.dumps({"event": "turn_error", "error": str(exc)}, ensure_ascii=False), flush=True)
            await send_state(self.room, "idle", "concerned")
            await publish_event(self.room, {"type": "luna_error", "message": str(exc)})
        finally:
            if self.active_task is asyncio.current_task():
                self.active_task = None

    async def cancel(self) -> None:
        task = self.active_task
        self.active_task = None
        if task and not task.done():
            task.cancel()
            with suppress(asyncio.CancelledError):
                await task
        await self.audio_output.interrupt()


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
        audio_output = LiveKitAudioOutput(ctx.room)
        await audio_output.start()
        controller = ConversationController(ctx.room, audio_output)
        disconnected = asyncio.Event()
        await send_state(ctx.room, "idle", "neutral")

        @ctx.room.on("data_received")
        def on_data(packet: object) -> None:
            try:
                data = json.loads(packet.data.decode("utf-8"))
            except Exception:
                return
            if data.get("type") == "user_transcript":
                asyncio.create_task(controller.submit(str(data.get("text", ""))))
            if data.get("type") == "barge_in":
                async def interrupt() -> None:
                    await controller.cancel()
                    await send_state(ctx.room, "listening", "thinking")

                asyncio.create_task(interrupt())

        @ctx.room.on("disconnected")
        def on_disconnected(*_args: object) -> None:
            disconnected.set()

        await disconnected.wait()
        await controller.cancel()

    agents.cli.run_app(agents.WorkerOptions(entrypoint_fnc=entrypoint))


def main() -> None:
    mode = sys.argv[1] if len(sys.argv) > 1 else os.getenv("LUNA_AGENT_RUN_MODE", "console")
    if mode in {"dev", "worker", "livekit"}:
        run_livekit_worker()
    else:
        asyncio.run(run_console())


if __name__ == "__main__":
    main()
