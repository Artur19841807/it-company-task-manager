from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.shortcuts import get_object_or_404, redirect, render
from django.http import HttpResponseRedirect
from django.urls import reverse, reverse_lazy
from django.utils import timezone
from django.views import View
from django.views.generic import (
    CreateView,
    DeleteView,
    DetailView,
    ListView,
    UpdateView,
)

from tasks.models import Notification, Position, Task, TaskType, Worker
from tasks.forms import TaskForm, TaskUpdateForm


def _get_unread_notifications_count(user):
    if not user.is_authenticated:
        return 0
    return Notification.objects.filter(recipient=user, is_read=False).count()


@login_required
def index(request):
    num_tasks = Task.objects.count()
    num_completed_tasks = Task.objects.filter(is_completed=True).count()
    num_active_tasks = Task.objects.filter(is_completed=False).count()
    num_workers = Worker.objects.count()
    num_task_types = TaskType.objects.count()
    num_positions = Position.objects.count()

    num_visits = request.session.get("num_visits", 0) + 1
    request.session["num_visits"] = num_visits

    context = {
        "num_tasks": num_tasks,
        "num_completed_tasks": num_completed_tasks,
        "num_active_tasks": num_active_tasks,
        "num_workers": num_workers,
        "num_task_types": num_task_types,
        "num_positions": num_positions,
        "num_visits": num_visits,
        "unread_notifications_count":
            _get_unread_notifications_count(request.user),
    }
    return render(request, "tasks/index.html", context=context)


class TaskListView(LoginRequiredMixin, ListView):
    model = Task
    template_name = "tasks/task_list.html"
    context_object_name = "tasks"
    paginate_by = 10

    def get_queryset(self):
        queryset = (
            Task.objects.select_related("task_type", "creator")
            .prefetch_related("assignees")
            .order_by("is_completed", "deadline", "-id")
        )
        query = self.request.GET.get("q", "").strip()
        task_type = self.request.GET.get("task_type", "").strip()
        status = self.request.GET.get("status", "").strip()

        if query:
            queryset = queryset.filter(name__icontains=query)
        if task_type and task_type.isdigit():
            queryset = queryset.filter(task_type_id=int(task_type))
        if status == "completed":
            queryset = queryset.filter(is_completed=True)
        elif status == "active":
            queryset = queryset.filter(is_completed=False)

        now = timezone.now()
        tasks = list(queryset)
        for task in tasks:
            is_overdue = (
                not task.is_completed
                and task.deadline is not None
                and task.deadline <= now
            )
            if is_overdue:
                task.row_class = "table-danger"
                task.badge_class = "bg-danger"
            elif task.is_completed:
                task.row_class = "table-success"
                task.badge_class = "bg-success"
            else:
                type_name = (
                    (task.task_type.name if task.task_type else "").lower()
                )
                if "assign" in type_name or "доруч" in type_name:
                    task.row_class = "table-primary"
                    task.badge_class = "bg-primary"
                elif ("review" in type_name or "info" in type_name
                      or "ознайом" in type_name):
                    task.row_class = "table-secondary"
                    task.badge_class = "bg-secondary"
                elif "approv" in type_name or "погодж" in type_name:
                    task.row_class = "table-warning"
                    task.badge_class = "bg-warning text-dark"
                else:
                    task.row_class = ""
                    task.badge_class = "bg-info text-dark"

        return tasks

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        task_type = self.request.GET.get("task_type", "").strip()
        context["task_types"] = TaskType.objects.all()
        context["q"] = self.request.GET.get("q", "")
        context[
            "selected_task_type"] = task_type if task_type.isdigit() else ""
        context["selected_status"] = self.request.GET.get("status", "")
        context["unread_notifications_count"] = (
            _get_unread_notifications_count(
                self.request.user
            )
        )
        return context


class TaskDetailView(LoginRequiredMixin, DetailView):
    model = Task
    template_name = "tasks/task_detail.html"
    context_object_name = "task"

    def get_queryset(self):
        return (
            Task.objects.select_related("task_type", "creator")
            .prefetch_related("assignees")
        )

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        task = self.object
        user = self.request.user
        is_assignee = task.assignees.filter(pk=user.pk).exists()
        context["is_creator"] = task.creator_id == user.pk
        context[
            "can_toggle_complete"] = (
                task.creator_id == user.pk or is_assignee)
        context["unread_notifications_count"] =\
            (_get_unread_notifications_count(user))

        return context


