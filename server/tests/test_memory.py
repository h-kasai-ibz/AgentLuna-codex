import math

import pytest

from luna_agent.memory.store import MemoryStore, _embed


def cosine(left: list[float], right: list[float]) -> float:
    return sum(a * b for a, b in zip(left, right)) / (
        math.sqrt(sum(value * value for value in left)) * math.sqrt(sum(value * value for value in right))
    )


def test_japanese_ngram_embedding_keeps_related_text_closer() -> None:
    query = _embed("好きな飲み物はコーヒー")
    related = _embed("ユーザーはコーヒーが好き")
    unrelated = _embed("明日の天気を調べる")

    assert cosine(query, related) > cosine(query, unrelated)


@pytest.mark.asyncio
async def test_memory_store_round_trip() -> None:
    store = MemoryStore(":memory:", "test_luna", top_k=1)
    await store.add_fact("ユーザーはコーヒーが好き")
    await store.add_fact("明日の天気を調べる")

    results = await store.search("好きな飲み物はコーヒー")

    assert results == ["ユーザーはコーヒーが好き"]
    await store.client.close()
