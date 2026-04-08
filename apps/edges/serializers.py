"""apps/edges/serializers.py"""

from rest_framework import serializers

from apps.nodes.models import Node
from apps.core.exceptions import DuplicateEdgeError
from .models import Edge


class EdgeSerializer(serializers.ModelSerializer):
    # Accept node names in requests, expose node names in responses
    source = serializers.SlugRelatedField(
        slug_field="name",
        queryset=Node.objects.all(),
        error_messages={"does_not_exist": "Node '{value}' not found."},
    )
    destination = serializers.SlugRelatedField(
        slug_field="name",
        queryset=Node.objects.all(),
        error_messages={"does_not_exist": "Node '{value}' not found."},
    )

    class Meta:
        model = Edge
        fields = ["id", "source", "destination", "latency", "created_at", "updated_at"]
        read_only_fields = ["id", "created_at", "updated_at"]

    def validate_latency(self, value: float) -> float:
        if value <= 0:
            raise serializers.ValidationError("Latency must be greater than zero.")
        return value

    def validate(self, attrs):
        source = attrs.get("source")
        destination = attrs.get("destination")

        if source and destination and source == destination:
            raise serializers.ValidationError("Source and destination must be different nodes.")

        # Duplicate check (exclude self on update)
        if source and destination:
            qs = Edge.objects.filter(source=source, destination=destination)
            if self.instance:
                qs = qs.exclude(pk=self.instance.pk)
            if qs.exists():
                raise serializers.ValidationError(
                    f"Edge from '{source.name}' to '{destination.name}' already exists."
                )
        return attrs
