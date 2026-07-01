FROM python:3.12-slim

# Pillow/numpy ship manylinux wheels, so no system build deps are needed.
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

# Install dependencies first for better layer caching.
COPY pyproject.toml setup.py README.md ./
COPY dummygen ./dummygen
RUN pip install --upgrade pip && pip install ".[web]"

# Run as a non-root user.
RUN useradd --create-home appuser
USER appuser

EXPOSE 8000

# Honor the platform-provided $PORT (Cloud Run, Render, Railway, Fly all set it);
# default to 8000 for local `docker run`.
ENV PORT=8000
CMD ["sh", "-c", "gunicorn dummygen.web:app -k uvicorn.workers.UvicornWorker -b 0.0.0.0:${PORT} --workers 2 --timeout 60"]
