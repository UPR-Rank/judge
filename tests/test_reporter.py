"""The feedback reporter in base.html is plain Django + native JS (no React/CDN)."""

from django.urls import reverse

from . import FixturedTestCase


class ReporterTestCase(FixturedTestCase):
    def test_authenticated_sees_reporter(self):
        self.login(self.newUser("reporter", is_active=True))
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, '<dialog id="reporter"')
        self.assertContains(response, 'action="%s"' % reverse("mog:feedback_create"))
        self.assertContains(response, 'name="csrfmiddlewaretoken"')
        self.assertContains(response, "mog/js/reporter.js")
        self.assertNotContains(response, "unpkg.com")

    def test_anonymous_does_not_see_reporter(self):
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, 'id="reporter"')
        self.assertNotContains(response, "mog/js/reporter.js")
        self.assertNotContains(response, "unpkg.com")
