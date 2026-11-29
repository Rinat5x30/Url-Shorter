from django.db import IntegrityError, transaction
from django.db.models import F
from django.http import HttpRequest, HttpResponse, HttpResponseRedirect
from django.shortcuts import redirect, render
from django.urls import reverse

from .forms import LinkForm
from .models import Link
from .services import generate_code


def index(request: HttpRequest) -> HttpResponse:
    """Главная: показывает форму, а после создания ссылки — результат."""
    if request.method == "POST":
        form = LinkForm(request.POST)
        if form.is_valid():
            link = form.save(commit=False)
            alias = form.cleaned_data["alias"]
            link.code = alias or generate_code()
            try:
                # atomic нужен, чтобы после ошибки БД транзакция осталась рабочей.
                with transaction.atomic():
                    link.save()
            except IntegrityError:
                # Редкая гонка: код заняли между проверкой и сохранением.
                form.add_error("alias" if alias else None, "Код уже занят, попробуйте ещё раз.")
            else:
                # Post/Redirect/Get: после успешного POST уводим на обычный GET,
                # чтобы обновление страницы (F5) не создало ссылку повторно.
                return redirect(f"{reverse('shortener:index')}?created={link.code}")
    else:
        form = LinkForm()

    # Показываем результат, только если ссылка с таким кодом действительно есть.
    short_url = None
    created = request.GET.get("created")
    if created and Link.objects.filter(code=created).exists():
        short_url = request.build_absolute_uri(reverse("shortener:redirect", args=[created]))

    return render(request, "shortener/index.html", {"form": form, "short_url": short_url})


def redirect_view(request: HttpRequest, code: str) -> HttpResponse:
    """Переход по короткой ссылке: +1 к счётчику и редирект на исходный адрес."""
    link = Link.objects.filter(code=code).first()
    if link is None:
        return render(request, "shortener/not_found.html", {"code": code}, status=404)

    # F("clicks") + 1 — увеличение прямо в SQL (UPDATE ... SET clicks = clicks + 1),
    # поэтому одновременные переходы не перезатрут друг друга.
    Link.objects.filter(pk=link.pk).update(clicks=F("clicks") + 1)
    return HttpResponseRedirect(link.original_url)
