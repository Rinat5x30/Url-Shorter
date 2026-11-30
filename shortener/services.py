import secrets
import string

from .models import Link

ALPHABET = string.ascii_letters + string.digits
CODE_LENGTH = 6


def generate_code() -> str:
    for _ in range(5):
        code = "".join(secrets.choice(ALPHABET) for _ in range(CODE_LENGTH))
        if not Link.objects.filter(code=code).exists():
            return code
    raise RuntimeError("Не удалось подобрать свободный код")
