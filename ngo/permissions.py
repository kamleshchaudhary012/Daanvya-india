"""
DaanGives NGO Permissions — Phase 3.3.2-H
=========================================
Object and role permission classes for NGO Owner and Admin APIs.
"""

from rest_framework.permissions import BasePermission, IsAuthenticated
from users.models import User


class IsNgoOwner(BasePermission):
    """
    Allows access only to authenticated active users with role == 'NGO'.
    Ensures ownership is derived strictly from request.user.
    """

    def has_permission(self, request, view):
        return bool(
            request.user
            and request.user.is_authenticated
            and request.user.is_active
            and request.user.role == User.Role.NGO
        )


class IsAdminUser(BasePermission):
    def has_permission(self, request, view):
        return bool(
            request.user
            and request.user.is_authenticated
            and request.user.is_active
            and (request.user.role == User.Role.ADMIN or request.user.is_staff or request.user.is_superuser)
        )


class IsNgoOwnerOrAdmin(BasePermission):
    """
    Allows access to authenticated active users who are either:
    1. An ADMIN (or staff/superuser) - authorized to inspect all documents.
    2. An NGO owner - authorized only for their own organization's documents.
    """

    def has_permission(self, request, view):
        return bool(
            request.user
            and request.user.is_authenticated
            and request.user.is_active
            and (
                request.user.role in (User.Role.NGO, User.Role.ADMIN)
                or request.user.is_staff
                or request.user.is_superuser
            )
        )

    def has_object_permission(self, request, view, obj):
        if not (request.user and request.user.is_authenticated and request.user.is_active):
            return False
        if request.user.role == User.Role.ADMIN or request.user.is_staff or request.user.is_superuser:
            return True
        if request.user.role == User.Role.NGO:
            ngo_profile = getattr(obj, 'ngo', None)
            if ngo_profile:
                return ngo_profile.user_id == request.user.id
        return False

