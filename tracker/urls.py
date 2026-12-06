from django.urls import path

from . import views

urlpatterns = [
    path("", views.project_list, name="project_list"),
    path("health/", views.health, name="health"),
    path("projects/new/", views.project_create, name="project_create"),
    path("projects/<int:pk>/", views.project_detail, name="project_detail"),
    path("projects/<int:pk>/edit/", views.project_edit, name="project_edit"),
    path("projects/<int:pk>/archive/", views.project_archive, name="project_archive"),
    path("projects/<int:pk>/epics/new/", views.epic_create, name="epic_create"),
    path("projects/<int:pk>/sprints/new/", views.sprint_create, name="sprint_create"),
    path("epics/<int:pk>/", views.epic_detail, name="epic_detail"),
    path("epics/<int:pk>/edit/", views.epic_edit, name="epic_edit"),
    path("epics/<int:pk>/requirements/new/", views.requirement_create, name="requirement_create"),
    path("requirements/<int:pk>/", views.requirement_detail, name="requirement_detail"),
    path("requirements/<int:pk>/edit/", views.requirement_edit, name="requirement_edit"),
    path("requirements/<int:pk>/test-cases/new/", views.testcase_create, name="testcase_create"),
    path("test-cases/<int:pk>/", views.testcase_detail, name="testcase_detail"),
    path("test-cases/<int:pk>/edit/", views.testcase_edit, name="testcase_edit"),
    path("test-cases/<int:pk>/copy/", views.testcase_copy, name="testcase_copy"),
    path("test-cases/<int:pk>/steps/add/", views.step_add, name="step_add"),
    path("steps/<int:pk>/edit/", views.step_edit, name="step_edit"),
    path("steps/<int:pk>/delete/", views.step_delete, name="step_delete"),
    path("sprints/<int:pk>/", views.sprint_detail, name="sprint_detail"),
    path("sprints/<int:pk>/edit/", views.sprint_edit, name="sprint_edit"),
    path("sprints/<int:pk>/board/", views.sprint_board, name="sprint_board"),
    path("sprints/<int:pk>/add-requirement/", views.sprint_add_requirement, name="sprint_add_requirement"),
    path("sprints/<int:pk>/requirements/<int:req_pk>/remove/", views.sprint_remove_requirement,
         name="sprint_remove_requirement"),
    path("sprints/<int:sprint_pk>/execute/<int:tc_pk>/", views.testrun_execute, name="testrun_execute"),
]
