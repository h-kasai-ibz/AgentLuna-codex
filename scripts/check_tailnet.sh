#!/usr/bin/env bash
set -euo pipefail

BASE_URL="${PUBLIC_BASE_URL:-http://127.0.0.1:8787}"
LIVEKIT_HOST="${LIVEKIT_HOST:-127.0.0.1}"
LIVEKIT_PORT="${LIVEKIT_PORT:-7880}"

curl -fsS "$BASE_URL/health"
curl -fsS -o /dev/null "$BASE_URL/wakeword/luna_ja.onnx"
echo "wake-word model ok: $BASE_URL/wakeword/luna_ja.onnx"
python - <<PY
import socket
host = "$LIVEKIT_HOST"
port = int("$LIVEKIT_PORT")
with socket.create_connection((host, port), timeout=5):
    print(f"livekit tcp ok: {host}:{port}")
PY
