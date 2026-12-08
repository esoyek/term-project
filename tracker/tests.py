from datetime import date

from django.contrib.auth import get_user_model
from django.test import SimpleTestCase
from django.test import TestCase as DjangoTestCase
from django.urls import reverse

from .models import (Epic, Project, ProjectMembership, Requirement, Sprint, TestCase, TestRun, TestStep,
                     TestStepResult)
from .status import derive_requirement_status, derive_run_status


class RunStatusRuleTests(SimpleTestCase):
    """Slayt 6: bir adımın sonucundan testin durumuna."""

    def test_any_step_failed_means_test_failed(self):
        self.assertEqual(derive_run_status([1, 2, 3], {1: "passed", 2: "failed"}), "failed")

    def test_all_steps_passed_means_test_passed(self):
        self.assertEqual(derive_run_status([1, 2], {1: "passed", 2: "passed"}), "passed")

    def test_missing_step_result_means_not_run(self):
        self.assertEqual(derive_run_status([1, 2], {1: "passed"}), "not_run")

    def test_no_steps_means_not_run(self):
        self.assertEqual(derive_run_status([], {}), "not_run")


class RequirementStatusRuleTests(SimpleTestCase):
    """Slayt 6: testlerin durumundan gereksinimin durumuna."""

    def test_all_tests_passed_verified(self):
        self.assertEqual(derive_requirement_status(["passed", "passed"]), "verified")

    def test_any_test_failed_failed(self):
        self.assertEqual(derive_requirement_status(["passed", "failed", "not_run"]), "failed")

    def test_some_tests_not_run_waiting(self):
        self.assertEqual(derive_requirement_status(["passed", "not_run"]), "waiting")

    def test_no_tests_waiting(self):
        self.assertEqual(derive_requirement_status([]), "waiting")


