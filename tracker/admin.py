from django.contrib import admin

from .models import (Epic, Project, ProjectMembership, Requirement, Sprint, SprintRequirement, TestCase, TestRun,
                     TestStep, TestStepResult)

for m in (Project, ProjectMembership, Epic, Requirement, TestCase, TestStep, Sprint, SprintRequirement, TestRun, TestStepResult):
    admin.site.register(m)
