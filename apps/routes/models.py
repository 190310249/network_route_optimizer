"""apps/routes/models.py"""

from django.conf import settings
from django.db import models


class RouteHistory(models.Model):
    source = models.CharField(max_length=255, db_index=True)
    destination = models.CharField(max_length=255, db_index=True)
    total_latency = models.FloatField(null=True, blank=True)
    # JSONField stores the path list natively in Postgres; falls back to text in SQLite
    path = models.JSONField(null=True, blank=True)
    path_found = models.BooleanField(default=True)
    queried_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name="route_queries",
    )
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name_plural = "route histories"

    def __str__(self) -> str:
        return f"{self.source} → {self.destination} ({self.total_latency} ms)"
