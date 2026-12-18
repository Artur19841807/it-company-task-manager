from datetime import datetime, timedelta
from django.test import Client, TestCase
from django.urls import reverse
from django.utils import timezone

from tasks.models import Notification, Position, Task, TaskType, Worker


class TaskManagerTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.position = Position.objects.create(name="Developer")
        self.task_type = TaskType.objects.create(name="Technical task")

        self.creator = Worker.objects.create_user(
            username="admin_test",
            password="password123",
            position=self.position,
        )
        self.other_user = Worker.objects.create_user(
            username="dev_test",
            password="password123",
            position=self.position,
        )

        self.deadline_aware = timezone.make_aware(
            datetime(2027, 1, 10, 14, 30)
        )
        self.task = Task.objects.create(
            name="Initial task",
            description="Test description",
            deadline=self.deadline_aware,
            priority=Task.Priority.HIGH,
            task_type=self.task_type,
            creator=self.creator,
        )
        self.task.assignees.add(self.other_user)

    def test_anonymous_user_redirected_to_login(self):
        response = self.client.get(reverse("tasks:task-list"))
        self.assertEqual(response.status_code, 302)
        self.assertIn("/accounts/login/", response.url)

    def test_create_task_persists_deadline_and_creator(self):
        self.client.login(username="admin_test", password="password123")
        response = self.client.post(
            reverse("tasks:task-create"),
            data={
                "name": "Deploy release",
                "description": "Deploy to production",
                "deadline": "2027-02-01T10:15",
                "priority": Task.Priority.MEDIUM,
                "task_type": self.task_type.pk,
                "assignees": [self.other_user.pk],
            },
        )
        self.assertEqual(response.status_code, 302)
        created = Task.objects.get(name="Deploy release")
        self.assertEqual(created.creator, self.creator)
        self.assertIsNotNone(created.deadline)
        self.assertEqual(created.deadline.year, 2027)
        self.assertEqual(created.deadline.month, 2)
        self.assertEqual(created.deadline.day, 1)

    def test_non_creator_cannot_update_task(self):
        self.client.login(username="dev_test", password="password123")
        response = self.client.get(
            reverse("tasks:task-update", kwargs={"pk": self.task.pk})
        )
        self.assertEqual(response.status_code, 403)

    def test_toggle_complete_updates_status_and_creates_notification(self):
        self.client.login(username="dev_test", password="password123")
        response = self.client.post(
            reverse("tasks:task-toggle-complete", kwargs={"pk": self.task.pk})
        )
        self.assertEqual(response.status_code, 302)

        self.task.refresh_from_db()
        self.assertTrue(self.task.is_completed)
        self.assertTrue(
            Notification.objects.filter(
                recipient=self.creator,
                task=self.task,
                is_read=False,
            ).exists()
        )

    def test_mark_notification_as_read(self):
        notification = Notification.objects.create(
            recipient=self.creator,
            task=self.task,
            is_read=False,
        )
        self.client.login(username="admin_test", password="password123")
        response = self.client.post(
            reverse("tasks:notification-read", kwargs={"pk": notification.pk})
        )
        self.assertEqual(response.status_code, 302)

        notification.refresh_from_db()
        self.assertTrue(notification.is_read)

    def test_task_list_filters_by_status_and_type(self):
        completed_task = Task.objects.create(
            name="Done task",
            description="Already finished",
            deadline=self.deadline_aware,
            priority=Task.Priority.LOW,
            task_type=self.task_type,
            creator=self.creator,
            is_completed=True,
        )
        self.client.login(username="admin_test", password="password123")
        response = self.client.get(
            reverse("tasks:task-list"),
            data={"status": "completed", "task_type": str(self.task_type.pk)},
        )
        self.assertEqual(response.status_code, 200)
        tasks_in_context = list(response.context["tasks"])
        self.assertIn(completed_task, tasks_in_context)
        self.assertNotIn(self.task, tasks_in_context)
