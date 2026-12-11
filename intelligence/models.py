import uuid
from django.conf import settings
from django.db import models


class EnergyLog(models.Model):
    LEVEL_CHOICES = [("Low", "Low"), ("Medium", "Medium"), ("High", "High")]
    SOURCE_CHOICES = [("auto", "Auto"), ("manual", "Manual")]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="energy_logs")
    level = models.CharField(max_length=10, choices=LEVEL_CHOICES)
    confidence = models.FloatField(default=1.0)
    source = models.CharField(max_length=10, choices=SOURCE_CHOICES, default="auto")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
