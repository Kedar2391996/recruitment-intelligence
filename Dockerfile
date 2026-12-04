FROM python:3.12-slim

# Copy uv from the official container image
COPY --from=ghcr.io/astral-sh/uv:0.12.19 /uv /uvx /bin/

# Application working directory
WORKDIR /app

# Python and uv runtime configuration
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    UV_PYTHON_DOWNLOADS=never \
    UV_LINK_MODE=copy \
    PATH="/app/.venv/bin:$PATH"

# Install locked production dependencies
COPY pyproject.toml uv.lock ./

RUN uv sync --locked --no-dev --no-install-project

# Copy application source
COPY . .

# Install the project
RUN uv sync --locked --no-dev

# Create a non-root runtime user
RUN useradd --create-home --uid 10001 appuser \
    && chown -R appuser:appuser /app

USER appuser

# Supported application ports
EXPOSE 8000 8001 8501

# Default startup command
CMD ["sh", "-c", "uvicorn app.api.main:app --host 0.0.0.0 --port ${PORT:-8000}"]