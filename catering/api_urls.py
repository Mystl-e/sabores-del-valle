from django.urls import path

from . import api_views

app_name = 'api'

urlpatterns = [
    path('', api_views.api_raiz, name='raiz'),
    path('tipos-menu/', api_views.tipo_menu_lista, name='tipo_menu_lista'),
    path('servicios/', api_views.servicio_lista, name='servicio_lista'),
    path('servicios/<int:pk>/', api_views.servicio_detalle, name='servicio_detalle'),
]
