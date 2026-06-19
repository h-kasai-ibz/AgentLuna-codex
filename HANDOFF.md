# HANDOFF

## Current State

The repository contains a full Phase 0-6 scaffold for Luna:

- Dockerized LiveKit OSS, token server, Qdrant, VOICEVOX, and Luna agent.
- Expo Android app with always-on UI, weather, keep-awake, manual trigger,
  Android native STT wrapper, wake-word ONNX wrapper, and LiveKit data handling.
- Agent abstractions for Gemini/local LLM, FishAudio/CosyVoice/VOICEVOX/
  ElevenLabs/Cartesia TTS, memory, emotion parsing, and latency metrics.

## Quick Start

1. Copy `.env.example` to `.env`.
2. Fill `GEMINI_API_KEY` and, for the default TTS path, `FISH_API_KEY`.
3. Replace `LIVEKIT_URL` and `EXPO_PUBLIC_*` URLs with Tailscale addresses for
   Android device testing.
4. Run `task setup`.
5. Run `task server:up`.
6. Run `task app:android`.

## Wake Word Assets

Manual trigger works before training. For real wake detection, train the three
ONNX files and place them under `app/assets/wakeword/`.

## Known Constraints

- Physical Android testing is still required.
- Lock Task mode needs device-owner provisioning or MDM.
- Android native STT privacy depends on the recognizer provider.
- FishAudio/CosyVoice cloud TTS may incur cost and sends text externally.
- Gemini Live realtime mode is present as a configuration concept, but should be
  validated against the final SDK/API version before production use.

## Useful Sources Checked

- LiveKit Agents Python package exposes `AgentSession` and plugin extras.
- LiveKit Expo docs require `@livekit/react-native`,
  `@livekit/react-native-webrtc`, and Expo config plugins.
- FishAudio documents a LiveKit plugin with chunked and realtime streaming modes.
