"""apps/core/permissions.py — reusable custom DRF permission classes."""

from rest_framework.permissions import BasePermission, SAFE_METHODS


class IsAdminOrReadOnly(BasePermission):
    """
    Admins can do everything.
    Authenticated non-admins can only read (GET, HEAD, OPTIONS).
    """
    message = "Only administrators can perform this action."

    def has_permission(self, request, view):
        if request.method in SAFE_METHODS:
            return request.user and request.user.is_authenticated
        return request.user and request.user.is_staff


class IsOwnerOrAdmin(BasePermission):
    """
    Object-level: owner or admin can mutate; everyone authenticated can read.
    """
    message = "You do not have permission to modify this resource."

    def has_object_permission(self, request, view, obj):
        if request.method in SAFE_METHODS:
            return True
        return obj.created_by == request.user or request.user.is_staff


class IsNetworkAdmin(BasePermission):
    """
    Custom role: users with `is_network_admin=True` profile flag.
    Used for creating/deleting nodes and edges.
    """
    message = "Network administrator privileges required."

    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False
        if request.method in SAFE_METHODS:
            return True
        return getattr(request.user, "is_network_admin", False) or request.user.is_staff
