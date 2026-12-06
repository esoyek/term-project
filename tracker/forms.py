from django import forms

from .models import Epic, Project, Requirement, Sprint, TestCase, TestStep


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
