import os
import time
import uuid
from pathlib import Path
from typing import Annotated

from dotenv import load_dotenv
from fastapi import FastAPI, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from livekit import api

load_dotenv("../../.env")
load_dotenv()

app = FastAPI(title="Luna Token Server")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
wakeword_dir = Path(os.getenv("WAKEWORD_MODEL_DIR", "/app/wakeword"))
wakeword_dir.mkdir(parents=True, exist_ok=True)
app.mount("/wakeword", StaticFiles(directory=wakeword_dir), name="wakeword")


def env(name: str, default: str) -> str:
    return os.getenv(name, default)


@app.get("/health")
def health() -> dict:
    wakeword_models = {
        name: (wakeword_dir / name).exists()
        for name in ("melspectrogram.onnx", "embedding_model.onnx", "luna_ja.onnx")
    }
    return {
        "ok": True,
        "service": "luna-token-server",
        "livekit_url": env("LIVEKIT_URL", "ws://127.0.0.1:7880"),
        "wakeword_models": wakeword_models,
        "wakeword_ready": all(wakeword_models.values()),
        "time": int(time.time()),
    }


@app.get("/token")
def token(
    identity: Annotated[str | None, Query()] = None,
    room: Annotated[str | None, Query()] = None,
) -> dict:
    api_key = env("LIVEKIT_API_KEY", "devkey")
    api_secret = env("LIVEKIT_API_SECRET", "secret")
    prefix = env("LIVEKIT_ROOM_PREFIX", "luna")
    participant = identity or f"android-{uuid.uuid4().hex[:8]}"
    room_name = room or f"{prefix}-home"

    grants = api.VideoGrants(
        room_join=True,
        room=room_name,
        can_publish=True,
        can_subscribe=True,
        can_publish_data=True,
    )
    access_token = (
        api.AccessToken(api_key, api_secret)
        .with_identity(participant)
        .with_name(participant)
        .with_grants(grants)
        .to_jwt()
    )
    return {
        "token": access_token,
        "identity": participant,
        "room": room_name,
        "url": env("LIVEKIT_URL", "ws://127.0.0.1:7880"),
    }
