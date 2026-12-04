from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/', include('catering.api_urls')),
    path('api-auth/', include('rest_framework.urls')),  # login/logout de la interfaz web de DRF
    path('cuentas/', include('usuarios.urls')),
    path('', include('catering.urls')),
]

# Solo en desarrollo: sirve los archivos subidos (MEDIA)
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
