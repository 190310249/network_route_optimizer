"""apps/edges/models.py"""

from django.conf import settings
from django.db import models


class Edge(models.Model):
    source = models.ForeignKey(
        "nodes.Node",
        on_delete=models.CASCADE,
        related_name="outgoing_edges",
        db_index=True,
    )
    destination = models.ForeignKey(
        "nodes.Node",
        on_delete=models.CASCADE,
        related_name="incoming_edges",
        db_index=True,
    )
    latency = models.FloatField(help_text="Link latency in milliseconds. Must be > 0.")
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name="edges",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        # Enforce directed-edge uniqueness at DB level
        unique_together = [("source", "destination")]
        ordering = ["id"]

    def __str__(self) -> str:
        return f"{self.source.name} → {self.destination.name} ({self.latency} ms)"
