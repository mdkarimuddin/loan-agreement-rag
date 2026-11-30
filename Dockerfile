FROM python:3.12-slim
WORKDIR /app

# git needed: llm-eval-harness installs from GitHub
RUN apt-get update \
    && apt-get install -y --no-install-recommends git \
    && rm -rf /var/lib/apt/lists/*

COPY pyproject.toml README.md LICENSE ./
COPY src ./src
COPY data ./data
COPY eval ./eval

# Lite image for Render Free (512MB): hashing embedder + Anthropic only.
RUN pip install --no-cache-dir ".[anthropic]" \
    && apt-get purge -y git \
    && apt-get autoremove -y \
    && rm -rf /var/lib/apt/lists/*

# Ephemeral decision queue on the container filesystem (resets on redeploy — fine for demo).
ENV LOANRAG_DECISIONS_DB=/tmp/loanrag-decisions.db
ENV LOANRAG_DATA_ROOT=/app/data
ENV PORT=8000
EXPOSE 8000

CMD ["sh", "-c", "loanrag serve --port ${PORT:-8000}"]
