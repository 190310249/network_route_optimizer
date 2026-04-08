"""apps/nodes/admin.py"""
from django.contrib import admin
from .models import Node


@admin.register(Node)
class NodeAdmin(admin.ModelAdmin):
    list_display = ["id", "name", "created_by", "created_at"]
    search_fields = ["name"]
    readonly_fields = ["created_at", "updated_at"]
