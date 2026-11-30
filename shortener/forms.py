from django import forms
from django.core.validators import RegexValidator, URLValidator

from .models import Link

RESERVED_CODES = {"admin", "static"}


class HttpURLField(forms.URLField):
    default_validators = [URLValidator(schemes=["http", "https"])]
    default_error_messages = {"invalid": "Введите корректную ссылку, начинающуюся с http:// или https://."}


class LinkForm(forms.ModelForm):
    original_url = HttpURLField(
        label="Длинная ссылка",
        max_length=2048,
        assume_scheme="https",
        widget=forms.URLInput(attrs={"placeholder": "https://example.com/длинная/ссылка", "autofocus": True}),
    )

    class Meta:
        model = Link
        fields = ["original_url"]


class AliasForm(forms.Form):
    alias = forms.CharField(
        label="Свой код",
        min_length=3,
        max_length=10,
        help_text="От 3 до 10 символов: латинские буквы, цифры и дефис.",
        validators=[RegexValidator(r"^[a-zA-Z0-9-]+$", "Только латинские буквы, цифры и дефис.")],
    )

    def clean_alias(self) -> str:
        alias = self.cleaned_data["alias"]
        if alias.lower() in RESERVED_CODES:
            raise forms.ValidationError("Этот код зарезервирован.")
        if Link.objects.filter(code=alias).exists():
            raise forms.ValidationError("Такой код уже занят.")
        return alias
