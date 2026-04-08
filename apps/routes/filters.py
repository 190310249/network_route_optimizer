"""apps/routes/filters.py"""

import django_filters
from .models import RouteHistory


class RouteHistoryFilter(django_filters.FilterSet):
    source = django_filters.CharFilter(lookup_expr="exact")
    destination = django_filters.CharFilter(lookup_expr="exact")
    path_found = django_filters.BooleanFilter()
    date_from = django_filters.IsoDateTimeFilter(field_name="created_at", lookup_expr="gte")
    date_to = django_filters.IsoDateTimeFilter(field_name="created_at", lookup_expr="lte")

    class Meta:
        model = RouteHistory
        fields = ["source", "destination", "path_found", "date_from", "date_to"]
