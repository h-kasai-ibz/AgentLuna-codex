# Luna Companion

Luna is an always-on Japanese Android voice companion. It keeps a kiosk-style
display active, detects wake phrases locally, uses Android native STT by default,
and connects to a self-hosted LiveKit home-lab stack over Tailscale.

## Defaults

- Wake phrases: `おいルナ`, `おいルナちゃん`, `ねえ、ルナ`
- STT: Android native `SpeechRecognizer`
- LLM: Gemini Flash
- TTS priority: FishAudio, CosyVoice, VOICEVOX
- Network: Tailscale-ready self-hosted services

## Layout

- `app/`: Expo React Native Android app
- `server/`: LiveKit, token server, Qdrant, TTS services, Luna agent
- `persona/persona.yaml`: one-file personality and voice configuration
- `docs/`: architecture, ADRs, and phase acceptance criteria

## Run

```bash
cp .env.example .env
task setup
task wakeword:train
task server:up
task tailnet:check
task app:android
```

For Android devices, replace all localhost URLs in `.env` with the home-lab
Tailscale IP or MagicDNS name before launching the app.

`task wakeword:train` uses the official `livekit-wakeword` VoxCPM pipeline. It
generates Japanese samples for all three phrases, trains `luna_ja.onnx`, and
installs that classifier plus the shared feature models under
`server/data/wakeword/`. The Android app downloads them once over Tailscale and
then performs detection offline.

The default TTS chain is FishAudio, then CosyVoice, then VOICEVOX. CosyVoice can
use either a local HTTP-compatible service or Alibaba Model Studio when
`DASHSCOPE_API_KEY`, `COSYVOICE_MODEL`, and `COSYVOICE_VOICE` are set.

## Verification Status

The pipeline now publishes decoded TTS audio as a LiveKit audio track, supports
barge-in cancellation, streams Gemini output into sentence-level TTS, and runs
the complete ONNX wake-word inference chain on Android. Real-device tests, the
GPU wake-word training run, and measured first-audio-out validation remain.
