from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import UserCreationForm

from .models import Epic, Project, ProjectMembership, Requirement, Sprint, TestCase, TestStep


class BootstrapMixin:
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            css = "form-select" if isinstance(field.widget, forms.Select) else "form-control"
            field.widget.attrs.setdefault("class", css)


class ProjectForm(BootstrapMixin, forms.ModelForm):
    class Meta:
        model = Project
        fields = ["name", "description", "status"]


class EpicForm(BootstrapMixin, forms.ModelForm):
    class Meta:
        model = Epic
        fields = ["name", "description", "priority"]


class RequirementForm(BootstrapMixin, forms.ModelForm):
    class Meta:
        model = Requirement
        fields = ["title", "description", "acceptance_criteria", "req_type"]


class TestCaseForm(BootstrapMixin, forms.ModelForm):
    class Meta:
        model = TestCase
        fields = ["title", "description"]


class TestStepForm(BootstrapMixin, forms.ModelForm):
    class Meta:
        model = TestStep
        fields = ["order", "description", "expected_result"]


class SprintForm(BootstrapMixin, forms.ModelForm):
    class Meta:
        model = Sprint
        fields = ["name", "start_date", "end_date", "status"]
        widgets = {
            "start_date": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
            "end_date": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
        }

    def clean(self):
        cleaned = super().clean()
        start, end = cleaned.get("start_date"), cleaned.get("end_date")
        if start and end and end < start:
            raise forms.ValidationError("Bitiş tarihi başlangıç tarihinden önce olamaz.")
        return cleaned


class SignupForm(BootstrapMixin, UserCreationForm):
    class Meta(UserCreationForm.Meta):
        model = get_user_model()
        fields = ["username"]


class MemberForm(BootstrapMixin, forms.Form):
    username = forms.CharField(label="Kullanıcı adı", max_length=150,
                               widget=forms.TextInput(attrs={"placeholder": "Kayıtlı kullanıcı adı"}))
    role = forms.ChoiceField(label="Rol", choices=ProjectMembership.ROLE_CHOICES)

    def clean_username(self):
        username = self.cleaned_data["username"].strip()
        if not get_user_model().objects.filter(username=username).exists():
            raise forms.ValidationError("Bu kullanıcı adıyla kayıtlı kullanıcı yok. Önce kayıt olmalı.")
        return username
