import re

from rest_framework import serializers

from .models import ServicioCatering, TipoMenu


class TipoMenuSerializer(serializers.ModelSerializer):
    """Entidad de contexto (solo lectura en la API, útil para listas desplegables)."""

    class Meta:
        model = TipoMenu
        fields = ['id', 'nombre', 'descripcion', 'activo']


class ServicioCateringSerializer(serializers.ModelSerializer):
    """Convierte ServicioCatering <-> JSON y valida los datos que llegan a la API."""

    # Campos de solo lectura que hacen la respuesta más legible
    tipo_menu_nombre = serializers.CharField(source='tipo_menu.nombre', read_only=True)
    estado_display = serializers.CharField(source='get_estado_display', read_only=True)

    class Meta:
        model = ServicioCatering
        fields = [
            'id', 'codigo', 'slug', 'nombre', 'descripcion', 'incluye',
            'tipo_menu', 'tipo_menu_nombre',
            'precio_por_persona', 'minimo_invitados', 'maximo_invitados',
            'estado', 'estado_display', 'imagen', 'activo',
            'creado', 'actualizado',
        ]
        read_only_fields = ['slug', 'creado', 'actualizado']
        extra_kwargs = {
            # La validación de unicidad se hace en validate_codigo (después de pasar a mayúsculas)
            'codigo': {'validators': []},
            'imagen': {'required': False, 'allow_null': True},
        }

    def validate_codigo(self, valor):
        """Formato AAA-000 y único (excluyendo el propio registro al actualizar)."""
        codigo = valor.strip().upper()
        if not re.fullmatch(r'[A-Z]{3}-\d{3}', codigo):
            raise serializers.ValidationError('El código debe tener el formato AAA-000 (ej: CAT-011).')
        existe = ServicioCatering.objects.filter(codigo=codigo)
        if self.instance is not None:
            existe = existe.exclude(pk=self.instance.pk)
        if existe.exists():
            raise serializers.ValidationError(f'Ya existe un servicio con el código {codigo}.')
        return codigo

    def validate_tipo_menu(self, tipo):
        if not tipo.activo:
            raise serializers.ValidationError('El tipo de menú seleccionado no está vigente.')
        return tipo

    def validate(self, datos):
        """Validación cruzada: el máximo no puede ser menor al mínimo (también en PATCH parcial)."""
        minimo = datos.get('minimo_invitados', getattr(self.instance, 'minimo_invitados', None))
        maximo = datos.get('maximo_invitados', getattr(self.instance, 'maximo_invitados', None))
        if minimo and maximo and maximo < minimo:
            raise serializers.ValidationError({
                'maximo_invitados': 'El máximo de invitados no puede ser menor al mínimo.'
            })
        return datos
