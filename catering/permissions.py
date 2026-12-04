from rest_framework.permissions import SAFE_METHODS, BasePermission

# Qué permiso de Django exige cada verbo HTTP
PERMISO_POR_METODO = {
    'POST': 'add',
    'PUT': 'change',
    'PATCH': 'change',
    'DELETE': 'delete',
}


class PermisoServicioCatering(BasePermission):
    """
    Restricción por grupo para la API de servicios (funciona con vistas @api_view).

    - GET / HEAD / OPTIONS: cualquier usuario autenticado.
    - POST, PUT, PATCH, DELETE: el usuario debe tener el permiso de Django correspondiente
      (por ejemplo catering.delete_serviciocatering), ya sea directo o heredado de su grupo.

    Así, el grupo "Coordinadores de eventos" puede crear y editar, pero un DELETE responde 403.
    """

    message = 'Tu grupo no tiene permiso para realizar esta acción sobre los servicios.'

    def has_permission(self, request, view):
        if not (request.user and request.user.is_authenticated):
            return False
        if request.method in SAFE_METHODS:
            return True
        accion = PERMISO_POR_METODO.get(request.method)
        return bool(accion) and request.user.has_perm(f'catering.{accion}_serviciocatering')
