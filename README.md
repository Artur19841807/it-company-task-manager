# IT Company Task Manager

A Django web application for managing tasks in an IT team, tracking completion statuses and deadlines, and handling task notifications.

## Key Features
- Authentication & Permissions: Custom Worker user model (extending AbstractUser) with Position assignment, LoginRequiredMixin protection, and creator-only edit permissions.
- **Task Management (Task)**: Create, view details, and update tasks with priority levels, task types (TaskType), assignees, and datetime deadlines (DateTimeField).
- Statuses & Visual Indicators: Toggle task completion (is_completed), highlight overdue incomplete tasks, and distinguish active and completed items.
- Filtering & Task Lists: Filter tasks in the task list by status and task type.
- **Notifications (Notification)**: Generate notifications for the task creator when completion status changes and mark notifications as read.

## Local Setup

1. Create and activate a virtual environment (if needed) and install dependencies:
   `bash
   pip in
2. stall -r requirements.txt