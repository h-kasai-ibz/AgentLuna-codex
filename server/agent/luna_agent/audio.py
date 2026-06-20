from __future__ import annotations

import io
from collections.abc import Callable, Iterator

from luna_agent.tts.base import AudioChunk


SAMPLE_RATE = 48_000
NUM_CHANNELS = 1
FRAME_DURATION_MS = 20
BYTES_PER_SAMPLE = 2


def iter_pcm_frames(
    pcm: bytes,
    sample_rate: int = SAMPLE_RATE,
    frame_duration_ms: int = FRAME_DURATION_MS,
) -> Iterator[bytes]:
    bytes_per_frame = sample_rate * frame_duration_ms // 1000 * BYTES_PER_SAMPLE
    for offset in range(0, len(pcm), bytes_per_frame):
        frame = pcm[offset : offset + bytes_per_frame]
        if frame:
            yield frame


def decode_audio(data: bytes) -> Iterator[bytes]:
    """Decode encoded TTS audio to packed 48 kHz mono signed 16-bit PCM."""
    import av

    with av.open(io.BytesIO(data), mode="r") as container:
        resampler = av.AudioResampler(format="s16", layout="mono", rate=SAMPLE_RATE)
        for source_frame in container.decode(audio=0):
            converted = resampler.resample(source_frame)
            yield from _resampled_pcm(converted)
        yield from _resampled_pcm(resampler.resample(None))


def _resampled_pcm(converted: object) -> Iterator[bytes]:
    if converted is None:
        return
    frames = converted if isinstance(converted, list) else [converted]
    for frame in frames:
        pcm = bytes(frame.planes[0])[: frame.samples * BYTES_PER_SAMPLE]
        yield from iter_pcm_frames(pcm)


class NullAudioOutput:
    async def start(self) -> None:
        return

    async def play(self, _chunk: AudioChunk, on_first_frame: Callable[[], None] | None = None) -> int:
        if on_first_frame:
            on_first_frame()
        return 0

    async def interrupt(self) -> None:
        return

    async def wait_for_playout(self) -> None:
        return


class LiveKitAudioOutput:
    def __init__(self, room: object) -> None:
        self.room = room
        self.source = None
        self.track = None

    async def start(self) -> None:
        if self.source is not None:
            return
        from livekit import rtc

        self.source = rtc.AudioSource(SAMPLE_RATE, NUM_CHANNELS)
        self.track = rtc.LocalAudioTrack.create_audio_track("luna-voice", self.source)
        options = rtc.TrackPublishOptions(source=rtc.TrackSource.SOURCE_MICROPHONE)
        await self.room.local_participant.publish_track(self.track, options)

    async def play(self, chunk: AudioChunk, on_first_frame: Callable[[], None] | None = None) -> int:
        from livekit import rtc

        await self.start()
        frame_count = 0
        for pcm in decode_audio(chunk.data):
            samples = len(pcm) // BYTES_PER_SAMPLE
            frame = rtc.AudioFrame.create(SAMPLE_RATE, NUM_CHANNELS, samples)
            frame.data.cast("B")[: len(pcm)] = pcm
            await self.source.capture_frame(frame)
            frame_count += 1
            if frame_count == 1 and on_first_frame:
                on_first_frame()
        return frame_count

    async def interrupt(self) -> None:
        if self.source is not None:
            self.source.clear_queue()

    async def wait_for_playout(self) -> None:
        if self.source is not None:
            await self.source.wait_for_playout()
