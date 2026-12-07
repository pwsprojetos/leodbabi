from rest_framework.permissions import BasePermission, SAFE_METHODS


class IsManagerForWrites(BasePermission):
    message = "Somente gerente ou master pode alterar este recurso."

    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated and (request.method in SAFE_METHODS or request.user.perfil in {"master", "gerente"}))
