"""apps/nodes/serializers.py"""

from rest_framework import serializers
from .models import Node


class NodeSerializer(serializers.ModelSerializer):
    class Meta:
        model = Node
        fields = ["id", "name", "created_at", "updated_at"]
        read_only_fields = ["id", "created_at", "updated_at"]

    def validate_name(self, value: str) -> str:
        value = value.strip()
        if not value:
            raise serializers.ValidationError("Node name must not be blank.")
        if Node.objects.filter(name=value).exists():
            pk = self.instance.pk if self.instance else None
            if pk is None or Node.objects.filter(name=value).exclude(pk=pk).exists():
                raise serializers.ValidationError(f"Node '{value}' already exists.")
        return value
