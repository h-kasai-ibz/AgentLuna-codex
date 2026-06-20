from luna_agent.llm.providers import gemini_text_parts


def test_gemini_text_parts_preserves_japanese_and_escapes() -> None:
    payload = {
        "candidates": [
            {
                "content": {
                    "parts": [
                        {"text": "<emotion:happy>こんにちは。\n"},
                        {"text": "今日はどうしたの？"},
                    ]
                }
            }
        ]
    }

    assert gemini_text_parts(payload) == ["<emotion:happy>こんにちは。\n", "今日はどうしたの？"]
