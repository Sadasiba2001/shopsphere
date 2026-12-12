from rest_framework.permissions import BasePermission

from src.users_app.models import User


class HasRole(BasePermission):
    allowed_roles = frozenset()

    def has_permission(self, request, view):
        user = request.user
        return bool(user and user.is_authenticated and user.role in self.allowed_roles)


class IsCustomer(HasRole):
    allowed_roles = frozenset({User.Role.CUSTOMER})


class IsGuestOrCustomer(BasePermission):

    def has_permission(self, request, view):
        user = request.user
        if not (user and user.is_authenticated):
            return True
        return user.role == User.Role.CUSTOMER


class IsSeller(HasRole):
    allowed_roles = frozenset({User.Role.SELLER})


class IsAdmin(HasRole):
    allowed_roles = frozenset({User.Role.ADMIN})

    def has_permission(self, request, view):
        return super().has_permission(request, view) and request.user.is_staff
