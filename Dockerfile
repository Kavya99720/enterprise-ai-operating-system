# NOT YET RUN: this Dockerfile has never been built. Backend image.
FROM python:3.13-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app/backend

WORKDIR /app

COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

COPY alembic.ini ./
COPY backend ./backend

# Downloaded embedding models and uploaded files live in these paths; mount
# volumes there if you want them to persist.
RUN mkdir -p /app/backend/storage/documents

EXPOSE 8000

CMD ["uvicorn", "backend.main:app", "--host", "0.0.0.0", "--port", "8000"]
