from unittest.mock import patch

from django.test import TestCase
from django.urls import reverse

from .forms import AliasForm, LinkForm
from .models import Link
from .services import ALPHABET, CODE_LENGTH, generate_code


class GenerateCodeTests(TestCase):
    def test_code_has_right_length_and_symbols(self):
        code = generate_code()
        self.assertEqual(len(code), CODE_LENGTH)
        self.assertTrue(all(ch in ALPHABET for ch in code))


class LinkFormTests(TestCase):
    def test_http_and_https_are_allowed(self):
        for url in ["http://example.com", "https://example.com/path?q=1"]:
            self.assertTrue(LinkForm(data={"original_url": url}).is_valid(), url)

    def test_dangerous_and_broken_urls_are_rejected(self):
        for url in [
            "javascript:alert(1)",
            "data:text/html,<script>alert(1)</script>",
            "ftp://example.com/file",
            "not a url",
            "",
        ]:
            self.assertFalse(LinkForm(data={"original_url": url}).is_valid(), url)

    def test_url_without_scheme_gets_https(self):
        form = LinkForm(data={"original_url": "example.com"})
        self.assertTrue(form.is_valid())
        self.assertEqual(form.cleaned_data["original_url"], "https://example.com")



class AliasFormTests(TestCase):
    def test_valid_alias(self):
        self.assertTrue(AliasForm(data={"alias": "my-site"}).is_valid())

    def test_bad_aliases_are_rejected(self):
        Link.objects.create(original_url="https://example.com", code="taken")
        for alias in ["", "ab", "x" * 11, "с-кириллицей", "a b c", "admin", "Static", "taken"]:
            self.assertFalse(AliasForm(data={"alias": alias}).is_valid(), alias)


class IndexViewTests(TestCase):
    def test_get_shows_form(self):
        response = self.client.get(reverse("shortener:index"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "csrfmiddlewaretoken")
        # Комментарии шаблона {# #} однострочные: многострочный попал бы на страницу текстом.
        self.assertNotContains(response, "{#")

    def test_post_creates_link_and_redirects_to_result(self):
        response = self.client.post(reverse("shortener:index"), {"original_url": "https://example.com"})
        link = Link.objects.get()
        self.assertEqual(len(link.code), CODE_LENGTH)
        # Post/Redirect/Get: после POST — редирект, результат показывается на GET.
        self.assertRedirects(response, f"/?created={link.code}")
        self.assertContains(self.client.get(response.url), f"/{link.code}/")

    def test_result_is_not_shown_for_unknown_code(self):
        response = self.client.get("/?created=nope123")
        self.assertNotContains(response, "Ссылка готова")

    def test_same_url_twice_creates_two_links(self):
        for _ in range(2):
            self.client.post(reverse("shortener:index"), {"original_url": "https://example.com"})
        self.assertEqual(Link.objects.count(), 2)

    def test_invalid_url_creates_nothing(self):
        response = self.client.post(reverse("shortener:index"), {"original_url": "javascript:alert(1)"})
        self.assertContains(response, "начинающуюся с http:// или https://", count=1)
        self.assertEqual(Link.objects.count(), 0)

    def test_race_on_generated_code_shows_error_instead_of_crash(self):
        # Имитируем гонку: generate_code вернул код, который уже успели занять.
        Link.objects.create(original_url="https://example.com", code="abc123")
        with patch("shortener.views.generate_code", return_value="abc123"):
            response = self.client.post(reverse("shortener:index"), {"original_url": "https://other.com"})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Код уже занят")
        self.assertEqual(Link.objects.count(), 1)


class RedirectViewTests(TestCase):
    def test_redirects_and_counts_clicks(self):
        link = Link.objects.create(original_url="https://example.com", code="abc123")
        for _ in range(2):
            response = self.client.get(reverse("shortener:redirect", args=["abc123"]))
            self.assertRedirects(response, "https://example.com", fetch_redirect_response=False)
        link.refresh_from_db()
        self.assertEqual(link.clicks, 2)

    def test_path_that_is_not_a_code_returns_404(self):
        # <slug:code> не пропускает точку, поэтому до view и базы такой запрос не доходит.
        self.assertEqual(self.client.get("/favicon.ico").status_code, 404)

    def test_unknown_code_returns_404(self):
        response = self.client.get(reverse("shortener:redirect", args=["nope"]))
        self.assertEqual(response.status_code, 404)
        self.assertContains(response, "Ссылка не найдена", status_code=404)


class QrViewTests(TestCase):
    def test_qr_is_svg_for_existing_link(self):
        Link.objects.create(original_url="https://example.com", code="abc123")
        response = self.client.get(reverse("shortener:qr", args=["abc123"]))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response["Content-Type"], "image/svg+xml")
        self.assertTrue(response.content.startswith(b"<svg"))

    def test_qr_for_unknown_code_returns_404(self):
        response = self.client.get(reverse("shortener:qr", args=["nope123"]))
        self.assertEqual(response.status_code, 404)

    def test_result_page_has_qr_button(self):
        Link.objects.create(original_url="https://example.com", code="abc123")
        response = self.client.get("/?created=abc123")
        self.assertContains(response, "Получить QR-код")
        self.assertContains(response, reverse("shortener:qr", args=["abc123"]))


