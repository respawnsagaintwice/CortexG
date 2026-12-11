import uuid
from django.conf import settings
from django.db import models


class Goal(models.Model):
    PRIORITY_CHOICES = [("low", "Low"), ("medium", "Medium"), ("high", "High")]
    STATUS_CHOICES = [("active", "Active"), ("completed", "Completed"), ("archived", "Archived")]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="goals")
    title = models.CharField(max_length=255)
    context = models.TextField(blank=True)
    deadline = models.DateTimeField(null=True, blank=True)
    priority = models.CharField(max_length=10, choices=PRIORITY_CHOICES, default="medium")
    status = models.CharField(max_length=15, choices=STATUS_CHOICES, default="active")
    created_at = models.DateTimeField(auto_now_add=True)


class SubTask(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    goal = models.ForeignKey(Goal, on_delete=models.CASCADE, related_name="subtasks")
    title = models.CharField(max_length=255)
    description = models.TextField(blank=True)
    criteria = models.CharField(max_length=255, default="Completed")
    effort_min = models.PositiveIntegerField(default=15)
    difficulty = models.FloatField(default=0.5)
    order = models.PositiveIntegerField(default=1)
    depends_on = models.ManyToManyField("self", symmetrical=False, blank=True, related_name="unlocks")
