from django.contrib import messages
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from .forms import EpicForm, ProjectForm, RequirementForm, SprintForm, TestCaseForm, TestStepForm
from .models import (Epic, Project, Requirement, Sprint, SprintRequirement, TestCase, TestRun,
                     TestStep, TestStepResult)


def health(request):
    return JsonResponse({"status": "ok"})


def _form_view(request, form_class, template, instance=None, title="", save_hook=None, redirect_fn=None, extra=None):
    form = form_class(request.POST or None, instance=instance)
    if request.method == "POST" and form.is_valid():
        obj = form.save(commit=False)
        if save_hook:
            save_hook(obj)
        obj.save()
        messages.success(request, "Kaydedildi.")
        return redirect_fn(obj)
    ctx = {"form": form, "title": title}
    ctx.update(extra or {})
    return render(request, template, ctx)


# ---- Projects ----
def project_list(request):
    return render(request, "tracker/project_list.html", {"projects": Project.objects.order_by("status", "name")})


def project_create(request):
    return _form_view(request, ProjectForm, "tracker/project_form.html", title="Yeni Proje",
                      redirect_fn=lambda o: redirect("project_detail", pk=o.pk))


def project_detail(request, pk):
    project = get_object_or_404(Project, pk=pk)
    return render(request, "tracker/project_detail.html", {
        "project": project, "epics": project.epics.all(), "sprints": project.sprints.order_by("start_date"),
    })


def project_edit(request, pk):
    project = get_object_or_404(Project, pk=pk)
    return _form_view(request, ProjectForm, "tracker/project_form.html", instance=project, title="Projeyi Düzenle",
                      redirect_fn=lambda o: redirect("project_detail", pk=o.pk))


@require_POST
def project_archive(request, pk):
    project = get_object_or_404(Project, pk=pk)
    project.status = "archived"
    project.save(update_fields=["status"])
    messages.info(request, "Proje arşivlendi.")
    return redirect("project_detail", pk=pk)


# ---- Epics ----
def epic_create(request, pk):
    project = get_object_or_404(Project, pk=pk)
    return _form_view(request, EpicForm, "tracker/epic_form.html", title="Yeni Epic",
                      save_hook=lambda o: setattr(o, "project", project),
                      redirect_fn=lambda o: redirect("epic_detail", pk=o.pk), extra={"project": project})


def epic_detail(request, pk):
    epic = get_object_or_404(Epic, pk=pk)
    reqs = epic.requirements.all()
    req_type, status = request.GET.get("type", ""), request.GET.get("status", "")
    if req_type:
        reqs = reqs.filter(req_type=req_type)
    if status:
        reqs = reqs.filter(status=status)
    return render(request, "tracker/epic_detail.html", {
        "epic": epic, "requirements": reqs, "selected_type": req_type, "selected_status": status,
        "type_choices": Requirement.TYPE_CHOICES, "status_choices": Requirement.STATUS_CHOICES,
    })


def epic_edit(request, pk):
    epic = get_object_or_404(Epic, pk=pk)
    return _form_view(request, EpicForm, "tracker/epic_form.html", instance=epic, title="Epic Düzenle",
                      redirect_fn=lambda o: redirect("epic_detail", pk=o.pk), extra={"project": epic.project})


# ---- Requirements ----
def requirement_create(request, pk):
    epic = get_object_or_404(Epic, pk=pk)
    return _form_view(request, RequirementForm, "tracker/requirement_form.html", title="Yeni Gereksinim",
                      save_hook=lambda o: setattr(o, "epic", epic),
                      redirect_fn=lambda o: redirect("requirement_detail", pk=o.pk), extra={"epic": epic})


def requirement_detail(request, pk):
    req = get_object_or_404(Requirement, pk=pk)
    return render(request, "tracker/requirement_detail.html", {"requirement": req, "test_cases": req.test_cases.all()})


