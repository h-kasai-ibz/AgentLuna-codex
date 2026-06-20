# HANDOFF

## Current State

The repository contains an executable Phase 0-6 implementation for Luna:

- Dockerized LiveKit OSS, token server, Qdrant, VOICEVOX, and Luna agent.
- Expo Android app with always-on UI, weather, keep-awake, Android native STT,
  cached offline wake-word ONNX inference, and LiveKit audio playback.
- Agent abstractions for Gemini/local LLM, FishAudio/CosyVoice/VOICEVOX/
  ElevenLabs/Cartesia TTS, memory, emotion parsing, and latency metrics.

## Quick Start

1. Copy `.env.example` to `.env`.
2. Fill `GEMINI_API_KEY` and, for the default TTS path, `FISH_API_KEY`.
3. Replace `LIVEKIT_URL` and `EXPO_PUBLIC_*` URLs with Tailscale addresses for
   Android device testing.
4. Run `task setup`.
5. Run `task wakeword:train` on a GPU-capable machine.
6. Run `task server:up` and `task tailnet:check`.
7. Run `task app:android`.

## Wake Word Assets

Manual trigger works before training. `task wakeword:train` creates and installs
the three required ONNX files. The app fetches them from the token server once
and keeps them in its private cache for offline detection.

## Known Constraints

- Physical Android testing is still required.
- Lock Task mode needs device-owner provisioning or MDM.
- Android native STT privacy depends on the recognizer provider.
- FishAudio/CosyVoice cloud TTS may incur cost and sends text externally.
- `AGENT_MODE=realtime` and server-side Whisper are reserved configuration names;
  the implemented and tested default is Android native STT plus Gemini pipeline.

## Useful Sources Checked

- LiveKit Agents Python package exposes `AgentSession` and plugin extras.
- LiveKit Expo docs require `@livekit/react-native`,
  `@livekit/react-native-webrtc`, and Expo config plugins.
- FishAudio documents a LiveKit plugin with chunked and realtime streaming modes.
