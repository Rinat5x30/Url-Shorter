import qrcode
import qrcode.image.svg
from django.core.exceptions import PermissionDenied
from django.db import IntegrityError, transaction
from django.db.models import F
from django.http import Http404, HttpRequest, HttpResponse, HttpResponseRedirect
from django.shortcuts import redirect, render
from django.urls import reverse
from django.views.decorators.http import require_POST

from .forms import AliasForm, LinkForm
from .models import Link
from .services import generate_code

# Ключ в сессии: список кодов, которые создал этот браузер. Менять код можно только у своих ссылок.
MY_CODES = "my_codes"


def build_short_url(request: HttpRequest, code: str) -> str:
    """Полный короткий адрес вида https://домен/КОД/ (домен берётся из текущего запроса)."""
    return request.build_absolute_uri(reverse("shortener:redirect", args=[code]))


def result_url(code: str) -> str:
    """Адрес главной с карточкой результата: /?created=КОД."""
    return f"{reverse('shortener:index')}?created={code}"


def render_index(request: HttpRequest, form: LinkForm, code: str | None, alias_form: AliasForm | None = None) -> HttpResponse:
    """Главная страница: форма ссылки и (если код есть в базе) карточка результата."""
    if not (code and Link.objects.filter(code=code).exists()):
        code = None
    # Кнопку «Изменить» видит только тот, кто создал ссылку.
    can_change_code = code in request.session.get(MY_CODES, [])
    # Режим редактирования: нажали «Изменить» (?edit=1) или форма своего кода вернулась с ошибкой.
    editing = can_change_code and (alias_form is not None or request.GET.get("edit") == "1")
    context = {
        "form": form,
        "code": code,
        "short_url": build_short_url(request, code) if code else None,
        # Начало ссылки без кода (https://домен/) — показывается слева от поля в режиме редактирования.
        "short_url_prefix": request.build_absolute_uri(reverse("shortener:index")),
        "can_change_code": can_change_code,
        "editing": editing,
        "alias_form": alias_form or AliasForm(initial={"alias": code}),
    }
    return render(request, "shortener/index.html", context)


def index(request: HttpRequest) -> HttpResponse:
    """Главная: показывает форму, а после создания ссылки — результат."""
    if request.method == "POST":
        form = LinkForm(request.POST)
        if form.is_valid():
            link = form.save(commit=False)
            link.code = generate_code()
            try:
                # atomic нужен, чтобы после ошибки БД транзакция осталась рабочей.
                with transaction.atomic():
                    link.save()
            except IntegrityError:
                # Редкая гонка: код заняли между проверкой и сохранением.
                form.add_error(None, "Код уже занят, попробуйте ещё раз.")
            else:
                # Запоминаем в сессии, что эту ссылку создал этот браузер.
                request.session[MY_CODES] = request.session.get(MY_CODES, []) + [link.code]
                # Post/Redirect/Get: после успешного POST уводим на обычный GET,
                # чтобы обновление страницы (F5) не создало ссылку повторно.
                return redirect(result_url(link.code))
    else:
        form = LinkForm()

    return render_index(request, form, request.GET.get("created"))


@require_POST
def change_code(request: HttpRequest, code: str) -> HttpResponse:
    """Замена случайного кода на свой. Разрешено только создателю ссылки."""
    my_codes = request.session.get(MY_CODES, [])
    if code not in my_codes:
        # Чужую ссылку менять нельзя — иначе любой мог бы «угнать» или сломать её.
        raise PermissionDenied

    # Нажали «Сохранить», ничего не поменяв, — просто выходим из редактирования.
    if request.POST.get("alias") == code:
        return redirect(result_url(code))

    alias_form = AliasForm(request.POST)
    if alias_form.is_valid():
        new_code = alias_form.cleaned_data["alias"]
        try:
            with transaction.atomic():
                updated = Link.objects.filter(code=code).update(code=new_code)
        except IntegrityError:
            # Редкая гонка: новый код заняли между проверкой формы и сохранением.
            alias_form.add_error("alias", "Такой код уже занят.")
        else:
            if not updated:
                raise Http404("Ссылка не найдена")
            request.session[MY_CODES] = [new_code if c == code else c for c in my_codes]
            return redirect(result_url(new_code))

    # Ошибка в своём коде: карточка старой ссылки остаётся в режиме редактирования с текстом ошибки.
    return render_index(request, LinkForm(), code, alias_form)


def redirect_view(request: HttpRequest, code: str) -> HttpResponse:
    """Переход по короткой ссылке: +1 к счётчику и редирект на исходный адрес."""
    link = Link.objects.filter(code=code).first()
    if link is None:
        return render(request, "shortener/not_found.html", {"code": code}, status=404)

    # F("clicks") + 1 — увеличение прямо в SQL (UPDATE ... SET clicks = clicks + 1),
    # поэтому одновременные переходы не перезатрут друг друга.
    Link.objects.filter(pk=link.pk).update(clicks=F("clicks") + 1)
    return HttpResponseRedirect(link.original_url)


def qr_view(request: HttpRequest, code: str) -> HttpResponse:
    """QR-код короткой ссылки в формате SVG (векторная картинка, чёткая при любом размере).

    В QR кодируется именно короткая ссылка, а не исходная — так переходы по QR тоже считаются.
    """
    if not Link.objects.filter(code=code).exists():
        raise Http404("Ссылка не найдена")
    image = qrcode.make(build_short_url(request, code), image_factory=qrcode.image.svg.SvgPathImage)
    return HttpResponse(image.to_string(encoding="unicode"), content_type="image/svg+xml")
