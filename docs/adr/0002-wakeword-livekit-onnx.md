# ADR 0002 - Offline ONNX Wake Word

## Decision

Use a three-stage ONNX wake-word pipeline compatible with livekit-wakeword /
openWakeWord outputs: melspectrogram, embedding model, and classifier.

## Rationale

Wake detection must run offline and must not send audio to the server before
wake. ONNX Runtime on React Native supports this deployment shape.

## Consequences

- The first implementation includes the runtime wrapper and manual trigger mode.
- Final acceptance requires trained model files and a false-positive trial.
