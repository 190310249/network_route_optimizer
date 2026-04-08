"""apps/routes/urls.py"""

from django.urls import path
from .views import ShortestRouteView, RouteHistoryView

app_name = "routes"

urlpatterns = [
    path("routes/shortest/", ShortestRouteView.as_view(), name="shortest-route"),
    path("routes/history/", RouteHistoryView.as_view(), name="route-history"),
]
