"""apps/routes/serializers.py"""

from rest_framework import serializers
from apps.nodes.models import Node
from .models import RouteHistory


class RouteRequestSerializer(serializers.Serializer):
    source = serializers.CharField(max_length=255)
    destination = serializers.CharField(max_length=255)

    def validate_source(self, value: str) -> str:
        value = value.strip()
        if not Node.objects.filter(name=value).exists():
            raise serializers.ValidationError(f"Node '{value}' does not exist.")
        return value

    def validate_destination(self, value: str) -> str:
        value = value.strip()
        if not Node.objects.filter(name=value).exists():
            raise serializers.ValidationError(f"Node '{value}' does not exist.")
        return value

    def validate(self, attrs):
        if attrs.get("source") == attrs.get("destination"):
            raise serializers.ValidationError("Source and destination must be different.")
        return attrs


class RouteResponseSerializer(serializers.Serializer):
    total_latency = serializers.FloatField()
    path = serializers.ListField(child=serializers.CharField())


class RouteHistorySerializer(serializers.ModelSerializer):
    queried_by = serializers.StringRelatedField()

    class Meta:
        model = RouteHistory
        fields = [
            "id", "source", "destination",
            "total_latency", "path", "path_found",
            "queried_by", "created_at",
        ]
        read_only_fields = fields
