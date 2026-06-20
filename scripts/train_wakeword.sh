#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
CONFIG="${1:-$ROOT/wakeword/luna-ja.yaml}"
VENV="${WAKEWORD_VENV:-$ROOT/.wakeword-venv}"
OUTPUT="$ROOT/wakeword/output/luna_ja/luna_ja.onnx"
DEST="$ROOT/server/data/wakeword"

cd "$ROOT"
python3 -m venv "$VENV"
"$VENV/bin/pip" install --upgrade pip
"$VENV/bin/pip" install 'livekit-wakeword[train,eval,export,voxcpm]'
"$VENV/bin/livekit-wakeword" setup --config "$CONFIG"
"$VENV/bin/livekit-wakeword" run "$CONFIG"

mkdir -p "$DEST"
cp "$OUTPUT" "$DEST/luna_ja.onnx"
"$VENV/bin/python" - "$DEST" <<'PY'
from importlib.resources import files
from pathlib import Path
import shutil
import sys

destination = Path(sys.argv[1])
resources = files("livekit.wakeword.resources")
for name in ("melspectrogram.onnx", "embedding_model.onnx"):
    shutil.copyfile(resources.joinpath(name), destination / name)
PY

echo "Wake-word models installed in $DEST"
