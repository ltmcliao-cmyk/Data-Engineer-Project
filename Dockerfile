# 1. 使用官方 Playwright Python 鏡像
FROM mcr.microsoft.com/playwright/python:v1.45.0-jammy

# 2. 設定環境變數
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    # 這是關鍵：直接指定瀏覽器安裝位置
    PLAYWRIGHT_BROWSERS_PATH=/app/pw-browsers \
    UV_CACHE_DIR=/tmp/uv_cache

# 3. 安裝 uv
COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /bin/

WORKDIR /app

# 4. 安裝依賴 (利用 Cache Mount)
COPY pyproject.toml uv.lock ./
RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --frozen --no-install-project --no-dev

# 5. 安裝瀏覽器
# 因為設定了 PLAYWRIGHT_BROWSERS_PATH，它會直接裝到 /app/pw-browsers
# 不需要手動 mv，且官方 Image 已有 deps，所以只要 install chromium
RUN uv run playwright install chromium

# 6. 安全與權限設定
# 注意：瀏覽器路徑也需要權限
RUN useradd -m appuser && \
    mkdir -p /tmp/uv_cache && \
    chown -R appuser:appuser /app /tmp/uv_cache

USER appuser

# 7. 複製程式碼
COPY --chown=appuser:appuser . .

# 8. 執行 (使用 uv run 確保環境正確)
CMD ["uv", "run", "--no-sync", "main.py"]