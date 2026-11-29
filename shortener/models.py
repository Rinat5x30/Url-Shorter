from django.db import models


class Link(models.Model):
    """Одна короткая ссылка: код -> исходный адрес."""

    original_url = models.URLField("Исходная ссылка", max_length=2048)
    # unique=True — база сама не даст сохранить два одинаковых кода (и создаёт индекс для быстрого поиска).
    code = models.CharField("Короткий код", max_length=10, unique=True)
    clicks = models.PositiveIntegerField("Переходы", default=0)
    created_at = models.DateTimeField("Создана", auto_now_add=True)

    class Meta:
        verbose_name = "Ссылка"
        verbose_name_plural = "Ссылки"
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"{self.code} -> {self.original_url}"
