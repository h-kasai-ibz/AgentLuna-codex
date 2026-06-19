from __future__ import annotations

import re
from dataclasses import dataclass

ALLOWED = {"neutral", "happy", "sad", "excited", "thinking", "concerned"}
DEFAULT = "neutral"
TAG_RE = re.compile(r"<emotion:([a-z_]+)>", re.IGNORECASE)


@dataclass(frozen=True)
class EmotionParse:
    emotion: str
    text: str


def strip_emotion_tag(text: str) -> EmotionParse:
    match = TAG_RE.search(text)
    if not match:
        return EmotionParse(DEFAULT, text.strip())
    emotion = match.group(1).lower()
    if emotion not in ALLOWED:
        emotion = DEFAULT
    cleaned = (text[: match.start()] + text[match.end() :]).strip()
    return EmotionParse(emotion, cleaned)
