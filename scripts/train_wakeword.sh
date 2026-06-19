#!/usr/bin/env bash
set -euo pipefail

echo "Train wake-word models with livekit-wakeword/openWakeWord tooling."
echo "Target variants:"
echo "  - おいルナ"
echo "  - おいルナちゃん"
echo "  - ねえ、ルナ"
echo
echo "Expected output files:"
echo "  app/assets/wakeword/melspectrogram.onnx"
echo "  app/assets/wakeword/embedding_model.onnx"
echo "  app/assets/wakeword/classifier.onnx"
echo
echo "This script is a placeholder because final training depends on the selected"
echo "Japanese synthetic voice corpus and negative-noise dataset."
