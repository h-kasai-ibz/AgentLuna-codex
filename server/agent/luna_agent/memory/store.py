from __future__ import annotations

import asyncio
import hashlib
import math
import uuid
from dataclasses import dataclass

from qdrant_client import AsyncQdrantClient
from qdrant_client.http.models import Distance, PointStruct, VectorParams


def _embed(text: str, size: int = 64) -> list[float]:
    normalized = "".join(text.lower().split())
    values = [0.0] * size
    features = [normalized[index : index + width] for width in (1, 2, 3) for index in range(len(normalized) - width + 1)]
    for feature in features:
        digest = hashlib.blake2b(feature.encode("utf-8"), digest_size=8).digest()
        bucket = int.from_bytes(digest[:4], "little") % size
        sign = 1.0 if digest[4] & 1 else -1.0
        values[bucket] += sign
    norm = math.sqrt(sum(value * value for value in values))
    if norm:
        return [value / norm for value in values]
    return values


@dataclass
class MemoryStore:
    url: str
    collection: str
    top_k: int = 5
    vector_size: int = 64

    def __post_init__(self) -> None:
        if self.url == ":memory:":
            self.client = AsyncQdrantClient(location=":memory:")
        else:
            self.client = AsyncQdrantClient(url=self.url)

    async def ensure(self) -> None:
        collections = await self.client.get_collections()
        names = {collection.name for collection in collections.collections}
        if self.collection not in names:
            await self.client.create_collection(
                collection_name=self.collection,
                vectors_config=VectorParams(size=self.vector_size, distance=Distance.COSINE),
            )

    async def search(self, query: str) -> list[str]:
        await self.ensure()
        response = await self.client.query_points(
            collection_name=self.collection,
            query=_embed(query, self.vector_size),
            limit=self.top_k,
        )
        return [str(hit.payload.get("text", "")) for hit in response.points if hit.payload and hit.payload.get("text")]

    async def add_fact(self, text: str) -> None:
        await self.ensure()
        await self.client.upsert(
            collection_name=self.collection,
            points=[
                PointStruct(
                    id=str(uuid.uuid4()),
                    vector=_embed(text, self.vector_size),
                    payload={"text": text},
                )
            ],
        )

    def add_turn_async(self, user_text: str, assistant_text: str) -> None:
        fact = f"ユーザ発話: {user_text}\nルナ応答: {assistant_text}"
        task = asyncio.create_task(self.add_fact(fact))
        task.add_done_callback(_consume_background_error)


def _consume_background_error(task: asyncio.Task) -> None:
    try:
        task.result()
    except Exception:
        pass
