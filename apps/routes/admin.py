"""apps/routes/admin.py"""
from django.contrib import admin
from .models import RouteHistory


@admin.register(RouteHistory)
class RouteHistoryAdmin(admin.ModelAdmin):
    list_display = ["id", "source", "destination", "total_latency", "path_found", "queried_by", "created_at"]
    list_filter = ["path_found"]
    search_fields = ["source", "destination"]
    readonly_fields = ["source", "destination", "total_latency", "path", "path_found", "queried_by", "created_at"]
