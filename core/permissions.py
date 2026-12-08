from rest_framework.permissions import BasePermission
from core.models import StakeholderUser

Role = StakeholderUser.Role


class HasRole(BasePermission):
    """Autorise l'accès seulement aux utilisateurs connectés dont le rôle est dans allowed_roles."""
    allowed_roles = ()

    def has_permission(self, request, view):
        user = request.user
        return bool(user and user.is_authenticated and user.role in self.allowed_roles)


class IsCitizen(HasRole):
    allowed_roles = (Role.COOP_MEMBER,)


class IsRegionalAuditor(HasRole):
    allowed_roles = (Role.REGIONAL_AUDITOR,)


class IsNationalAdmin(HasRole):
    allowed_roles = (Role.NATIONAL_ADMIN,)


class IsAuditorOrAdmin(HasRole):
    allowed_roles = (Role.REGIONAL_AUDITOR, Role.NATIONAL_ADMIN)


class IsAgentService(HasRole):
    allowed_roles = (Role.AGENT_SERVICE,)


class IsAuditorOrAdminOrAgent(HasRole):
    allowed_roles = (Role.REGIONAL_AUDITOR, Role.NATIONAL_ADMIN, Role.AGENT_SERVICE)

# Baladiya-Trust - Technical responsibilities: Gmati Chaim
