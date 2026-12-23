from django import forms

from tasks.models import Task


class TaskForm(forms.ModelForm):
    deadline = forms.DateTimeField(
        input_formats=[
            "%Y-%m-%dT%H:%M",
            "%Y-%m-%d %H:%M",
            "%d.%m.%Y %H:%M",
        ],
        widget=forms.DateTimeInput(
            attrs={"type": "datetime-local", "class": "form-control"},
            format="%Y-%m-%dT%H:%M",
        ),
    )

    class Meta:
        model = Task
        fields = [
            "name",
            "description",
            "deadline",
            "task_type",
            "priority",
            "assignees",
        ]
        widgets = {
            "name": forms.TextInput(attrs={"class": "form-control"}),
            "description": forms.Textarea(
                attrs={"class": "form-control", "rows": 4}
            ),
            "task_type": forms.Select(attrs={"class": "form-select"}),
            "priority": forms.Select(attrs={"class": "form-select"}),
            "assignees": forms.SelectMultiple(
                attrs={"class": "form-select", "size": 5}
            ),
        }

    def init(self, *args, **kwargs):
        super().init(*args, **kwargs)
        if self.instance and self.instance.pk and self.instance.deadline:
            self.initial["deadline"] = (
                self.instance.deadline.strftime("%Y-%m-%dT%H:%M")
            )


class TaskUpdateForm(TaskForm):
    class Meta(TaskForm.Meta):
        fields = [
            "name",
            "description",
            "deadline",
            "task_type",
            "priority",
            "assignees",
            "is_completed",
        ]
