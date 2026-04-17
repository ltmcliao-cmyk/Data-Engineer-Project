FROM mcr.microsoft.com/playwright/python:v1.45.0-jammy

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PLAYWRIGHT_BROWSERS_PATH=/app/pw-browsers \
    UV_LINK_MODE=copy \
    UV_PROJECT_ENVIRONMENT=/app/.venv \
    UV_CACHE_DIR=/home/appuser/.cache/uv

COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /bin/

WORKDIR /app

# 🔥 明確指定 uid（避免不同環境出事）
RUN useradd -u 1000 -m appuser

# 建立 cache + app 權限
RUN mkdir -p /home/appuser/.cache/uv /app && \
    chown -R appuser:appuser /home/appuser /app

USER appuser

# 複製依賴檔
COPY --chown=appuser:appuser pyproject.toml uv.lock ./

# 🔥 關鍵：cache mount 要帶 uid/gid
RUN --mount=type=cache,target=/home/appuser/.cache/uv,uid=1000,gid=1000 \
    uv sync --frozen --no-install-project --no-dev

# 安裝瀏覽器（同樣吃 cache，比較快）
RUN --mount=type=cache,target=/home/appuser/.cache/uv,uid=1000,gid=1000 \
    uv run playwright install chromium

# 複製程式碼
COPY --chown=appuser:appuser . .

# 啟動
CMD ["/app/.venv/bin/python", "main.py"]