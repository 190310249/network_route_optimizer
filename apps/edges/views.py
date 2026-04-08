"""apps/edges/views.py"""

from drf_spectacular.utils import extend_schema, extend_schema_view
from rest_framework import generics

from apps.core.permissions import IsNetworkAdmin
from .models import Edge
from .serializers import EdgeSerializer


@extend_schema_view(
    get=extend_schema(tags=["Edges"], summary="List all edges"),
    post=extend_schema(tags=["Edges"], summary="Create an edge"),
)
class EdgeListCreateView(generics.ListCreateAPIView):
    """
    GET  /api/v1/edges/   — list all edges (any authenticated user)
    POST /api/v1/edges/   — create an edge (network admin only)
    """
    queryset = Edge.objects.select_related("source", "destination").all()
    serializer_class = EdgeSerializer
    permission_classes = [IsNetworkAdmin]
    filterset_fields = ["source__name", "destination__name"]
    ordering_fields = ["latency", "created_at"]

    def perform_create(self, serializer):
        serializer.save(created_by=self.request.user)


@extend_schema_view(
    get=extend_schema(tags=["Edges"], summary="Retrieve an edge"),
    delete=extend_schema(tags=["Edges"], summary="Delete an edge"),
)
class EdgeDetailView(generics.RetrieveDestroyAPIView):
    """
    GET    /api/v1/edges/{id}/  — retrieve (any authenticated user)
    DELETE /api/v1/edges/{id}/  — delete (network admin only)
    """
    queryset = Edge.objects.select_related("source", "destination").all()
    serializer_class = EdgeSerializer
    permission_classes = [IsNetworkAdmin]
