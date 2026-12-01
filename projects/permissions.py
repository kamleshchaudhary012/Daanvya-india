from rest_framework.permissions import BasePermission, SAFE_METHODS


class IsVillageUser(BasePermission):
    """
    Allows access only to authenticated users with the NGO (Village/Sanstha) role.
    """
    def has_permission(self, request, view):
        return bool(
            request.user and
            request.user.is_authenticated and
            (getattr(request.user, 'role', None) == 'NGO' or request.user.is_staff)
        )


class IsProjectOwner(BasePermission):
    """
    Object-level permission to only allow the posting village / NGO to view/edit their own project,
    or staff/admin users.
    """
    def has_object_permission(self, request, view, obj):
        if request.user.is_staff or getattr(request.user, 'role', None) == 'ADMIN':
            return True

        project = obj if hasattr(obj, 'posted_by') else getattr(obj, 'project', None)
        if not project:
            return False

        is_owner = (
            project.posted_by == request.user or
            (hasattr(project, 'organization') and project.organization and project.organization.user == request.user)
        )
        return is_owner


class CanEditProject(BasePermission):
    """
    Allows editing only when the project is in DRAFT or DOCS_PENDING status.
    """
    def has_object_permission(self, request, view, obj):
        if request.method in SAFE_METHODS:
            return True

        if request.user.is_staff or getattr(request.user, 'role', None) == 'ADMIN':
            return True

        project = obj if hasattr(obj, 'status') else getattr(obj, 'project', None)
        if not project:
            return False

        return project.status in ['DRAFT', 'DOCS_PENDING']


class IsAdminUserOrReadOnly(BasePermission):
    """
    Allows read-only access for anyone, and write/verify access for Admin users.
    """
    def has_permission(self, request, view):
        if request.method in SAFE_METHODS:
            return True
        return bool(
            request.user and
            request.user.is_authenticated and
            (request.user.is_staff or getattr(request.user, 'role', None) == 'ADMIN')
        )


class IsApprovedNGOOwner(BasePermission):
    """
    Permission class that grants access ONLY to authenticated users who own
    an NGOProfile with status == 'APPROVED', is_active == True, and is_public == True.
    """
    def has_permission(self, request, view):
        from rest_framework.exceptions import PermissionDenied
        from django.utils.translation import gettext_lazy as _
        from ngo.models import NGOProfile

        if not (request.user and request.user.is_authenticated):
            return False

        if getattr(request.user, 'role', None) != 'NGO':
            return False

        try:
            profile = request.user.ngo_profile
        except NGOProfile.DoesNotExist:
            raise PermissionDenied(_('NGO Profile does not exist.'))

        if profile.status != NGOProfile.Status.APPROVED:
            raise PermissionDenied(
                _(f'Only approved NGOs can manage campaigns. Current status is {profile.status}.')
            )

        if not (profile.is_active and profile.is_public):
            raise PermissionDenied(_('NGO Profile is not currently active and public.'))

        return True

    def has_object_permission(self, request, view, obj):
        if not self.has_permission(request, view):
            return False
        ngo = request.user.ngo_profile
        if hasattr(obj, 'organization'):
            return obj.organization == ngo
        if hasattr(obj, 'project') and hasattr(obj.project, 'organization'):
            return obj.project.organization == ngo
        if hasattr(obj, 'milestone') and hasattr(obj.milestone, 'project') and hasattr(obj.milestone.project, 'organization'):
            return obj.milestone.project.organization == ngo
        if hasattr(obj, 'ngo'):
            return obj.ngo == ngo
        if hasattr(obj, 'campaign') and hasattr(obj.campaign, 'ngo'):
            return obj.campaign.ngo == ngo
        if hasattr(obj, 'milestone') and hasattr(obj.milestone, 'campaign'):
            return obj.milestone.campaign.ngo == ngo
        return False

