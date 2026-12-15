
FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy

# Install uv
COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /bin/

WORKDIR /app

# Copy project files
COPY . .

# Install dependencies from uv.lock
RUN uv sync --frozen --no-dev

# FastAPI backend
EXPOSE 8000

CMD ["sh", "-c", "uv run --no-dev uvicorn app:app --host 0.0.0.0 --port ${PORT:-8000}"]
