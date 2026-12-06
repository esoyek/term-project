from django.db import models


class Project(models.Model):
    STATUS_CHOICES = [("active", "Active"), ("archived", "Archived")]
    name = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="active")

    def __str__(self):
        return self.name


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

    def compute_status(self):
        """failed if any latest run failed; waiting if any missing/not_run; verified if all passed."""
        test_cases = list(self.test_cases.all())
        if not test_cases:
            return "waiting"
        statuses = []
        for tc in test_cases:
            last_run = tc.runs.order_by("-id").first()
            statuses.append(last_run.status if last_run else "not_run")
        if "failed" in statuses:
            return "failed"
        if any(s != "passed" for s in statuses):
            return "waiting"
        return "verified"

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

    # class Meta:     bunlar silinmeli
    #     unique_together = ("testcase", "sprint")

    def compute_status(self):
        steps = list(self.testcase.steps.all())
        results = {r.teststep_id: r.status for r in self.step_results.all()}
        if any(s == "failed" for s in results.values()):
            return "failed"
        if not steps or any(step.id not in results for step in steps):
            return "not_run"
        return "passed"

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
