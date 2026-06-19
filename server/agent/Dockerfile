FROM python:3.12-slim

WORKDIR /app
RUN apt-get update && apt-get install -y --no-install-recommends build-essential curl && rm -rf /var/lib/apt/lists/*
COPY pyproject.toml README.md ./
COPY luna_agent ./luna_agent
RUN pip install --no-cache-dir -e .

CMD ["python", "-m", "luna_agent.main", "dev"]
