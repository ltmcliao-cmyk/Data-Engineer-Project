FROM mcr.microsoft.com/playwright/python:v1.45.0-jammy

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PLAYWRIGHT_BROWSERS_PATH=/app/pw-browsers \
    UV_LINK_MODE=copy \
    UV_PROJECT_ENVIRONMENT=/app/.venv \
    UV_CACHE_DIR=/home/appuser/.cache/uv

COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /bin/

WORKDIR /app

# 建 user（提前！）
RUN useradd -m appuser

# 準備目錄權限
RUN mkdir -p /home/appuser/.cache/uv && \
    chown -R appuser:appuser /home/appuser /app

USER appuser

# 安裝依賴（⚠️ 用 appuser）
COPY --chown=appuser:appuser pyproject.toml uv.lock ./

RUN --mount=type=cache,target=/home/appuser/.cache/uv \
    uv sync --frozen --no-install-project --no-dev

# 安裝瀏覽器
RUN uv run playwright install chromium

# 複製程式
COPY --chown=appuser:appuser . .

CMD ["/app/.venv/bin/python", "main.py"]