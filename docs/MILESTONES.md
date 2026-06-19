# Milestones

## Phase 0 - Design

Acceptance:
- Architecture, ADRs, context, handoff, repository layout, and task runner exist.
- Each phase has measurable acceptance and falsification criteria.

Falsification:
- A required component cannot run in either the selected SaaS mode or an
  open-source fallback mode.

Status: code artifacts created.

## Phase 1 - Server Foundation

Acceptance:
- `task server:up` starts LiveKit OSS, token server, Qdrant, VOICEVOX, and the
  Luna agent containers.
- `task server:health` returns healthy JSON for token server and checks LiveKit
  TCP availability.
- Android can reach `LIVEKIT_URL` and `PUBLIC_BASE_URL` through Tailscale.

Falsification:
- Any service is unreachable from the Tailnet after DNS/IP replacement.

Status: docker-compose and health endpoints created; Tailnet test pending.

## Phase 2 - Agent Pipeline

Acceptance:
- Agent supports `AGENT_MODE=pipeline` and `AGENT_MODE=realtime`.
- Pipeline mode supports `STT_MODE=android_native` text ingress and optional
  `STT_MODE=whisper_openai`.
- LLM provider can switch between Gemini and local OpenAI-compatible endpoint.
- TTS provider can switch among FishAudio, CosyVoice, VOICEVOX, ElevenLabs, and
  Cartesia through one adapter interface.
- Logs include `stt_final_ms`, `ttft_ms`, `first_audio_out_ms`, and provider names.

Falsification:
- First audio out exceeds 1.2 s after trying FishAudio/CosyVoice and prompt
  shortening; switch to `AGENT_MODE=realtime` or local LLM for the next trial.

Status: provider abstractions and agent skeleton created; live audio test pending.

## Phase 3 - Memory

Acceptance:
- `MemoryStore.search()` returns top-K remembered facts before response.
- `MemoryStore.add_turn_async()` persists user/assistant facts after the reply.
- Restarting the agent keeps memories in Qdrant.

Falsification:
- Memory search adds more than 150 ms to hot-path median latency; use cached
  recent memories and async refresh.

Status: Qdrant-backed store wrapper created; integration test pending.

## Phase 4 - React Native Client

Acceptance:
- Expo dev build launches on Android.
- Clock, weather, and animated orb stay visible with keep-awake enabled.
- Manual trigger starts STT, connects to LiveKit, sends transcript, and receives
  state/emotion data events.

Falsification:
- LiveKit Expo native plugins fail in managed build; use prebuild/dev-client.

Status: Expo TypeScript app created; device build pending.

## Phase 5 - Wake Word

Acceptance:
- Wake detector runs fully offline from PCM frames and ONNX files.
- Variants `おいルナ`, `おいルナちゃん`, and `ねえ、ルナ` trigger listening.
- Thirty-minute false-positive trial remains below the configured threshold.

Falsification:
- False positives exceed threshold after score/cooldown tuning; train more
  Japanese negatives or add a second verifier.

Status: ONNX runtime wrapper and asset contract created; model training pending.

## Phase 6 - Kiosk And E2E

Acceptance:
- Screen remains awake, app resumes automatically, and microphone permission is
  stable.
- End-to-end measured first-audio-out reaches target <= 800 ms or acceptable
  <= 1.2 s in the selected configuration.
- Barge-in stops current TTS playback when new user speech starts.

Falsification:
- Android OEM background restrictions stop audio capture; move to a native
  foreground service module and device-owner Lock Task provisioning.

Status: keep-awake and provisioning notes created; physical test pending.
