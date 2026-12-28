"""Home and account pages of the redesign (mog/base_ui.html)."""

import re
from unittest.mock import patch

from django.contrib.auth.models import User
from django.contrib.auth.tokens import default_token_generator
from django.core.cache import cache
from django.test import override_settings
from django.urls import reverse
from django.utils.encoding import force_bytes
from django.utils.http import urlsafe_base64_encode

from api.models import Post
from . import FixturedTestCase

TURNSTILE = "https://challenges.cloudflare.com/"


class HomeAndAuthPagesTestCase(FixturedTestCase):
    def setUp(self):
        super().setUp()
        self.user = self.newUser("student", is_active=True)

    def assertRedesigned(self, response, status=200):
        self.assertContains(response, "mog/css/ui.css", status_code=status)
        assets = re.findall(
            r'<(?:script|link|img)[^>]*(?:src|href)="(https?:[^"]+)"',
            response.content.decode(),
        )
        self.assertEqual([a for a in assets if not a.startswith(TURNSTILE)], [])

    def add_posts(self, amount):
        for i in range(amount):
            Post.objects.create(
                name="Post %d" % i,
                body="<p>Body</p>",
                user=self.user,
                show_in_main_page=True,
            )

    def test_home_without_posts(self):
        Post.objects.all().delete()
        response = self.client.get("/")
        self.assertRedesigned(response)
        self.assertContains(response, 'class="empty"')
        self.assertNotContains(response, 'class="pager"')

    def test_home_pages(self):
        Post.objects.all().delete()
        self.add_posts(5)
        self.assertNotContains(self.client.get("/"), 'class="pager"')
        self.add_posts(1)
        self.assertContains(self.client.get("/"), "?page=2")
        self.assertEqual(len(self.client.get("/?page=2").context["posts"]), 1)

    def test_home_keeps_code_lines(self):
        code = "<pre>for i in x:\n    print(i)</pre>"
        Post.objects.create(
            name="Code", body=code, user=self.user, show_in_main_page=True
        )
        self.assertContains(self.client.get("/"), code)

    def test_login_shows_errors_and_keeps_next(self):
        target = reverse("mog:problems")
        response = self.client.get("/login/", {"next": target})
        self.assertRedesigned(response)
        hidden = '<input type="hidden" name="next" value="%s">' % target
        self.assertContains(response, hidden, html=True)
        self.assertContains(response, "/social/login/github/?next=" + target)

        data = {"username": "student", "password": "wrong", "next": target}
        response = self.client.post("/login/", data)
        self.assertContains(response, "errorlist nonfield")
        self.assertContains(response, hidden, html=True)

        self.user.set_password("right")
        self.user.save()
        response = self.client.post("/login/", {**data, "password": "right"})
        self.assertRedirects(response, target)

    def test_account_pages(self):
        for name in [
            "auth_password_reset",
            "auth_password_reset_done",
            "auth_password_reset_complete",
            "registration_register",
            "django_registration_complete",
            "django_registration_disallowed",
            "django_registration_activation_complete",
            "django_registration_activate",
        ]:
            with self.subTest(name):
                self.assertRedesigned(self.client.get(reverse(name)))
        self.client.force_login(self.user)
        for name in ["auth_password_change", "auth_password_change_done"]:
            with self.subTest(name):
                self.assertRedesigned(self.client.get(reverse(name)))

    def test_registration_shows_field_errors(self):
        response = self.client.post(reverse("registration_register"), {})
        self.assertRedesigned(response)
        self.assertContains(response, 'id="id_email_error"')
        self.assertFalse(User.objects.filter(username="").exists())

    def test_password_reset_link(self):
        uid = urlsafe_base64_encode(force_bytes(self.user.pk))
        token = default_token_generator.make_token(self.user)
        url = reverse("auth_password_reset_confirm", args=(uid, token))
        response = self.client.get(url, follow=True)
        self.assertRedesigned(response)
        password = {"new_password1": "k3y-of-tests", "new_password2": "k3y-of-tests"}
        response = self.client.post(response.request["PATH_INFO"], password)
        self.assertRedirects(response, reverse("auth_password_reset_complete"))
        # El enlace ya usado explica qué hacer.
        self.assertContains(
            self.client.get(url), 'href="%s"' % reverse("auth_password_reset")
        )

    @override_settings(OPEN_REGISTRATION=True)
    @patch("mog.registration.ACCOUNTS_PER_IP", 1)
    def test_open_registration_logs_in_and_limits_by_ip(self):
        cache.clear()
        url = reverse("registration_register")
        page = self.client.get(url)
        self.assertNotContains(page, "cf-turnstile")
        self.assertNotContains(page, "/social/login/")

        def sign_up(name, ip):
            self.client.logout()
            password = "k3y-of-tests"
            data = {"username": name, "email": name + "@upr.edu.cu"}
            data.update(password1=password, password2=password)
            return self.client.post(url, data, HTTP_X_FORWARDED_FOR="9.9.9.9, " + ip)

        self.assertRedirects(sign_up("one", "1.1.1.1"), "/")
        user = User.objects.get(username="one")
        self.assertEqual(self.client.session["_auth_user_id"], str(user.pk))
        self.assertContains(sign_up("two", "1.1.1.1"), "errorlist nonfield")
        self.assertFalse(User.objects.filter(username="two").exists())
        self.assertRedirects(sign_up("three", "2.2.2.2"), "/")
