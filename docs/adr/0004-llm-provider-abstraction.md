# ADR 0004 - LLM Provider Abstraction

## Decision

Expose `LLM_PROVIDER=gemini|local_openai`.

## Rationale

Gemini Flash is the default because the user has an API key. A local
OpenAI-compatible endpoint keeps the home-lab option available for latency and
privacy A/B tests.

## Consequences

- Prompts must stay short and stream tokens.
- Memory search is limited to top-K facts and can be cached if latency rises.
