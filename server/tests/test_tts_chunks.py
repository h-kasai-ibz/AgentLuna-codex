from luna_agent.tts.base import sentence_chunks


def test_sentence_chunks_japanese_punctuation() -> None:
    assert sentence_chunks("こんにちは。今日はどうしましたか？") == [
        "こんにちは。",
        "今日はどうしましたか？",
    ]


def test_sentence_chunks_long_text() -> None:
    chunks = sentence_chunks("あ" * 90, max_chars=40)
    assert [len(chunk) for chunk in chunks] == [40, 40, 10]
