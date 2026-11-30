"""Настройки проекта. Всё, что отличается между ноутбуком и сервером, читаем из переменных окружения."""

import os
from pathlib import Path
from urllib.parse import unquote, urlparse

BASE_DIR = Path(__file__).resolve().parent.parent



def env_bool(name: str, default: str) -> bool:
    """Читает логическую переменную окружения: "True", "true", "1" -> True."""
    return os.environ.get(name, default).lower() in ("true", "1")


def env_list(name: str, default: str) -> list[str]:
    """Читает список через запятую, убирая пробелы: "a.com, b.com" -> ["a.com", "b.com"]."""
    return [item.strip() for item in os.environ.get(name, default).split(",") if item.strip()]


DEBUG = env_bool("DEBUG", "False")

# На сервере (DEBUG=False) секретный ключ обязан прийти из окружения — иначе падаем сразу.
SECRET_KEY = os.environ.get("SECRET_KEY", "")
if not SECRET_KEY:
    if not DEBUG:
        raise RuntimeError("Задайте переменную окружения SECRET_KEY")
    SECRET_KEY = "dev-only-insecure-key"

# Списки задаются через запятую: "example.com,www.example.com"
ALLOWED_HOSTS = env_list("ALLOWED_HOSTS", "localhost,127.0.0.1")
CSRF_TRUSTED_ORIGINS = env_list("CSRF_TRUSTED_ORIGINS", "")

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    # В разработке статику тоже отдаёт WhiteNoise: при DEBUG=True он запрещает браузеру
    # кэшировать CSS/JS, поэтому после правок всегда загружаются свежие файлы.
    "whitenoise.runserver_nostatic",
    "django.contrib.staticfiles",
    "shortener",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",  # отдаёт статику без nginx
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "config.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

WSGI_APPLICATION = "config.wsgi.application"

# База данных:
#   задан DATABASE_URL -> PostgreSQL (сервер, Docker);
#   не задан           -> SQLite в файле (быстрый локальный запуск и тесты).
# Формат адреса: postgres://пользователь:пароль@хост:5432/имя_базы
DATABASE_URL = os.environ.get("DATABASE_URL", "")
if DATABASE_URL:
    db_url = urlparse(DATABASE_URL)  # разбираем адрес на части стандартной библиотекой
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.postgresql",
            "NAME": db_url.path.lstrip("/"),
            # unquote: спецсимволы в логине/пароле внутри адреса записываются как %40 и т. п.
            "USER": unquote(db_url.username or ""),
            "PASSWORD": unquote(db_url.password or ""),
            "HOST": db_url.hostname,
            "PORT": db_url.port or 5432,
        }
    }
else:
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.sqlite3",
            "NAME": os.environ.get("DB_PATH", BASE_DIR / "db.sqlite3"),
        }
    }

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

LANGUAGE_CODE = "ru"
TIME_ZONE = "UTC"
USE_I18N = True
USE_TZ = True

STATIC_URL = "static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
# На сервере статика сжимается и получает хеш в имени (style.abc123.css) — нужен collectstatic,
# он выполняется при сборке Docker-образа. В разработке и тестах — обычное хранилище.
STORAGES = {
    "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    "staticfiles": {
        "BACKEND": (
            "django.contrib.staticfiles.storage.StaticFilesStorage"
            if DEBUG
            else "whitenoise.storage.CompressedManifestStaticFilesStorage"
        )
    },
}

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# Настройки безопасности для продакшена (HTTPS даёт прокси Coolify).
if not DEBUG:
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
    SECURE_SSL_REDIRECT = env_bool("SECURE_SSL_REDIRECT", "True")
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True
    SECURE_HSTS_SECONDS = 3600
