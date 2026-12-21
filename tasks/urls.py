from django.urls import path

from tasks.views import (
    NotificationListView,
    NotificationMarkReadView,
    TaskCreateView,
    TaskDetailView,
    TaskListView,
    TaskToggleCompleteView,
    TaskUpdateView,
    index,
)

app_name = "tasks"

urlpatterns = [
    path("", index, name="index"),
    path("tasks/", TaskListView.as_view(), name="task-list"),
    path("tasks/create/", TaskCreateView.as_view(), name="task-create"),
    path("tasks/<int:pk>/", TaskDetailView.as_view(), name="task-detail"),
    path("tasks/<int:pk>/update/",
         TaskUpdateView.as_view(), name="task-update"),
    path(
        "tasks/<int:pk>/toggle-complete/",
        TaskToggleCompleteView.as_view(),
        name="task-toggle-complete",
    ),
    path("notifications/", NotificationListView.as_view(),
         name="notification-list"),
    path(
        "notifications/<int:pk>/read/",
        NotificationMarkReadView.as_view(),
        name="notification-read",
    ),
]
