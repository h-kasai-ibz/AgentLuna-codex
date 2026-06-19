from __future__ import annotations

import json
import time
import uuid
from dataclasses import dataclass, field


def now_ms() -> int:
    return int(time.perf_counter() * 1000)


@dataclass
class TurnMetrics:
    turn_id: str = field(default_factory=lambda: uuid.uuid4().hex[:12])
    started_ms: int = field(default_factory=now_ms)
    stt_final_ms: int | None = None
    memory_search_ms: int | None = None
    ttft_ms: int | None = None
    first_audio_out_ms: int | None = None
    llm_provider: str = ""
    tts_provider: str = ""

    def mark_since_start(self, field_name: str) -> None:
        setattr(self, field_name, now_ms() - self.started_ms)

    def log(self, event: str, **extra: object) -> None:
        payload = {
            "event": event,
            "turn_id": self.turn_id,
            "stt_final_ms": self.stt_final_ms,
            "memory_search_ms": self.memory_search_ms,
            "ttft_ms": self.ttft_ms,
            "first_audio_out_ms": self.first_audio_out_ms,
            "llm_provider": self.llm_provider,
            "tts_provider": self.tts_provider,
            **extra,
        }
        print(json.dumps(payload, ensure_ascii=False), flush=True)
