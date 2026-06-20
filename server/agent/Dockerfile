FROM python:3.12-slim

WORKDIR /app
RUN apt-get update && apt-get install -y --no-install-recommends build-essential curl && rm -rf /var/lib/apt/lists/*
COPY server/agent/pyproject.toml server/agent/README.md ./
COPY server/agent/luna_agent ./luna_agent
COPY persona ./persona
RUN pip install --no-cache-dir -e .

CMD ["python", "-m", "luna_agent.main", "dev"]
