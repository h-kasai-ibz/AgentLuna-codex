# ADR 0003 - Android Native STT As Default

## Decision

Set `STT_MODE=android_native` as the default for this build.

## Rationale

The user explicitly selected Android native STT as the lightest path. It removes
server GPU pressure and keeps the home-lab stack smaller. A local Whisper
OpenAI-compatible path remains available for later comparison.

## Consequences

- The client sends final transcripts to the agent over LiveKit data messages.
- Privacy depends on the Android recognizer provider installed on the device.
- Barge-in is detected on the client when STT restarts while TTS is playing.
