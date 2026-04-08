"""apps/nodes/urls.py"""

from django.urls import path
from .views import NodeListCreateView, NodeDetailView

app_name = "nodes"

urlpatterns = [
    path("nodes/", NodeListCreateView.as_view(), name="node-list-create"),
    path("nodes/<int:pk>/", NodeDetailView.as_view(), name="node-detail"),
]
