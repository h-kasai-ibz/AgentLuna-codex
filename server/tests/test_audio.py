import io
import wave

from luna_agent.audio import decode_audio, iter_pcm_frames


def test_pcm_frames_are_twenty_milliseconds_with_exact_tail() -> None:
    full_frame = 48_000 * 20 // 1000 * 2
    pcm = bytes(full_frame * 2 + 10)

    frames = list(iter_pcm_frames(pcm))

    assert [len(frame) for frame in frames] == [full_frame, full_frame, 10]
    assert b"".join(frames) == pcm


def test_decode_audio_flushes_resampler_tail() -> None:
    source = io.BytesIO()
    with wave.open(source, "wb") as output:
        output.setnchannels(1)
        output.setsampwidth(2)
        output.setframerate(24_000)
        output.writeframes(bytes(2_400 * 2))

    pcm = b"".join(decode_audio(source.getvalue()))

    assert len(pcm) == 4_800 * 2
