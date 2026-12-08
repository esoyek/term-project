from django import template

from ..permissions import can as _can
from ..permissions import get_role

register = template.Library()


@register.simple_tag(takes_context=True)
def can(context, project, action):
    """Şablonda butonları göstermek/gizlemek için: {% can project "edit_tests" as ok %}."""
    return _can(context["request"].user, project, action)


@register.simple_tag(takes_context=True)
def role_of(context, project):
    return get_role(context["request"].user, project)