def requirement_edit(request, pk):
    req = get_object_or_404(Requirement, pk=pk)
    return _form_view(request, RequirementForm, "tracker/requirement_form.html", instance=req,
                      title="Gereksinimi Düzenle", redirect_fn=lambda o: redirect("requirement_detail", pk=o.pk),
                      extra={"epic": req.epic})


# ---- Test cases ----
def testcase_create(request, pk):
    req = get_object_or_404(Requirement, pk=pk)

    def done(o):
        req.refresh_status()
        return redirect("testcase_detail", pk=o.pk)

    return _form_view(request, TestCaseForm, "tracker/testcase_form.html", title="Yeni Test Case",
                      save_hook=lambda o: setattr(o, "requirement", req), redirect_fn=done,
                      extra={"requirement": req})


def testcase_detail(request, pk):
    tc = get_object_or_404(TestCase, pk=pk)
    return render(request, "tracker/testcase_detail.html", {"testcase": tc, "steps": tc.steps.all(),
                                                             "runs": tc.runs.select_related("sprint").order_by("-id")})


def testcase_edit(request, pk):
    tc = get_object_or_404(TestCase, pk=pk)
    return _form_view(request, TestCaseForm, "tracker/testcase_form.html", instance=tc, title="Test Case Düzenle",
                      redirect_fn=lambda o: redirect("testcase_detail", pk=o.pk), extra={"requirement": tc.requirement})


@require_POST
def testcase_copy(request, pk):
    tc = get_object_or_404(TestCase, pk=pk)
    new_tc = tc.copy()
    tc.requirement.refresh_status()
    messages.success(request, "Test case kopyalandı.")
    return redirect("testcase_detail", pk=new_tc.pk)


# ---- Steps ----
def step_add(request, pk):
    tc = get_object_or_404(TestCase, pk=pk)
    next_order = (tc.steps.order_by("-order").values_list("order", flat=True).first() or 0) + 1
    form = TestStepForm(request.POST or None, initial={"order": next_order})
    if request.method == "POST" and form.is_valid():
        step = form.save(commit=False)
        step.testcase = tc
        step.save()
        messages.success(request, "Adım eklendi.")
        return redirect("testcase_detail", pk=tc.pk)
    return render(request, "tracker/step_form.html", {"form": form, "testcase": tc, "title": "Adım Ekle"})


def step_edit(request, pk):
    step = get_object_or_404(TestStep, pk=pk)
    return _form_view(request, TestStepForm, "tracker/step_form.html", instance=step, title="Adımı Düzenle",
                      redirect_fn=lambda o: redirect("testcase_detail", pk=o.testcase_id),
                      extra={"testcase": step.testcase})


@require_POST
def step_delete(request, pk):
    step = get_object_or_404(TestStep, pk=pk)
    tc_pk = step.testcase_id
    step.delete()
    messages.info(request, "Adım silindi.")
    return redirect("testcase_detail", pk=tc_pk)


# ---- Sprints ----
def sprint_create(request, pk):
    project = get_object_or_404(Project, pk=pk)
    return _form_view(request, SprintForm, "tracker/sprint_form.html", title="Yeni Sprint",
                      save_hook=lambda o: setattr(o, "project", project),
                      redirect_fn=lambda o: redirect("sprint_detail", pk=o.pk), extra={"project": project})


def sprint_detail(request, pk):
    sprint = get_object_or_404(Sprint, pk=pk)
    in_sprint = sprint.requirements.select_related("epic")
    available = Requirement.objects.filter(epic__project=sprint.project).exclude(pk__in=in_sprint.values("pk"))
    return render(request, "tracker/sprint_detail.html", {
        "sprint": sprint, "requirements": in_sprint, "available": available.select_related("epic"),
    })


def sprint_edit(request, pk):
    sprint = get_object_or_404(Sprint, pk=pk)
    return _form_view(request, SprintForm, "tracker/sprint_form.html", instance=sprint, title="Sprint Düzenle",
                      redirect_fn=lambda o: redirect("sprint_detail", pk=o.pk), extra={"project": sprint.project})


