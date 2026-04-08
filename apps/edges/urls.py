"""apps/edges/urls.py"""

from django.urls import path
from .views import EdgeListCreateView, EdgeDetailView

app_name = "edges"

urlpatterns = [
    path("edges/", EdgeListCreateView.as_view(), name="edge-list-create"),
    path("edges/<int:pk>/", EdgeDetailView.as_view(), name="edge-detail"),
]
