from unittest.mock import patch

from django.test import TestCase
from django.urls import reverse

from .forms import LinkForm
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

    def test_valid_alias(self):
        form = LinkForm(data={"original_url": "https://example.com", "alias": "my-site"})
        self.assertTrue(form.is_valid())

    def test_bad_aliases_are_rejected(self):
        Link.objects.create(original_url="https://example.com", code="taken")
        for alias in ["ab", "x" * 11, "с-кириллицей", "a b c", "admin", "Static", "taken"]:
            form = LinkForm(data={"original_url": "https://example.com", "alias": alias})
            self.assertFalse(form.is_valid(), alias)


class IndexViewTests(TestCase):
    def test_get_shows_form(self):
        response = self.client.get(reverse("shortener:index"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "csrfmiddlewaretoken")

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

    def test_post_with_alias_uses_it(self):
        self.client.post(reverse("shortener:index"), {"original_url": "https://example.com", "alias": "my-site"})
        self.assertTrue(Link.objects.filter(code="my-site").exists())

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
