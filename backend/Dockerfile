FROM python:3.12-slim

WORKDIR /app
COPY backend/requirements.txt /app/backend/requirements.txt
RUN pip install --no-cache-dir -r /app/backend/requirements.txt
COPY backend/app /app/backend/app
COPY backend/alembic /app/backend/alembic
COPY backend/alembic.ini /app/backend/alembic.ini
COPY ai /app/ai
ARG ENABLE_LOCAL_EMBEDDINGS=false
COPY backend/requirements-embeddings.txt backend/fetch_wellness_model.py /app/backend/
RUN if [ "$ENABLE_LOCAL_EMBEDDINGS" = "true" ]; then \
      pip install --no-cache-dir -r /app/backend/requirements-embeddings.txt && \
      python /app/backend/fetch_wellness_model.py; \
    fi
WORKDIR /app/backend
ENV PYTHONPATH=/app
RUN groupadd --system app && useradd --system --gid app --home-dir /app app
RUN chmod -R a+rX /app/backend /app/ai
USER app
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=5s --start-period=30s --retries=3 \
  CMD ["python", "-c", "import os, urllib.request; urllib.request.urlopen('http://127.0.0.1:' + os.getenv('PORT', '8000') + '/health', timeout=3)"]
CMD ["sh", "-c", "alembic upgrade head && exec uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000}"]
