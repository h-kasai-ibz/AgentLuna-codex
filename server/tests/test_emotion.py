from luna_agent.emotion import strip_emotion_tag


def test_strip_known_emotion() -> None:
    parsed = strip_emotion_tag("<emotion:happy> こんにちは。")
    assert parsed.emotion == "happy"
    assert parsed.text == "こんにちは。"


def test_strip_unknown_emotion_defaults() -> None:
    parsed = strip_emotion_tag("<emotion:wild> 了解です。")
    assert parsed.emotion == "neutral"
    assert parsed.text == "了解です。"