class TaskCreateView(LoginRequiredMixin, CreateView):
    model = Task
    form_class = TaskForm
    template_name = "tasks/task_form.html"
    success_url = reverse_lazy("tasks:task-list")

    def form_valid(self, form):
        form.instance.creator = self.request.user
        messages.success(self.request, "Task created successfully.")
        return super().form_valid(form)


def get_context_data(self, **kwargs):
    context = super().get_context_data(**kwargs)
    context["unread_notifications_count"] = (
        _get_unread_notifications_count(self.request.user)
    )
    return context


class CreatorRequiredMixin(UserPassesTestMixin):
    def test_func(self):
        task = self.get_object()
        return task.creator_id == self.request.user.pk


class TaskUpdateView(LoginRequiredMixin, CreatorRequiredMixin, UpdateView):
    model = Task
    form_class = TaskUpdateForm
    template_name = "tasks/task_form.html"

    def get_success_url(self):
        return reverse("tasks:task-detail", kwargs={"pk": self.object.pk})

    def form_valid(self, form):
        self.object = form.save()
        messages.success(self.request, "Task updated successfully.")
        return HttpResponseRedirect(self.get_success_url())

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context[
            "unread_notifications_count"] = _get_unread_notifications_count(
            self.request.user
        )
        return context


class TaskToggleCompleteView(LoginRequiredMixin, View):
    def post(self, request, pk):
        task = get_object_or_404(Task, pk=pk)
        is_assignee = task.assignees.filter(pk=request.user.pk).exists()
        if task.creator_id != request.user.pk and not is_assignee:
            messages.error(
                request,
                "You do not have permission to change this task status.",
            )
            return redirect("tasks:task-detail", pk=task.pk)

        was_completed = task.is_completed
        task.is_completed = not task.is_completed
        task.save(update_fields=["is_completed"])

        if (
                not was_completed
                and task.is_completed
                and task.creator
                and task.creator != request.user
        ):
            Notification.objects.create(
                recipient=task.creator,
                task=task,
            )
            messages.success(
                request,
                "Task marked as completed. Creator has been notified.",
            )
        else:
            messages.success(request, "Task status updated.")

        return redirect("tasks:task-detail", pk=task.pk)


class NotificationListView(LoginRequiredMixin, ListView):
    model = Notification
    template_name = "tasks/notification_list.html"
    context_object_name = "notifications"
    paginate_by = 15

    def get_queryset(self):
        return (
            Notification.objects.filter(recipient=self.request.user)
            .select_related("task")
            .order_by("is_read", "-id")
        )

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context[
            "unread_notifications_count"] = _get_unread_notifications_count(
            self.request.user
        )
        return context


class NotificationMarkReadView(LoginRequiredMixin, View):
    def post(self, request, pk):
        notification = get_object_or_404(
            Notification, pk=pk, recipient=request.user)
        notification.is_read = True
        notification.save(update_fields=["is_read"])
        messages.success(request, "Notification marked as read.")
        return redirect("tasks:notification-list")


class TaskDeleteView(LoginRequiredMixin, CreatorRequiredMixin, DeleteView):
    model = Task
    template_name = "tasks/task_confirm_delete.html"
    success_url = reverse_lazy("tasks:task-list")

    def form_valid(self, form):
        messages.success(self.request, "Task deleted successfully.")
        return super().form_valid(form)


class WorkerListView(LoginRequiredMixin, ListView):
    model = Worker
    template_name = "tasks/worker_list.html"
    context_object_name = "workers"
    paginate_by = 10

    def get_queryset(self):
        return Worker.objects.select_related("position")


class WorkerDetailView(LoginRequiredMixin, DetailView):
    model = Worker
    template_name = "tasks/worker_detail.html"
    context_object_name = "worker"

    def get_queryset(self):
        return Worker.objects.select_related("position").prefetch_related(
            "tasks",
            "created_tasks",
        )


class TaskTypeListView(LoginRequiredMixin, ListView):
    model = TaskType
    template_name = "tasks/task_type_list.html"
    context_object_name = "task_types"
    paginate_by = 10


class TaskTypeDetailView(LoginRequiredMixin, DetailView):
    model = TaskType
    template_name = "tasks/task_type_detail.html"
    context_object_name = "task_type"

    def get_queryset(self):
        return TaskType.objects.prefetch_related("tasks")


class PositionListView(LoginRequiredMixin, ListView):
    model = Position
    template_name = "tasks/position_list.html"
    context_object_name = "positions"
    paginate_by = 10


class PositionDetailView(LoginRequiredMixin, DetailView):
    model = Position
    template_name = "tasks/position_detail.html"
    context_object_name = "position"
