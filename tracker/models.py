from django.conf import settings
from django.db import models
from django.db.models import Count, OuterRef, Subquery
from django.utils import timezone

from .status import derive_requirement_status, derive_run_status


class Project(models.Model):
    STATUS_CHOICES = [("active", "Active"), ("archived", "Archived")]
    name = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="active")

    def __str__(self):
        return self.name


class ProjectMembership(models.Model):
    """Bir kullanıcının bir projedeki rolü (slayt 7: "a role per project")."""
    ROLE_PM, ROLE_BA, ROLE_QA = "pm", "ba", "qa"
    ROLE_CHOICES = [(ROLE_PM, "Proje Yöneticisi (PM)"), (ROLE_BA, "İş Analisti"), (ROLE_QA, "QA Analisti")]
    project = models.ForeignKey(Project, on_delete=models.CASCADE, related_name="memberships")
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="memberships")
    role = models.CharField(max_length=2, choices=ROLE_CHOICES)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["project", "user"], name="unique_project_member")]
        ordering = ["role", "user__username"]

    def __str__(self):
        return f"{self.user} @ {self.project}: {self.get_role_display()}"


class Epic(models.Model):
    PRIORITY_CHOICES = [("high", "High"), ("medium", "Medium"), ("low", "Low")]
    project = models.ForeignKey(Project, on_delete=models.CASCADE, related_name="epics")
    name = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    priority = models.CharField(max_length=10, choices=PRIORITY_CHOICES, default="medium")

    def __str__(self):
        return self.name


class Requirement(models.Model):
    TYPE_CHOICES = [("functional", "Functional"), ("non_functional", "Non-Functional")]
    STATUS_CHOICES = [("waiting", "Waiting"), ("verified", "Verified"), ("failed", "Failed")]
    epic = models.ForeignKey(Epic, on_delete=models.CASCADE, related_name="requirements")
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    acceptance_criteria = models.TextField(blank=True)
    req_type = models.CharField(max_length=20, choices=TYPE_CHOICES, default="functional")
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="waiting")

    def __str__(self):
        return self.title

    def latest_runs(self):
        """Her test case için en son çalıştırma (yoksa None).

        Test case sayısından bağımsız olarak sabit sayıda (3) sorgu atar: test case'ler
        adım sayıları ve en son çalıştırma id'leriyle birlikte, ardından o çalıştırmalar topluca.
        """
        latest_id = TestRun.objects.filter(testcase=OuterRef("pk")).order_by("-id").values("id")[:1]
        test_cases = list(self.test_cases.annotate(step_count=Count("steps"), latest_run_id=Subquery(latest_id)))
        runs = TestRun.objects.select_related("sprint").in_bulk(
            [tc.latest_run_id for tc in test_cases if tc.latest_run_id])
        return [(tc, runs.get(tc.latest_run_id)) for tc in test_cases]

    def compute_status(self):
        return derive_requirement_status([run.status if run else "not_run" for _, run in self.latest_runs()])

    def refresh_status(self):
        self.status = self.compute_status()
        self.save(update_fields=["status"])
        return self.status


class TestCase(models.Model):

    requirement = models.ForeignKey(Requirement, on_delete=models.CASCADE, related_name="test_cases")
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)

    def __str__(self):
        return self.title

    def copy(self):
        new_tc = TestCase.objects.create(
            requirement=self.requirement, title=f"{self.title} (Kopya)", description=self.description
        )
        for step in self.steps.all():
            TestStep.objects.create(
                testcase=new_tc, order=step.order,
                description=step.description, expected_result=step.expected_result,
            )
        return new_tc


class TestStep(models.Model):
    testcase = models.ForeignKey(TestCase, on_delete=models.CASCADE, related_name="steps")
    order = models.PositiveIntegerField(default=1)
    description = models.TextField()
    expected_result = models.TextField(blank=True)

    class Meta:
        ordering = ["order"]

    def __str__(self):
        return f"{self.order}. {self.description[:40]}"


class Sprint(models.Model):
    STATUS_CHOICES = [("planned", "Planned"), ("active", "Active"), ("completed", "Completed")]
    project = models.ForeignKey(Project, on_delete=models.CASCADE, related_name="sprints")
    name = models.CharField(max_length=200)
    start_date = models.DateField()
    end_date = models.DateField()
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="planned")
    requirements = models.ManyToManyField(Requirement, through="SprintRequirement", related_name="sprints", blank=True)

    def __str__(self):
        return self.name


class SprintRequirement(models.Model):
    sprint = models.ForeignKey(Sprint, on_delete=models.CASCADE)
    requirement = models.ForeignKey(Requirement, on_delete=models.CASCADE)

    class Meta:
        unique_together = ("sprint", "requirement")


class TestRun(models.Model):
    STATUS_CHOICES = [("not_run", "Not Run"), ("passed", "Passed"), ("failed", "Failed")]
    testcase = models.ForeignKey(TestCase, on_delete=models.CASCADE, related_name="runs")
    sprint = models.ForeignKey(Sprint, on_delete=models.CASCADE, related_name="runs")
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="not_run")
    notes = models.TextField(blank=True)
    executed_at = models.DateTimeField(default=timezone.now)
    executed_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
                                    related_name="test_runs")

    class Meta:
        # Her çalıştırma ayrı bir kayıttır (geçmiş tutulur); en yenisi en üstte.
        ordering = ["-executed_at", "-id"]

    def __str__(self):
        return f"{self.testcase} @ {self.sprint} ({self.status})"

    def compute_status(self):
        step_ids = list(self.testcase.steps.values_list("id", flat=True))
        results = {r.teststep_id: r.status for r in self.step_results.all()}
        return derive_run_status(step_ids, results)

    def refresh_status(self):
        self.status = self.compute_status()
        self.save(update_fields=["status"])
        self.testcase.requirement.refresh_status()
        return self.status


class TestStepResult(models.Model):
    STATUS_CHOICES = [("passed", "Passed"), ("failed", "Failed")]
    testrun = models.ForeignKey(TestRun, on_delete=models.CASCADE, related_name="step_results")
    teststep = models.ForeignKey(TestStep, on_delete=models.CASCADE, related_name="results")
    status = models.CharField(max_length=10, choices=STATUS_CHOICES)
    notes = models.TextField(blank=True)

    class Meta:
        unique_together = ("testrun", "teststep")
