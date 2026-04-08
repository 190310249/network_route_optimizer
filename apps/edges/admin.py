"""apps/edges/admin.py"""
from django.contrib import admin
from .models import Edge


@admin.register(Edge)
class EdgeAdmin(admin.ModelAdmin):
    list_display = ["id", "source", "destination", "latency", "created_by", "created_at"]
    list_filter = ["source", "destination"]
    readonly_fields = ["created_at", "updated_at"]
    autocomplete_fields = ["source", "destination"]
