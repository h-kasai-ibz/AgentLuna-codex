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
task server:up
task app:android
```

For Android devices, replace all localhost URLs in `.env` with the home-lab
Tailscale IP or MagicDNS name before launching the app.

## Verification Status

This pass builds the code and integration skeleton for Phases 0-6. Real-device
tests, ONNX wake-word training, and measured first-audio-out validation are still
required.
