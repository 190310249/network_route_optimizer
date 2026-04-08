"""apps/nodes/views.py"""

from drf_spectacular.utils import extend_schema, extend_schema_view
from rest_framework import generics, status
from rest_framework.response import Response

from apps.core.permissions import IsNetworkAdmin
from .models import Node
from .serializers import NodeSerializer


@extend_schema_view(
    get=extend_schema(tags=["Nodes"], summary="List all nodes"),
    post=extend_schema(tags=["Nodes"], summary="Create a node"),
)
class NodeListCreateView(generics.ListCreateAPIView):
    """
    GET  /api/v1/nodes/   — list all nodes (any authenticated user)
    POST /api/v1/nodes/   — create a node (network admin only)
    """
    queryset = Node.objects.all()
    serializer_class = NodeSerializer
    permission_classes = [IsNetworkAdmin]
    search_fields = ["name"]
    ordering_fields = ["name", "created_at"]

    def perform_create(self, serializer):
        serializer.save(created_by=self.request.user)


@extend_schema_view(
    get=extend_schema(tags=["Nodes"], summary="Retrieve a node"),
    delete=extend_schema(tags=["Nodes"], summary="Delete a node"),
)
class NodeDetailView(generics.RetrieveDestroyAPIView):
    """
    GET    /api/v1/nodes/{id}/  — retrieve (any authenticated user)
    DELETE /api/v1/nodes/{id}/  — delete (network admin only)
    """
    queryset = Node.objects.all()
    serializer_class = NodeSerializer
    permission_classes = [IsNetworkAdmin]
