#!/bin/sh
# Выполняется при каждом старте контейнера.
set -e  # при любой ошибке — остановиться, а не запускать сервер с неготовой базой

# Создаёт/обновляет таблицы в базе на volume (повторный запуск безопасен).
python manage.py migrate --noinput

# exec заменяет shell на gunicorn — контейнер корректно получает сигнал остановки.
exec gunicorn config.wsgi:application \
    --bind 0.0.0.0:8000 \
    --workers 2 \
    --access-logfile -
