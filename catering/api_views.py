"""
API REST de Sabores del Valle con Django REST Framework (vistas basadas en funciones con @api_view).

Endpoints:
    GET    /api/                      -> raíz con enlaces a los recursos
    GET    /api/tipos-menu/           -> lista de tipos de menú
    GET    /api/servicios/            -> lista de servicios      (Read)
    POST   /api/servicios/            -> crea un servicio        (Create)
    GET    /api/servicios/<id>/       -> detalle de un servicio  (Read)
    PUT    /api/servicios/<id>/       -> actualización completa  (Update)
    PATCH  /api/servicios/<id>/       -> actualización parcial   (Update)
    DELETE /api/servicios/<id>/       -> elimina el servicio     (Delete)

Autenticación JWT:
    POST   /api/token/                -> entrega access y refresh token (usuario + contraseña)
    POST   /api/token/refresh/        -> entrega un access token nuevo usando el refresh

"""
from django.db.models import Q
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes  # noqa: F401
from rest_framework.permissions import IsAuthenticated  # noqa: F401
from rest_framework.response import Response
from rest_framework.reverse import reverse

from .models import ServicioCatering, TipoMenu
from .permissions import PermisoServicioCatering  # noqa: F401
from .serializers import ServicioCateringSerializer, TipoMenuSerializer
from .utils import normalizar


@api_view(['GET'])
def api_raiz(request, format=None):
    """Punto de entrada de la API con enlaces navegables."""
    return Response({
        'servicios': reverse('api:servicio_lista', request=request, format=format),
        'tipos_menu': reverse('api:tipo_menu_lista', request=request, format=format),
    })


@api_view(['GET'])
def tipo_menu_lista(request):
    """GET: tipos de menú vigentes."""
    tipos = TipoMenu.objects.filter(activo=True)
    serializer = TipoMenuSerializer(tipos, many=True)
    return Response(serializer.data)


@api_view(['GET', 'POST'])
# @permission_classes([IsAuthenticated])                            # solo autenticación
# @permission_classes([IsAuthenticated, PermisoServicioCatering])   # autenticación + permisos del grupo
def servicio_lista(request):
    """
    GET  -> lista de servicios. Filtros opcionales: ?q=texto  ?tipo=<id>  ?activo=true|false
    POST -> crea un servicio (JSON o multipart si se envía imagen).
    """
    if request.method == 'GET':
        servicios = ServicioCatering.objects.select_related('tipo_menu').order_by('codigo')

        q = request.query_params.get('q', '').strip()
        tipo = request.query_params.get('tipo', '')
        activo = request.query_params.get('activo', '').lower()

        if q:
            servicios = servicios.filter(
                Q(nombre__icontains=q) | Q(codigo__icontains=q)
                | Q(texto_busqueda__contains=normalizar(q))
            )
        if tipo.isdigit():
            servicios = servicios.filter(tipo_menu_id=int(tipo))
        if activo in ('true', 'false'):
            servicios = servicios.filter(activo=(activo == 'true'))

        serializer = ServicioCateringSerializer(servicios, many=True, context={'request': request})
        return Response(serializer.data)

    # POST
    serializer = ServicioCateringSerializer(data=request.data, context={'request': request})
    if serializer.is_valid():
        serializer.save()
        return Response(serializer.data, status=status.HTTP_201_CREATED)
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@api_view(['GET', 'PUT', 'PATCH', 'DELETE'])
# @permission_classes([IsAuthenticated])                            # solo autenticación
# @permission_classes([IsAuthenticated, PermisoServicioCatering])   # autenticación + permisos del grupo
def servicio_detalle(request, pk):
    """GET detalle · PUT actualización completa · PATCH parcial · DELETE eliminación."""
    try:
        servicio = ServicioCatering.objects.select_related('tipo_menu').get(pk=pk)
    except ServicioCatering.DoesNotExist:
        return Response({'detail': f'No existe un servicio con id {pk}.'}, status=status.HTTP_404_NOT_FOUND)

    if request.method == 'GET':
        serializer = ServicioCateringSerializer(servicio, context={'request': request})
        return Response(serializer.data)

    if request.method in ('PUT', 'PATCH'):
        serializer = ServicioCateringSerializer(
            servicio,
            data=request.data,
            partial=(request.method == 'PATCH'),  # PATCH no exige todos los campos
            context={'request': request},
        )
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    # DELETE
    servicio.delete()
    return Response(status=status.HTTP_204_NO_CONTENT)
