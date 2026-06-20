from luna_agent.tts.base import drain_complete_sentences, sentence_chunks


def test_sentence_chunks_japanese_punctuation() -> None:
    assert sentence_chunks("こんにちは。今日はどうしましたか？") == [
        "こんにちは。",
        "今日はどうしましたか？",
    ]


def test_sentence_chunks_long_text() -> None:
    chunks = sentence_chunks("あ" * 90, max_chars=40)
    assert [len(chunk) for chunk in chunks] == [40, 40, 10]


def test_drain_complete_sentences_keeps_unfinished_tail() -> None:
    chunks, tail = drain_complete_sentences("今日は晴れです。散歩に")

    assert chunks == ["今日は晴れです。"]
    assert tail == "散歩に"
