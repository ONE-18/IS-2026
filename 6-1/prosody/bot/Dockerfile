FROM python:3.11-slim
COPY --from=ghcr.io/astral-sh/uv:0.9.17 /uv /usr/local/bin/uv
WORKDIR /app
COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev
COPY bot_sencillo.py ./
ENV PYTHONUNBUFFERED=1
CMD ["/app/.venv/bin/python", "bot_sencillo.py"]
