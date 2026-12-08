"""Proje bazlı rol yetkileri (slayt 7: "Roles and permissions").

Yetki kontrolü sunucu tarafında yapılır: buton gizlemek yalnızca görüntüdür, yetkisiz bir
istek doğrudan gönderilse bile `authorize` PermissionDenied fırlatır ve Django 403 döner.
"""
from django.core.exceptions import PermissionDenied

from .models import ProjectMembership

PM, BA, QA = ProjectMembership.ROLE_PM, ProjectMembership.ROLE_BA, ProjectMembership.ROLE_QA

# Hangi işlemi hangi roller yapabilir.
PERMISSIONS = {
    "view": {PM, BA, QA},                  # projedeki her şeyi görmek
    "manage_project": {PM},                # proje, üyeler, epic, sprint
    "edit_requirements": {PM, BA},         # gereksinim ekle / düzenle / sil
    "edit_tests": {PM, QA},                # test case, adım, kopyalama
    "run_tests": {PM, QA},                 # test çalıştırma
}


def get_role(user, project):
    """Kullanıcının projedeki rolü; üye değilse None. Süper kullanıcı her projede PM sayılır."""
    if not user.is_authenticated:
        return None
    if user.is_superuser:
        return PM
    cache = getattr(user, "_project_roles", None)
    if cache is None:
        cache = user._project_roles = {}
    if project.pk not in cache:
        cache[project.pk] = (ProjectMembership.objects.filter(project=project, user=user)
                             .order_by().values_list("role", flat=True).first())
    return cache[project.pk]


def can(user, project, action):
    return get_role(user, project) in PERMISSIONS[action]


def authorize(request, project, action):
    """Yetki yoksa 403 (PermissionDenied)."""
    if not can(request.user, project, action):
        raise PermissionDenied(f"Bu işlem için yetkiniz yok: {action}")
