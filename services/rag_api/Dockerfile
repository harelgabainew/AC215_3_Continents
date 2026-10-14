# RAG API: semantic search over FRED series metadata.
# The Chroma database and the model weights are not in the image; they are
# mounted as volumes when the container starts (see README).
FROM python:3.14-slim
COPY --from=ghcr.io/astral-sh/uv:0.12.2 /uv /bin/uv

WORKDIR /app

# Dependencies first: Docker caches this layer, so code edits don't reinstall them.
COPY pyproject.toml uv.lock ./
RUN uv sync --locked

# The code keeps its package path, because it imports services.rag_api.*.
COPY *.py services/rag_api/

ENV PATH="/app/.venv/bin:$PATH"
EXPOSE 8001
CMD ["python", "-m", "uvicorn", "services.rag_api.api:app", "--host", "0.0.0.0", "--port", "8001"]
