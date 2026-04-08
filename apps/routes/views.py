"""apps/routes/views.py"""

import logging

from django_filters.rest_framework import DjangoFilterBackend
from drf_spectacular.utils import OpenApiParameter, extend_schema
from rest_framework import generics, status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.core.exceptions import NoPathExistsError
from apps.core.throttles import RouteQueryThrottle
from apps.edges.models import Edge
from apps.nodes.models import Node
from .dijkstra import build_adjacency_map, dijkstra
from .filters import RouteHistoryFilter
from .models import RouteHistory
from .serializers import (
    RouteHistorySerializer,
    RouteRequestSerializer,
    RouteResponseSerializer,
)

logger = logging.getLogger(__name__)


class ShortestRouteView(APIView):
    """
    POST /api/v1/routes/shortest/

    Computes the minimum-latency path between two nodes using Dijkstra's algorithm.
    Every query — whether successful or not — is persisted to route history.

    Throttle: 60 queries/minute per authenticated user.
    """

    permission_classes = [IsAuthenticated]
    throttle_classes = [RouteQueryThrottle]

    @extend_schema(
        tags=["Routes"],
        summary="Get shortest route between two nodes",
        request=RouteRequestSerializer,
        responses={
            200: RouteResponseSerializer,
            404: {"description": "No path exists or node not found"},
            400: {"description": "Invalid request"},
        },
    )
    def post(self, request):
        serializer = RouteRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        source = serializer.validated_data["source"]
        destination = serializer.validated_data["destination"]

        # Load entire graph in two queries (nodes + edges)
        all_node_names = list(Node.objects.values_list("name", flat=True))
        edges_qs = Edge.objects.select_related("source", "destination").values_list(
            "source__name", "destination__name", "latency"
        )

        graph = build_adjacency_map(list(edges_qs), all_node_names)
        total_latency, path = dijkstra(graph, source, destination)

        # Persist query regardless of outcome
        RouteHistory.objects.create(
            source=source,
            destination=destination,
            total_latency=total_latency,
            path=path,
            path_found=path is not None,
            queried_by=request.user,
        )

        if path is None:
            logger.info("No path: %s → %s (user=%s)", source, destination, request.user.email)
            raise NoPathExistsError(source, destination)

        logger.info(
            "Route found: %s → %s latency=%.2f ms (user=%s)",
            source, destination, total_latency, request.user.email,
        )
        return Response(
            RouteResponseSerializer({"total_latency": total_latency, "path": path}).data,
            status=status.HTTP_200_OK,
        )


@extend_schema(
    tags=["Routes"],
    summary="Get route query history",
    parameters=[
        OpenApiParameter("source", str, description="Filter by source node name"),
        OpenApiParameter("destination", str, description="Filter by destination node name"),
        OpenApiParameter("date_from", str, description="ISO 8601 datetime lower bound"),
        OpenApiParameter("date_to", str, description="ISO 8601 datetime upper bound"),
        OpenApiParameter("path_found", bool, description="Filter by whether a path was found"),
    ],
)
class RouteHistoryView(generics.ListAPIView):
    """
    GET /api/v1/routes/history/

    Returns paginated route query history.
    Regular users see only their own queries; admins see all.
    """

    serializer_class = RouteHistorySerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend]
    filterset_class = RouteHistoryFilter
    ordering_fields = ["created_at", "total_latency"]

    def get_queryset(self):
        user = self.request.user
        qs = RouteHistory.objects.select_related("queried_by")
        # Non-admins can only see their own history (data isolation)
        if not user.is_staff and not user.is_network_admin:
            qs = qs.filter(queried_by=user)
        return qs