class BaseSetup(DjangoTestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user("pm", password="pw-test-123")
        self.client.force_login(self.user)
        self.project = Project.objects.create(name="Demo", description="d")
        ProjectMembership.objects.create(project=self.project, user=self.user, role="pm")
        self.epic = Epic.objects.create(project=self.project, name="Login")
        self.req = Requirement.objects.create(epic=self.epic, title="Kullanıcı giriş yapabilmeli")
        self.sprint = Sprint.objects.create(project=self.project, name="S1",
                                            start_date=date(2026, 1, 1), end_date=date(2026, 1, 14))
        self.tc = TestCase.objects.create(requirement=self.req, title="Geçerli giriş")
        self.s1 = TestStep.objects.create(testcase=self.tc, order=1, description="Aç", expected_result="Açılır")
        self.s2 = TestStep.objects.create(testcase=self.tc, order=2, description="Gir", expected_result="Girer")
        self.run = TestRun.objects.create(testcase=self.tc, sprint=self.sprint)

    def result(self, step, status, run=None):
        TestStepResult.objects.create(testrun=run or self.run, teststep=step, status=status)


class TestRunStatusTests(BaseSetup):
    def test_all_steps_passed(self):
        self.result(self.s1, "passed")
        self.result(self.s2, "passed")
        self.assertEqual(self.run.refresh_status(), "passed")

    def test_any_step_failed(self):
        self.result(self.s1, "passed")
        self.result(self.s2, "failed")
        self.assertEqual(self.run.refresh_status(), "failed")

    def test_missing_step_result(self):
        self.result(self.s1, "passed")
        self.assertEqual(self.run.refresh_status(), "not_run")

    def test_no_results(self):
        self.assertEqual(self.run.refresh_status(), "not_run")


class RequirementStatusTests(BaseSetup):
    def test_all_tests_passed_verified(self):
        self.result(self.s1, "passed")
        self.result(self.s2, "passed")
        self.run.refresh_status()
        self.req.refresh_from_db()
        self.assertEqual(self.req.status, "verified")

    def test_any_test_failed(self):
        tc2 = TestCase.objects.create(requirement=self.req, title="Hatalı giriş")
        st = TestStep.objects.create(testcase=tc2, order=1, description="x")
        run2 = TestRun.objects.create(testcase=tc2, sprint=self.sprint)
        self.result(self.s1, "passed")
        self.result(self.s2, "passed")
        self.run.refresh_status()
        self.result(st, "failed", run=run2)
        run2.refresh_status()
        self.req.refresh_from_db()
        self.assertEqual(self.req.status, "failed")

    def test_no_runs_waiting(self):
        self.run.delete()
        self.assertEqual(self.req.refresh_status(), "waiting")


class ProjectModelTests(DjangoTestCase):
    def test_create_project(self):
        p = Project.objects.create(name="Yeni")
        self.assertEqual(p.status, "active")
        self.assertEqual(str(p), "Yeni")


class TestCaseCopyTests(BaseSetup):
    def test_copy(self):
        new_tc = self.tc.copy()
        self.assertNotEqual(new_tc.pk, self.tc.pk)
        self.assertEqual(new_tc.requirement, self.req)
        self.assertEqual(new_tc.steps.count(), 2)
        self.assertEqual(list(new_tc.steps.values_list("order", flat=True)), [1, 2])

    def test_copy_view(self):
        resp = self.client.post(reverse("testcase_copy", args=[self.tc.pk]))
        self.assertEqual(resp.status_code, 302)
        self.assertEqual(TestCase.objects.count(), 2)


class ViewTests(BaseSetup):
    def test_health(self):
        self.assertJSONEqual(self.client.get("/health/").content, {"status": "ok"})

    def test_pages_render(self):
        urls = [reverse("project_list"), reverse("project_detail", args=[self.project.pk]),
                reverse("epic_detail", args=[self.epic.pk]), reverse("requirement_detail", args=[self.req.pk]),
                reverse("testcase_detail", args=[self.tc.pk]), reverse("sprint_detail", args=[self.sprint.pk]),
                reverse("sprint_board", args=[self.sprint.pk]),
                reverse("testrun_execute", args=[self.sprint.pk, self.tc.pk]),
                reverse("project_create"), reverse("step_add", args=[self.tc.pk]),
                reverse("project_requirements", args=[self.project.pk]),
                reverse("testrun_detail", args=[self.run.pk]),
                reverse("sprint_board", args=[self.sprint.pk]) + "?partial=1"]
        for url in urls:
            self.assertEqual(self.client.get(url).status_code, 200, url)

    def test_execute_post(self):
        url = reverse("testrun_execute", args=[self.sprint.pk, self.tc.pk])
        self.client.post(url, {
            f"step_{self.s1.pk}": "passed",
            f"step_{self.s2.pk}": "passed",
        })

        latest_run = self.tc.runs.order_by("-id").first()
        self.req.refresh_from_db()

        self.assertNotEqual(latest_run.pk, self.run.pk)
        self.assertEqual(latest_run.status, "passed")
        self.assertEqual(self.req.status, "verified")

    def test_execution_history(self):
        url = reverse("testrun_execute", args=[self.sprint.pk, self.tc.pk])

        # Sayfayı açmak yeni bir çalıştırma oluşturmamalı.
        count_before = self.tc.runs.count()
        self.client.get(url)
        self.assertEqual(self.tc.runs.count(), count_before)

        self.client.post(url, {
            f"step_{self.s1.pk}": "passed",
            f"step_{self.s2.pk}": "passed",
        })
        self.client.post(url, {
            f"step_{self.s1.pk}": "failed",
            f"step_{self.s2.pk}": "passed",
        })

        runs = list(self.tc.runs.order_by("-id"))
        self.assertEqual(len(runs), count_before + 2)
        self.assertEqual(runs[0].status, "failed")
        self.assertEqual(runs[1].status, "passed")

        self.req.refresh_from_db()
        self.assertEqual(self.req.status, "failed")

        self.sprint.requirements.add(self.req)
        board = self.client.get(reverse("sprint_board", args=[self.sprint.pk]))
        self.assertEqual(board.context["board"][0]["items"][0]["status"], "failed")


class FeatureTests(BaseSetup):
    def test_health_ignores_allowed_hosts(self):
        # Kubernetes probu Host olarak pod IP'si gönderir.
        resp = self.client.get("/health/", HTTP_HOST="10.1.2.3")
        self.assertEqual(resp.status_code, 200)

    def test_vibehub_probe_paths(self):
        for path in ("/healthz", "/readyz"):
            resp = self.client.get(path, HTTP_HOST="10.1.2.3")
            self.assertEqual(resp.status_code, 200, path)

    def test_archive_toggle(self):
        url = reverse("project_archive", args=[self.project.pk])
        self.client.post(url)
        self.project.refresh_from_db()
        self.assertEqual(self.project.status, "archived")
        self.client.post(url)
        self.project.refresh_from_db()
        self.assertEqual(self.project.status, "active")

    def test_archive_requires_post(self):
        self.assertEqual(self.client.get(reverse("project_archive", args=[self.project.pk])).status_code, 405)

    def test_project_requirement_filters(self):
        other = Requirement.objects.create(epic=self.epic, title="Şifre sıfırlama", req_type="non_functional")
        url = reverse("project_requirements", args=[self.project.pk])
        self.assertEqual(list(self.client.get(url, {"q": "sıfırlama"}).context["requirements"]), [other])
        self.assertEqual(list(self.client.get(url, {"type": "functional"}).context["requirements"]), [self.req])
        self.assertEqual(self.client.get(url, {"status": "verified"}).context["requirements"].count(), 0)

    def test_sprint_add_and_remove_requirement(self):
        self.client.post(reverse("sprint_add_requirement", args=[self.sprint.pk]), {"requirement": self.req.pk})
        self.assertIn(self.req, self.sprint.requirements.all())
        self.client.post(reverse("sprint_remove_requirement", args=[self.sprint.pk, self.req.pk]))
        self.assertNotIn(self.req, self.sprint.requirements.all())

    def test_cannot_add_requirement_from_other_project(self):
        other_project = Project.objects.create(name="Başka")
        ProjectMembership.objects.create(project=other_project, user=self.user, role="pm")
        other_epic = Epic.objects.create(project=other_project, name="E")
        other_req = Requirement.objects.create(epic=other_epic, title="R")
        resp = self.client.post(reverse("sprint_add_requirement", args=[self.sprint.pk]), {"requirement": other_req.pk})
        self.assertEqual(resp.status_code, 404)

    def test_sprint_status_transition(self):
        url = reverse("sprint_set_status", args=[self.sprint.pk])
        self.client.post(url, {"status": "active"})
        self.sprint.refresh_from_db()
        self.assertEqual(self.sprint.status, "active")
        self.client.post(url, {"status": "bogus"})
        self.sprint.refresh_from_db()
        self.assertEqual(self.sprint.status, "active")

    def test_sprint_end_before_start_rejected(self):
        resp = self.client.post(reverse("sprint_create", args=[self.project.pk]), {
            "name": "Kötü", "start_date": "2026-02-10", "end_date": "2026-02-01", "status": "planned"})
        self.assertEqual(resp.status_code, 200)
        self.assertFalse(Sprint.objects.filter(name="Kötü").exists())

    def test_execute_rejects_testcase_from_other_project(self):
        other_sprint = Sprint.objects.create(project=Project.objects.create(name="Başka"), name="X",
                                             start_date=date(2026, 1, 1), end_date=date(2026, 1, 2))
        resp = self.client.get(reverse("testrun_execute", args=[other_sprint.pk, self.tc.pk]))
        self.assertEqual(resp.status_code, 404)

    def test_execute_without_steps_creates_no_run(self):
        empty = TestCase.objects.create(requirement=self.req, title="Boş")
        self.client.post(reverse("testrun_execute", args=[self.sprint.pk, empty.pk]))
        self.assertEqual(empty.runs.count(), 0)

    def test_board_shows_sprint_status_and_summary(self):
        """Demo senaryosu: bir adım kalır, board hemen değişir."""
        self.sprint.requirements.add(self.req)
        url = reverse("testrun_execute", args=[self.sprint.pk, self.tc.pk])
        board_url = reverse("sprint_board", args=[self.sprint.pk])

        resp = self.client.get(board_url)
        self.assertEqual(resp.context["board"][0]["sprint_status"], "waiting")

        self.client.post(url, {f"step_{self.s1.pk}": "passed", f"step_{self.s2.pk}": "passed"})
        resp = self.client.get(board_url + "?partial=1")
        self.assertEqual(resp.context["board"][0]["sprint_status"], "verified")
        self.assertEqual(resp.context["summary"]["percent"], 100)
        self.assertTemplateUsed(resp, "tracker/_board.html")
        self.assertTemplateNotUsed(resp, "tracker/base.html")

        self.client.post(url, {f"step_{self.s1.pk}": "passed", f"step_{self.s2.pk}": "failed"})
        resp = self.client.get(board_url)
        self.assertEqual(resp.context["board"][0]["sprint_status"], "failed")
        self.assertEqual(resp.context["summary"]["failed"], 1)

    def test_run_detail_shows_step_results(self):
        self.result(self.s1, "passed")
        self.result(self.s2, "failed")
        self.run.refresh_status()
        resp = self.client.get(reverse("testrun_detail", args=[self.run.pk]))
        self.assertEqual([r["result"].status for r in resp.context["rows"]], ["passed", "failed"])


class AssessmentFixTests(BaseSetup):
    """'Assess my project' incelemesinden çıkan düzeltmeler."""

    def _add_requirements(self, n):
        for i in range(n):
            req = Requirement.objects.create(epic=self.epic, title=f"R{i}")
            tc = TestCase.objects.create(requirement=req, title="T")
            TestStep.objects.create(testcase=tc, order=1, description="x")

    def test_list_queries_do_not_grow_with_data(self):
        url = reverse("project_requirements", args=[self.project.pk])
        self._add_requirements(2)
        # oturum, kullanıcı, proje, rol, sayım (sayfalama), epic seçenekleri, satırlar
        with self.assertNumQueries(7):
            self.client.get(url)
        self._add_requirements(10)
        with self.assertNumQueries(7):
            self.client.get(url)

    def test_requirement_detail_queries_constant(self):
        for i in range(5):
            tc = TestCase.objects.create(requirement=self.req, title=f"T{i}")
            TestRun.objects.create(testcase=tc, sprint=self.sprint, status="passed")
        with self.assertNumQueries(7):  # + oturum, kullanıcı, rol
            resp = self.client.get(reverse("requirement_detail", args=[self.req.pk]))
        self.assertEqual(len(resp.context["test_rows"]), 6)

    def test_latest_runs_picks_newest_run(self):
        newer = TestRun.objects.create(testcase=self.tc, sprint=self.sprint, status="failed")
        (tc, run), = self.req.latest_runs()
        self.assertEqual(run, newer)
        self.assertEqual(tc.step_count, 2)

    def test_requirement_list_is_paginated(self):
        self._add_requirements(60)
        url = reverse("project_requirements", args=[self.project.pk])
        first = self.client.get(url, {"type": "functional"})
        self.assertEqual(len(first.context["requirements"]), 50)
        self.assertContains(first, "page=2")
        self.assertContains(first, "type=functional&amp;page=2")
        second = self.client.get(url, {"type": "functional", "page": 2})
        self.assertEqual(len(second.context["requirements"]), 11)

    def test_no_third_party_cdn(self):
        resp = self.client.get(reverse("project_list"))
        self.assertNotContains(resp, "cdn.jsdelivr.net")
        self.assertContains(resp, "tracker/vendor/bootstrap/bootstrap.min.css")

    def test_migrate_safe_runs(self):
        from io import StringIO

        from django.core.management import call_command
        call_command("migrate_safe", stdout=StringIO())  # SQLite'ta kilitsiz yol; hata vermemeli


class RoleTests(BaseSetup):
    """Slayt 7: giriş, proje başına rol, yetkisiz işlemde 403."""

    def make_member(self, username, role):
        user = get_user_model().objects.create_user(username, password="pw-test-123")
        if role:
            ProjectMembership.objects.create(project=self.project, user=user, role=role)
        return user

    def as_user(self, user):
        self.client.force_login(user)

    def test_anonymous_redirected_to_login(self):
        self.client.logout()
        resp = self.client.get(reverse("project_list"))
        self.assertEqual(resp.status_code, 302)
        self.assertIn(reverse("login"), resp["Location"])

    def test_health_endpoints_need_no_login(self):
        self.client.logout()
        for path in ("/healthz", "/readyz", "/health/"):
            self.assertEqual(self.client.get(path).status_code, 200, path)

    def test_login_and_signup_pages_open(self):
        self.client.logout()
        self.assertEqual(self.client.get(reverse("login")).status_code, 200)
        self.assertEqual(self.client.get(reverse("signup")).status_code, 200)

    def test_signup_creates_user_and_logs_in(self):
        self.client.logout()
        resp = self.client.post(reverse("signup"), {
            "username": "yeni", "password1": "Uzun-Sifre-2026!", "password2": "Uzun-Sifre-2026!"})
        self.assertRedirects(resp, reverse("project_list"))
        self.assertTrue(get_user_model().objects.filter(username="yeni").exists())

    def test_project_creator_becomes_pm(self):
        user = self.make_member("kurucu", None)
        self.as_user(user)
        self.client.post(reverse("project_create"), {"name": "Benim", "description": "", "status": "active"})
        project = Project.objects.get(name="Benim")
        self.assertEqual(project.memberships.get(user=user).role, "pm")

    def test_qa_cannot_delete_requirement(self):
        self.as_user(self.make_member("qa", "qa"))
        resp = self.client.post(reverse("requirement_delete", args=[self.req.pk]))
        self.assertEqual(resp.status_code, 403)
        self.assertTrue(Requirement.objects.filter(pk=self.req.pk).exists())

    def test_ba_can_delete_requirement(self):
        self.as_user(self.make_member("ba", "ba"))
        resp = self.client.post(reverse("requirement_delete", args=[self.req.pk]))
        self.assertRedirects(resp, reverse("epic_detail", args=[self.epic.pk]))
        self.assertFalse(Requirement.objects.filter(pk=self.req.pk).exists())

    def test_ba_cannot_write_tests_or_run_them(self):
        self.as_user(self.make_member("ba", "ba"))
        self.assertEqual(self.client.post(reverse("testcase_create", args=[self.req.pk]), {"title": "x"}).status_code, 403)
        self.assertEqual(self.client.post(reverse("step_delete", args=[self.s1.pk])).status_code, 403)
        url = reverse("testrun_execute", args=[self.sprint.pk, self.tc.pk])
        self.assertEqual(self.client.post(url, {f"step_{self.s1.pk}": "passed"}).status_code, 403)

    def test_qa_runs_tests_and_is_recorded(self):
        qa = self.make_member("qa", "qa")
        self.as_user(qa)
        url = reverse("testrun_execute", args=[self.sprint.pk, self.tc.pk])
        self.client.post(url, {f"step_{self.s1.pk}": "passed", f"step_{self.s2.pk}": "passed"})
        self.assertEqual(self.tc.runs.first().executed_by, qa)

    def test_qa_and_ba_cannot_manage_project(self):
        for name, role in (("qa", "qa"), ("ba", "ba")):
            self.as_user(self.make_member(name, role))
            for url in (reverse("project_edit", args=[self.project.pk]), reverse("epic_create", args=[self.project.pk]),
                        reverse("sprint_create", args=[self.project.pk])):
                self.assertEqual(self.client.get(url).status_code, 403, (role, url))
            self.assertEqual(self.client.post(reverse("project_archive", args=[self.project.pk])).status_code, 403)
            self.assertEqual(self.client.post(reverse("sprint_set_status", args=[self.sprint.pk]),
                                              {"status": "active"}).status_code, 403)

    def test_members_can_view(self):
        self.as_user(self.make_member("qa", "qa"))
        for url in (reverse("project_detail", args=[self.project.pk]), reverse("sprint_board", args=[self.sprint.pk]),
                    reverse("requirement_detail", args=[self.req.pk]), reverse("testrun_detail", args=[self.run.pk])):
            self.assertEqual(self.client.get(url).status_code, 200, url)

    def test_non_member_gets_403_and_sees_no_projects(self):
        self.as_user(self.make_member("yabanci", None))
        self.assertEqual(self.client.get(reverse("project_detail", args=[self.project.pk])).status_code, 403)
        self.assertEqual(self.client.get(reverse("sprint_board", args=[self.sprint.pk])).status_code, 403)
        self.assertEqual(list(self.client.get(reverse("project_list")).context["projects"]), [])

    def test_buttons_follow_role(self):
        self.as_user(self.make_member("qa", "qa"))
        page = self.client.get(reverse("requirement_detail", args=[self.req.pk]))
        self.assertNotContains(page, reverse("requirement_delete", args=[self.req.pk]))
        self.assertContains(page, reverse("testcase_create", args=[self.req.pk]))

    def test_pm_adds_member_and_changes_role(self):
        user = self.make_member("ayse", None)
        url = reverse("project_members", args=[self.project.pk])
        self.client.post(url, {"action": "add", "username": "ayse", "role": "ba"})
        self.assertEqual(self.project.memberships.get(user=user).role, "ba")
        self.client.post(url, {"action": "add", "username": "ayse", "role": "qa"})
        self.assertEqual(self.project.memberships.get(user=user).role, "qa")

    def test_unknown_username_rejected(self):
        resp = self.client.post(reverse("project_members", args=[self.project.pk]),
                                {"action": "add", "username": "yok", "role": "qa"})
        self.assertContains(resp, "kayıtlı kullanıcı yok")

    def test_last_pm_cannot_be_removed_or_demoted(self):
        url = reverse("project_members", args=[self.project.pk])
        me = self.project.memberships.get(user=self.user)
        self.client.post(url, {"action": "remove", "member": me.pk})
        self.client.post(url, {"action": "add", "username": "pm", "role": "qa"})
        me.refresh_from_db()
        self.assertEqual(me.role, "pm")

    def test_qa_cannot_manage_members(self):
        self.as_user(self.make_member("qa", "qa"))
        self.make_member("diger", None)
        resp = self.client.post(reverse("project_members", args=[self.project.pk]),
                                {"action": "add", "username": "diger", "role": "pm"})
        self.assertEqual(resp.status_code, 403)
