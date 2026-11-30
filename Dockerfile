# Лёгкий официальный образ Python
FROM python:3.12-slim

# PYTHONDONTWRITEBYTECODE — не создавать .pyc, PYTHONUNBUFFERED — логи сразу в консоль.
# DB_PATH — запасной вариант: если DATABASE_URL (PostgreSQL) не задан,
# SQLite-файл создаётся в /app/data — единственной папке, куда appuser может писать.
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    DB_PATH=/app/data/db.sqlite3

WORKDIR /app

# Непривилегированный пользователь: код ему доступен только на чтение,
# писать он может только в /app/data (там база). Создаём до копирования кода —
# этот слой кэшируется и не пересобирается при правках.
RUN useradd --create-home appuser \
    && mkdir -p /app/data \
    && chown appuser:appuser /app/data

# Сначала только зависимости: этот слой кэшируется и не пересобирается при правках кода.
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

# Собираем статику в /app/staticfiles (её отдаёт WhiteNoise).
# settings.py требует SECRET_KEY, поэтому даём временный — он нужен только на этом шаге.
RUN SECRET_KEY=build-only-not-secret python manage.py collectstatic --noinput

RUN chmod +x entrypoint.sh
USER appuser

EXPOSE 8000

ENTRYPOINT ["./entrypoint.sh"]
