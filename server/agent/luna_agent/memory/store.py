from __future__ import annotations

import asyncio
import hashlib
import uuid
from dataclasses import dataclass

from qdrant_client import AsyncQdrantClient
from qdrant_client.http.models import Distance, PointStruct, VectorParams


def _embed(text: str, size: int = 64) -> list[float]:
    digest = hashlib.sha256(text.encode("utf-8")).digest()
    values = []
    while len(values) < size:
        for byte in digest:
            values.append((byte / 255.0) * 2.0 - 1.0)
            if len(values) == size:
                break
        digest = hashlib.sha256(digest).digest()
    return values


@dataclass
class MemoryStore:
    url: str
    collection: str
    top_k: int = 5
    vector_size: int = 64

    def __post_init__(self) -> None:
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
        hits = await self.client.search(
            collection_name=self.collection,
            query_vector=_embed(query, self.vector_size),
            limit=self.top_k,
        )
        return [str(hit.payload.get("text", "")) for hit in hits if hit.payload and hit.payload.get("text")]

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
        asyncio.create_task(self.add_fact(fact))