def sprint_board(request, pk):
    sprint = get_object_or_404(Sprint, pk=pk)
    runs = {r.testcase_id: r for r in sprint.runs.order_by("id")}
    board = []
    for req in sprint.requirements.prefetch_related("test_cases"):
        items = [{"testcase": tc, "run": runs.get(tc.pk),
                  "status": runs[tc.pk].status if tc.pk in runs else "not_run"} for tc in req.test_cases.all()]
        board.append({"requirement": req, "items": items})
    return render(request, "tracker/sprint_board.html", {"sprint": sprint, "board": board})


@require_POST
def sprint_add_requirement(request, pk):
    sprint = get_object_or_404(Sprint, pk=pk)
    req = get_object_or_404(Requirement, pk=request.POST.get("requirement"), epic__project=sprint.project)
    SprintRequirement.objects.get_or_create(sprint=sprint, requirement=req)
    messages.success(request, "Gereksinim sprint'e eklendi.")
    return redirect("sprint_detail", pk=pk)


@require_POST
def sprint_remove_requirement(request, pk, req_pk):
    SprintRequirement.objects.filter(sprint_id=pk, requirement_id=req_pk).delete()
    messages.info(request, "Gereksinim sprint'ten çıkarıldı.")
    return redirect("sprint_detail", pk=pk)


# ---- Test execution ----
# def testrun_execute(request, sprint_pk, tc_pk):
#     sprint = get_object_or_404(Sprint, pk=sprint_pk)
#     tc = get_object_or_404(TestCase, pk=tc_pk)
#     run, _ = TestRun.objects.get_or_create(testcase=tc, sprint=sprint)
#     steps = list(tc.steps.all())
#     if request.method == "POST":
#         for step in steps:
#             status = request.POST.get(f"step_{step.pk}")
#             notes = request.POST.get(f"notes_{step.pk}", "")
#             if status in ("passed", "failed"):
#                 TestStepResult.objects.update_or_create(
#                     testrun=run, teststep=step, defaults={"status": status, "notes": notes})
#         run.notes = request.POST.get("run_notes", "")
#         run.save(update_fields=["notes"])
#         run.refresh_status()
#         messages.success(request, f"Test çalıştırması kaydedildi: {run.get_status_display()}")
#         return redirect("sprint_board", pk=sprint.pk)
#     results = {r.teststep_id: r for r in run.step_results.all()}
#     rows = [{"step": s, "result": results.get(s.pk)} for s in steps]
#     return render(request, "tracker/testrun_execute.html", {"sprint": sprint, "testcase": tc, "run": run, "rows": rows})

# testrun_execute yenilenmesi

def testrun_execute(request, sprint_pk, tc_pk):
    sprint = get_object_or_404(Sprint, pk=sprint_pk)
    tc = get_object_or_404(TestCase, pk=tc_pk)
    steps = list(tc.steps.all())

    if request.method == "POST":
        run = TestRun.objects.create(
            testcase=tc,
            sprint=sprint,
            notes=request.POST.get("run_notes", ""),
        )

        for step in steps:
            status = request.POST.get(f"step_{step.pk}")
            notes = request.POST.get(f"notes_{step.pk}", "")

            if status in ("passed", "failed"):
                TestStepResult.objects.create(
                    testrun=run,
                    teststep=step,
                    status=status,
                    notes=notes,
                )

        run.refresh_status()
        messages.success(request, f"Test çalıştırması kaydedildi: {run.get_status_display()}")
        return redirect("sprint_board", pk=sprint.pk)

    rows = [{"step": step, "result": None} for step in steps]
    return render(request, "tracker/testrun_execute.html", {
        "sprint": sprint,
        "testcase": tc,
        "run": None,
        "rows": rows,
    })