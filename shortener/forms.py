from django import forms
from django.core.validators import RegexValidator, URLValidator

from .models import Link

# Слова, которые заняты маршрутами сайта и не могут быть кодом ссылки.
RESERVED_CODES = {"admin", "static"}


class HttpURLField(forms.URLField):
    """URLField, который разрешает ТОЛЬКО http и https.

    Обычный URLField пропускает ещё ftp/ftps. Заменяем его стандартный валидатор своим
    (а не добавляем второй — иначе ошибка выводилась бы дважды).
    javascript:, data: и прочий мусор отсекаются этим же валидатором.
    """

    default_validators = [URLValidator(schemes=["http", "https"])]
    default_error_messages = {"invalid": "Введите корректную ссылку, начинающуюся с http:// или https://."}


class LinkForm(forms.ModelForm):
    original_url = HttpURLField(
        label="Длинная ссылка",
        max_length=2048,
        assume_scheme="https",  # "example.com" превратится в "https://example.com"
        widget=forms.URLInput(attrs={"placeholder": "https://example.com/длинная/ссылка", "autofocus": True}),
    )
    alias = forms.CharField(
        label="Свой код (необязательно)",
        required=False,
        min_length=3,
        max_length=10,  # Django сам добавит maxlength в HTML и проверит длину на сервере
        help_text="От 3 до 10 символов: латинские буквы, цифры и дефис.",
        widget=forms.TextInput(attrs={"placeholder": "my-site"}),
        validators=[RegexValidator(r"^[a-zA-Z0-9-]+$", "Только латинские буквы, цифры и дефис.")],
    )

    class Meta:
        model = Link
        fields = ["original_url"]

    def clean_alias(self) -> str:
        alias = self.cleaned_data["alias"]
        if not alias:
            return ""
        if alias.lower() in RESERVED_CODES:
            raise forms.ValidationError("Этот код зарезервирован.")
        if Link.objects.filter(code=alias).exists():
            raise forms.ValidationError("Такой код уже занят.")
        return alias
