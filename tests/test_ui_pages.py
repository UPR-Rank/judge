"""Pages migrated to mog/base_ui.html: roles, frozen results and form markup."""

import re
from datetime import timedelta
from pathlib import Path

from django.conf import settings
from django.contrib.auth.models import User
from django.core.cache import cache
from django.core.files.uploadedfile import SimpleUploadedFile
from django.template.loader import render_to_string
from django.urls import reverse
from django.utils import timezone

from api.models import (
    Checker,
    Clarification,
    ContestPermission,
    Result,
    UserProfile,
)
from . import FixturedTestCase


class UiPagesTestCase(FixturedTestCase):
    def setUp(self):
        super().setUp()
        self.admin = self.newAdmin("boss", is_active=True)
        self.student = self.newUser("student", is_active=True)
        self.rival = self.newUser("rival", is_active=True)
        now = timezone.now()
        self.contest = self.newContest(
            start_date=now - timedelta(hours=4),
            end_date=now + timedelta(minutes=30),
            frozen_time=60,
            name="Running",
        )
        self.problem = self.newProblem("Frozen problem", self.contest, 1)
        accepted, _ = Result.objects.get_or_create(name="Accepted")
        self.frozen = self.newSubmission(
            self.newContestInstance(self.contest, self.rival),
            self.rival,
            minutes=230,
            problem=self.problem,
            result=accepted,
            status="frozen",
        )

    def test_every_template_uses_the_new_base(self):
        for path in Path(settings.BASE_DIR, "mog/templates").rglob("*.html"):
            self.assertNotIn("mog/base.html", path.read_text(), path)

    def test_frozen_result_stays_secret(self):
        self.login(self.student)
        for url in (
            reverse("mog:submissions"),
            reverse("mog:contest_submissions", args=(self.contest.id,)),
        ):
            response = self.client.get(url)
            self.assertContains(response, "Hidden result")
            self.assertNotContains(response, "verdict-ac")
        standing = reverse("mog:contest_standing", args=(self.contest.id,))
        self.assertContains(self.client.get(standing), 'class="cell r-pending"')
        # The profile lists solved problems, but not the ones still frozen.
        profile = reverse("mog:user", args=(self.rival.id,))
        self.assertNotContains(self.client.get(profile), "Frozen problem")
        self.frozen.status = "normal"
        self.frozen.save()
        self.assertContains(self.client.get(profile), "Frozen problem")

    def test_manage_menu_by_role(self):
        url = reverse("mog:contest_problems", args=(self.contest.id,))
        registration = reverse("mog:contest_registration", args=(self.contest.id,))
        remove = 'data-dialog="remove-contest"'
        self.login(self.student)
        response = self.client.get(url)
        self.assertNotContains(response, registration)
        self.assertNotContains(response, remove)
        ContestPermission.objects.create(
            contest=self.contest, user=self.student, role="judge", granted=True
        )
        self.assertNotContains(self.client.get(url), registration)
        self.login(self.admin)
        response = self.client.get(url)
        self.assertContains(response, registration)
        self.assertContains(response, remove)

    def test_contest_form_keeps_native_dates(self):
        self.login(self.admin)
        url = reverse("mog:contest_edit", args=(self.contest.id,))
        html = self.client.get(url).content.decode()
        start = re.search(r'name="start_date" value="([^"]+)"', html)[1]
        data = {
            "name": "Renamed",
            "code": "X1",
            "start_date": start,
            "end_date": re.search(r'name="end_date" value="([^"]+)"', html)[1],
            "frozen_time": 60,
            "death_time": 0,
        }
        self.assertEqual(self.client.post(url, data).status_code, 302)
        before = self.contest.start_date
        self.contest.refresh_from_db()
        self.assertEqual(self.contest.name, "Renamed")
        self.assertEqual(self.contest.start_date, before.replace(microsecond=0))

    def test_checker_can_be_uploaded_as_a_file(self):
        self.login(self.admin)
        url = reverse("mog:create_checker")
        self.assertContains(self.client.get(url), 'enctype="multipart/form-data"')
        self.client.post(
            url,
            {
                "name": "from-file",
                "description": "d",
                "backend": "testlib4j.jar",
                "file": SimpleUploadedFile("c.java", b"class C {}"),
            },
        )
        self.assertEqual(Checker.objects.get(name="from-file").source, "class C {}")

    def test_clarification_forms_do_not_repeat_ids(self):
        for question in ("one", "two"):
            Clarification.objects.create(
                contest=self.contest, sender=self.student, question=question
            )
        self.login(self.admin)
        url = reverse("mog:contest_clarifications", args=(self.contest.id,))
        ids = re.findall(
            r'<\w+[^>]* id="([^"]+)"', self.client.get(url).content.decode()
        )
        self.assertIn("id_question", ids)
        self.assertEqual(len(ids), len(set(ids)))

    def test_avatar_photo_keeps_its_size(self):
        user = User(pk=7, username="ana")
        user.profile = UserProfile(user=user, avatar="user/avatar/ana.jpg")
        html = render_to_string("mog/user/_avatar.html", {"u": user, "size": 30})
        self.assertIn("<img", html)
        self.assertIn("--size: 30px", html)

    def test_administrators_are_not_ranked(self):
        cache.clear()
        for url in [reverse("mog:users"), reverse("mog:users") + "?q=boss"]:
            context = self.client.get(url).context
            for key in ["profiles", "top_rated_profiles"]:
                names = [profile.user.username for profile in context[key]]
                self.assertNotIn("boss", names)
        self.assertIn("student", names)
