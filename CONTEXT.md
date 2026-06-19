# CONTEXT

## Project

This repository implements a Japanese always-on Android voice companion named Luna.
The device sits in kiosk-style display mode, detects wake phrases locally, uses the
Android native recognizer for lightweight Japanese STT by default, and sends the
recognized text to a LiveKit-based home-lab agent over Tailscale.

## User Decisions

- Wake variants: `おいルナ`, `おいルナちゃん`, `ねえ、ルナ`.
- Tailscale is already connected.
- Gemini API key is already available, but must be supplied through `.env`.
- Default STT mode is `android_native`, not server Whisper. A Whisper-compatible
  path remains available for future A/B testing.
- Default TTS priority is FishAudio cloud SaaS, then CosyVoice, then VOICEVOX.
- Scope in this session: create as much Phase 0-6 code as possible and prepare
  the repository for GitHub push. Hardware verification is deferred.

## Non-Goals For This Pass

- Training the final ONNX wake-word classifier. Scripts and asset locations are
  included, but the actual trained `classifier.onnx` must be produced separately.
- Proving the 800 ms first-audio-out target on a physical Android device.
- Lock Task device-owner provisioning. The app includes keep-awake and foreground
  behavior hooks; enterprise provisioning is documented for real devices.

## Privacy Modes

- `STT_MODE=android_native`: audio recognition happens through Android's
  `SpeechRecognizer`. Depending on the device and recognizer provider, this can
  use Google services. It is the lightest client implementation.
- `STT_MODE=whisper_openai`: microphone audio goes to the home-lab LiveKit Agent
  and then to the local Whisper-compatible service.
- `TTS_PROVIDER=fishaudio`: text is sent to FishAudio cloud unless `base_url` is
  pointed at a self-hosted compatible endpoint.
- `AGENT_MODE=realtime`: Gemini Live may receive live audio; this is marked as
  optional because it changes privacy and billing characteristics.
