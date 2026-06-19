# ADR 0006 - Memory With Qdrant

## Decision

Use Qdrant as the persistent vector store and keep the memory wrapper isolated in
the agent package.

## Rationale

Qdrant is easy to self-host in docker-compose and keeps long-term facts under
home-lab control. The wrapper can later be backed by mem0 directly without
changing the agent's hot path.

## Consequences

- Memory writes are asynchronous after response generation.
- The default test implementation uses deterministic text hashing when embedding
  services are unavailable.