class ChangeCodeTests(TestCase):
    def create_link(self) -> str:
        """Создаёт ссылку через форму (как пользователь) и возвращает её случайный код."""
        self.client.post(reverse("shortener:index"), {"original_url": "https://example.com"})
        return Link.objects.get().code

    def test_creator_sees_edit_button_instead_of_open(self):
        code = self.create_link()
        response = self.client.get(f"/?created={code}")
        self.assertContains(response, "Изменить")
        self.assertNotContains(response, "Открыть")

    def test_other_visitor_sees_open_not_edit(self):
        code = self.create_link()
        stranger = self.client_class()  # другой браузер — своя, пустая сессия
        response = stranger.get(f"/?created={code}")
        self.assertContains(response, "Ссылка готова")
        self.assertContains(response, "Открыть")
        self.assertNotContains(response, "Изменить")

    def test_code_is_readonly_until_edit(self):
        code = self.create_link()
        self.assertContains(self.client.get(f"/?created={code}"), "readonly")
        # ?edit=1 (так работает «Изменить» без JavaScript) — поле кода редактируемое.
        response = self.client.get(f"/?created={code}&edit=1")
        self.assertContains(response, f'value="{code}"')
        self.assertNotContains(response, "readonly")

    def test_stranger_cannot_open_edit_mode(self):
        code = self.create_link()
        stranger = self.client_class()
        response = stranger.get(f"/?created={code}&edit=1")
        self.assertContains(response, "readonly")
        self.assertNotContains(response, "Сохранить")

    def test_saving_same_code_changes_nothing(self):
        code = self.create_link()
        response = self.client.post(reverse("shortener:change_code", args=[code]), {"alias": code})
        self.assertRedirects(response, f"/?created={code}")
        self.assertEqual(Link.objects.get().code, code)

    def test_creator_can_change_code(self):
        code = self.create_link()
        response = self.client.post(reverse("shortener:change_code", args=[code]), {"alias": "my-site"})
        self.assertRedirects(response, "/?created=my-site")
        self.assertEqual(Link.objects.get().code, "my-site")
        # Старый код больше не работает, новый ведёт на исходную ссылку.
        self.assertEqual(self.client.get(f"/{code}/").status_code, 404)
        self.assertEqual(self.client.get("/my-site/").status_code, 302)
        # После смены создатель по-прежнему может менять код.
        self.assertContains(self.client.get(response.url), "Изменить")

    def test_stranger_cannot_change_code(self):
        code = self.create_link()
        stranger = self.client_class()
        response = stranger.post(reverse("shortener:change_code", args=[code]), {"alias": "hacked"})
        self.assertEqual(response.status_code, 403)
        self.assertEqual(Link.objects.get().code, code)

    def test_taken_alias_shows_error(self):
        code = self.create_link()
        Link.objects.create(original_url="https://other.com", code="taken")
        response = self.client.post(reverse("shortener:change_code", args=[code]), {"alias": "taken"})
        self.assertContains(response, "Такой код уже занят.")
        self.assertTrue(Link.objects.filter(code=code).exists())

    def test_race_on_alias_shows_error_instead_of_crash(self):
        # Имитируем гонку: форма не заметила, что код занят, и сохранение упирается в unique.
        code = self.create_link()
        Link.objects.create(original_url="https://other.com", code="taken")
        with patch.object(AliasForm, "clean_alias", lambda form: form.cleaned_data["alias"]):
            response = self.client.post(reverse("shortener:change_code", args=[code]), {"alias": "taken"})
        self.assertContains(response, "Такой код уже занят.")
        self.assertTrue(Link.objects.filter(code=code).exists())

    def test_get_is_not_allowed(self):
        code = self.create_link()
        self.assertEqual(self.client.get(reverse("shortener:change_code", args=[code])).status_code, 405)
