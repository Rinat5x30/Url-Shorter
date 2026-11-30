FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    DB_PATH=/app/data/db.sqlite3

WORKDIR /app

RUN useradd --create-home appuser \
    && mkdir -p /app/data \
    && chown appuser:appuser /app/data

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

RUN SECRET_KEY=build-only-not-secret python manage.py collectstatic --noinput

RUN chmod +x entrypoint.sh
USER appuser

EXPOSE 8000

ENTRYPOINT ["./entrypoint.sh"]
