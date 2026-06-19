# ADR 0005 - TTS Provider Priority

## Decision

Default to FishAudio cloud SaaS, with CosyVoice then VOICEVOX as fallbacks.
ElevenLabs and Cartesia adapters remain available but are not first priority.

## Rationale

The user requested FishAudio or CosyVoice first. FishAudio also exposes a
LiveKit integration and supports realtime streaming modes. CosyVoice provides a
self-host/cloud-compatible adapter shape.

## Consequences

- FishAudio requires `FISH_API_KEY`.
- If FishAudio fails or is unconfigured, the adapter chain tries CosyVoice and
  then VOICEVOX.
- Cloud TTS sends text to the provider and may incur cost.
