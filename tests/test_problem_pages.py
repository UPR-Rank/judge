"""Problem list and problem page of the redesign (mog/base_ui.html)."""

import re
from unittest import mock

from django.urls import reverse
from django.utils import timezone

from api.models import Compiler, Result, Submission, Tag
from . import FixturedTestCase


class ProblemPagesTestCase(FixturedTestCase):
    def setUp(self):
        super().setUp()
        self.accepted = Result.objects.get(name__iexact="accepted")
        self.wrong = Result.objects.get(name__iexact="wrong answer")
        self.user = self.newUser("student", is_active=True)
        self.easy = self.newProblem("Easy one", self.past_contest, 11, points=10)
        self.hard = self.newProblem("Hard one", self.past_contest, 12, points=50)
        self.fresh = self.newProblem("Fresh one", self.past_contest, 13, points=20)
        self.submit_as(self.user, self.easy, self.wrong)
        self.submit_as(self.user, self.easy, self.accepted)
        self.submit_as(self.user, self.hard, self.wrong)

    def submit_as(self, user, problem, result, **kwargs):
        return Submission.objects.create(
            user=user,
            problem=problem,
            result=result,
            compiler=self.py2,
            date=timezone.now(),
            source="x",
            **kwargs
        )

    def listed(self, **params):
        response = self.client.get(reverse("mog:problems"), {"q": "one", **params})
        self.assertEqual(response.status_code, 200)
        return response.context["problem_list"]

    def page(self, problem):
        return reverse("mog:problem", args=(problem.id, problem.slug))

    def test_status_and_acceptance(self):
        self.login(self.user)
        rows = {p.title: p for p in self.listed()}
        self.assertEqual(rows["Easy one"].user_status, "solved")
        self.assertEqual(rows["Hard one"].user_status, "attempted")
        self.assertIsNone(rows["Fresh one"].user_status)
        self.assertEqual(rows["Easy one"].acceptance, 50)
        self.assertEqual(rows["Hard one"].acceptance, 0)
        self.assertIsNone(rows["Fresh one"].acceptance)

    def test_filters_and_sort(self):
        self.login(self.user)
        self.assertEqual([p.title for p in self.listed(status="solved")], ["Easy one"])
        self.assertEqual(
            [p.title for p in self.listed(status="attempted")], ["Hard one"]
        )
        self.assertEqual([p.title for p in self.listed(status="todo")], ["Fresh one"])
        self.assertEqual(
            [p.points for p in self.listed(sort="points", mode="desc")], [50, 20, 10]
        )
        tag = Tag.objects.create(name="graphs & trees")
        self.fresh.tags.add(tag)
        self.assertEqual([p.title for p in self.listed(tag=tag.name)], ["Fresh one"])

    def test_death_time_result_stays_secret(self):
        self.submit_as(self.user, self.fresh, self.accepted, status="death")
        self.login(self.user)
        self.assertEqual(self.listed(status="solved"), [self.easy])
        rows = {p.title: p for p in self.listed()}
        self.assertEqual(rows["Fresh one"].user_status, "attempted")
        self.assertIsNone(rows["Fresh one"].acceptance)
        response = self.client.get(self.page(self.fresh))
        self.assertNotContains(response, "verdict-ac")
        self.assertContains(response, "verdict-secret")

    def test_no_third_party_requests(self):
        self.login(self.user)
        for url in [reverse("mog:problems"), self.page(self.easy)]:
            html = self.client.get(url).content.decode()
            loaded = re.findall(r'(?:src|<link[^>]*href)="([^"]+)"', html)
            self.assertTrue(loaded)
            self.assertEqual([u for u in loaded if "//" in u], [])

    def test_visibility_and_roles(self):
        coming = self.newProblem("Coming one", self.coming_contest, 1)
        self.assertEqual(self.client.get(self.page(coming)).status_code, 404)
        self.assertNotIn(coming, self.listed())

        edit = reverse("mog:problem_edit", args=(self.easy.id,))
        self.login(self.user)
        self.assertNotContains(self.client.get(self.page(self.easy)), edit)
        self.login(self.newAdmin("boss", is_active=True))
        self.assertIn(coming, self.listed())
        response = self.client.get(self.page(self.easy))
        self.assertContains(response, edit)
        self.assertContains(response, 'id="remove-problem"')

    def test_submit_needs_login(self):
        url = reverse("mog:submit", args=(self.easy.id,))
        self.assertRedirects(self.client.get(url), "/login/?next=" + url)
        response = self.client.get(self.page(self.easy))
        self.assertNotContains(response, 'form="submit-form"')

    def test_submit_returns_to_the_problem(self):
        self.login(self.user)
        url = reverse("mog:submit", args=(self.easy.id,))
        self.assertContains(self.client.get(url), 'id="submit-form"')
        compiler = Compiler.objects.filter(active=True).first()
        with mock.patch("mog.views.submission.enqueue_grading") as enqueue:
            response = self.client.post(
                url,
                {"problem": self.easy.id, "compiler": compiler.id, "source": "code"},
            )
        self.assertEqual(response.url, self.page(self.easy) + "#submissions")
        submission = Submission.objects.latest("pk")
        self.assertEqual(submission.source, "code")
        enqueue.assert_called_once_with(submission.id)
        self.assertContains(self.client.get(self.page(self.easy)), "data-pending")

    def test_blocked_submissions(self):
        self.login(self.user)
        with mock.patch("mog.gating.public_actions_blocked", return_value=True):
            response = self.client.get(self.page(self.easy))
        self.assertNotContains(response, 'form="submit-form"')
