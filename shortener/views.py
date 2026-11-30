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

MY_CODES = "my_codes"


def build_short_url(request: HttpRequest, code: str) -> str:
    return request.build_absolute_uri(reverse("shortener:redirect", args=[code]))


def result_url(code: str) -> str:
    return f"{reverse('shortener:index')}?created={code}"


def render_index(request: HttpRequest, form: LinkForm, code: str | None, alias_form: AliasForm | None = None) -> HttpResponse:
    if not (code and Link.objects.filter(code=code).exists()):
        code = None
    can_change_code = code in request.session.get(MY_CODES, [])
    editing = can_change_code and (alias_form is not None or request.GET.get("edit") == "1")
    context = {
        "form": form,
        "code": code,
        "short_url": build_short_url(request, code) if code else None,
        "short_url_prefix": request.build_absolute_uri(reverse("shortener:index")),
        "can_change_code": can_change_code,
        "editing": editing,
        "alias_form": alias_form or AliasForm(initial={"alias": code}),
    }
    return render(request, "shortener/index.html", context)


def index(request: HttpRequest) -> HttpResponse:
    if request.method == "POST":
        form = LinkForm(request.POST)
        if form.is_valid():
            link = form.save(commit=False)
            link.code = generate_code()
            try:
                with transaction.atomic():
                    link.save()
            except IntegrityError:
                form.add_error(None, "Код уже занят, попробуйте ещё раз.")
            else:
                request.session[MY_CODES] = request.session.get(MY_CODES, []) + [link.code]
                return redirect(result_url(link.code))
    else:
        form = LinkForm()

    return render_index(request, form, request.GET.get("created"))


@require_POST
def change_code(request: HttpRequest, code: str) -> HttpResponse:
    my_codes = request.session.get(MY_CODES, [])
    if code not in my_codes:
        raise PermissionDenied

    if request.POST.get("alias") == code:
        return redirect(result_url(code))

    alias_form = AliasForm(request.POST)
    if alias_form.is_valid():
        new_code = alias_form.cleaned_data["alias"]
        try:
            with transaction.atomic():
                updated = Link.objects.filter(code=code).update(code=new_code)
        except IntegrityError:
            alias_form.add_error("alias", "Такой код уже занят.")
        else:
            if not updated:
                raise Http404("Ссылка не найдена")
            request.session[MY_CODES] = [new_code if c == code else c for c in my_codes]
            return redirect(result_url(new_code))

    return render_index(request, LinkForm(), code, alias_form)


def redirect_view(request: HttpRequest, code: str) -> HttpResponse:
    link = Link.objects.filter(code=code).first()
    if link is None:
        return render(request, "shortener/not_found.html", {"code": code}, status=404)

    Link.objects.filter(pk=link.pk).update(clicks=F("clicks") + 1)
    return HttpResponseRedirect(link.original_url)


def qr_view(request: HttpRequest, code: str) -> HttpResponse:
    if not Link.objects.filter(code=code).exists():
        raise Http404("Ссылка не найдена")
    image = qrcode.make(build_short_url(request, code), image_factory=qrcode.image.svg.SvgPathImage)
    return HttpResponse(image.to_string(encoding="unicode"), content_type="image/svg+xml")
