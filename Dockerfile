FROM mcr.microsoft.com/playwright/python:v1.45.0-jammy

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PLAYWRIGHT_BROWSERS_PATH=/app/pw-browsers \
    UV_LINK_MODE=copy \
    UV_PROJECT_ENVIRONMENT=/app/.venv \
    UV_CACHE_DIR=/home/pwuser/.cache/uv

COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /bin/

WORKDIR /app

# 🔥 確保權限 + cache 目錄存在
RUN mkdir -p /home/pwuser/.cache/uv /app && \
    chown -R pwuser:pwuser /home/pwuser /app

USER pwuser

# 🔥 修正 typo
COPY --chown=pwuser:pwuser pyproject.toml uv.lock ./

# 🔥 cache mount 正確權限
RUN --mount=type=cache,target=/home/pwuser/.cache/uv,uid=1000,gid=1000 \
    uv sync --frozen --no-install-project --no-dev

# 安裝瀏覽器
RUN --mount=type=cache,target=/home/pwuser/.cache/uv,uid=1000,gid=1000 \
    uv run playwright install chromium

# 複製程式
COPY --chown=pwuser:pwuser . .

CMD ["/app/.venv/bin/python", "main.py"]