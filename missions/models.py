import uuid
from django.conf import settings
from django.db import models
from goals.models import SubTask


class Mission(models.Model):
    STATUS_CHOICES = [
        ("Locked", "Locked"),
        ("Available", "Available"),
        ("In Progress", "In Progress"),
        ("Completed", "Completed"),
        ("Skipped", "Skipped"),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    subtask = models.OneToOneField(SubTask, on_delete=models.CASCADE, related_name="mission")
    rank = models.CharField(max_length=2)
    difficulty = models.FloatField(default=0.5)
    reward_xp = models.PositiveIntegerField(default=20)
    status = models.CharField(max_length=15, choices=STATUS_CHOICES, default="Available")


class MissionEvent(models.Model):
    TYPE_CHOICES = [("start", "Start"), ("complete", "Complete"), ("skip", "Skip")]
    RATING_CHOICES = [("too_easy", "Too Easy"), ("just_right", "Just Right"), ("too_hard", "Too Hard")]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    mission = models.ForeignKey(Mission, on_delete=models.CASCADE, related_name="events")
    event_type = models.CharField(max_length=10, choices=TYPE_CHOICES)
    rating = models.CharField(max_length=15, choices=RATING_CHOICES, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)


class UserProgress(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="progress")
    xp = models.PositiveIntegerField(default=0)
    level = models.PositiveIntegerField(default=1)
    streak_days = models.PositiveIntegerField(default=0)
    last_completed_date = models.DateField(null=True, blank=True)
