from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from tasks.models import Notification, Position, Task, TaskType, Worker


@admin.register(Worker)
class WorkerAdmin(UserAdmin):
    list_display = UserAdmin.list_display + ("position",)
    fieldsets = UserAdmin.fieldsets + (
        ("Additional info", {"fields": ("position",)}),
    )
    add_fieldsets = UserAdmin.add_fieldsets + (
        (
            "Additional info",
            {
                "fields": (
                    "first_name",
                    "last_name",
                    "position",
                )
            },
        ),
    )


@admin.register(Task)
class TaskAdmin(admin.ModelAdmin):
    list_display = [
        "name",
        "task_type",
        "priority",
        "deadline",
        "is_completed",
        "creator",
    ]
    list_filter = ["is_completed", "priority", "task_type"]
    search_fields = ["name", "description"]


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = ["recipient", "task", "is_read", "created_at"]
    list_filter = ["is_read"]


admin.site.register(TaskType)
admin.site.register(Position)
