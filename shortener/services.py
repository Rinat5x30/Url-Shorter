import secrets
import string

from .models import Link

ALPHABET = string.ascii_letters + string.digits  # 62 символа
CODE_LENGTH = 6  # 62^6 ≈ 56 млрд вариантов


def generate_code() -> str:
    """Возвращает случайный ещё не занятый код.

    secrets — криптостойкий генератор, поэтому коды нельзя угадать по порядку.
    Совпадение почти невероятно, но на всякий случай пробуем несколько раз.
    """
    for _ in range(5):
        code = "".join(secrets.choice(ALPHABET) for _ in range(CODE_LENGTH))
        if not Link.objects.filter(code=code).exists():
            return code
    raise RuntimeError("Не удалось подобрать свободный код")
