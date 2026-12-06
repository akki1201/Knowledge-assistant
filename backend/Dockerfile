FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

# Dependencies first: this layer is cached until requirements.txt changes.
COPY requirements.txt .
RUN pip install -r requirements.txt

COPY . .

# Run as an unprivileged user; uploaded files live in /app/media (a mounted volume).
RUN useradd --system --uid 1001 appuser && mkdir -p /app/media && chown -R appuser /app
USER appuser

EXPOSE 8000

# Threads let one worker keep several streaming (SSE) answers open at once.
CMD ["gunicorn", "config.wsgi:application", "--bind", "0.0.0.0:8000", \
     "--workers", "2", "--worker-class", "gthread", "--threads", "8", "--timeout", "120"]
