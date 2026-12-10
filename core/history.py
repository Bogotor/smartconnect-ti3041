from datetime import datetime, time
from rest_framework import serializers, mixins
from rest_framework.exceptions import PermissionDenied
from rest_framework.generics import get_object_or_404
from rest_framework.pagination import PageNumberPagination
from rest_framework.response import Response
from rest_framework.viewsets import GenericViewSet
from .models import Intento
from .policies import historial_visible
from .services import registrar_intento


class IntentoInput(serializers.Serializer):
    acceso = serializers.IntegerField(min_value=1, max_value=9223372036854775807)

    def to_internal_value(self, data):
        if isinstance(data, dict):
            extras = set(data) - {'acceso'}
            if extras:
                raise serializers.ValidationError({k: 'Campo no permitido.' for k in sorted(extras)})
        return super().to_internal_value(data)


class IntentoSerializer(serializers.ModelSerializer):
    acceso = serializers.IntegerField(source='punto_id', read_only=True)

    class Meta:
        model = Intento
        fields = ['id', 'persona', 'acceso', 'terreno', 'fecha', 'resultado', 'motivo', 'medio', 'invitacion', 'solicitante', 'nombre_invitado']
        read_only_fields = fields


class FechaLimite(serializers.DateTimeField):
    def __init__(self, *args, fin_dia=False, **kwargs):
        self.fin_dia = fin_dia
        super().__init__(*args, **kwargs)

    def to_internal_value(self, value):
        if isinstance(value, str) and len(value) == 10:
            fecha = serializers.DateField().run_validation(value)
            value = datetime.combine(fecha, time.max if self.fin_dia else time.min)
        return super().to_internal_value(value)


class HistorialFilters(serializers.Serializer):
    invitacion = serializers.IntegerField(min_value=1, max_value=9223372036854775807, required=False)
    medio = serializers.ChoiceField(choices=['uid', 'movil', 'qr'], required=False)
    persona = serializers.IntegerField(min_value=1, max_value=9223372036854775807, required=False)
    acceso = serializers.IntegerField(min_value=1, max_value=9223372036854775807, required=False)
    terreno = serializers.IntegerField(min_value=1, max_value=9223372036854775807, required=False)
    resultado = serializers.ChoiceField(choices=['permitido', 'denegado'], required=False)
    fecha_desde = FechaLimite(required=False)
    fecha_hasta = FechaLimite(required=False, fin_dia=True)

    def validate(self, data):
        if 'fecha_desde' in data and 'fecha_hasta' in data and data['fecha_desde'] > data['fecha_hasta']:
            raise serializers.ValidationError('fecha_desde no puede ser posterior a fecha_hasta.')
        return data


class HistorialPagination(PageNumberPagination):
    page_size = 10


class IntentoAccesoViewSet(mixins.CreateModelMixin, mixins.ListModelMixin,
                          mixins.RetrieveModelMixin, GenericViewSet):
    queryset = Intento.objects.all()
    serializer_class = IntentoSerializer
    pagination_class = HistorialPagination
    ordering_fields = ['id', 'fecha', 'resultado', 'persona', 'medio']
    ordering = ['-fecha', '-id']

    def get_queryset(self):
        # La intersección con filtros nunca amplía el ámbito autorizado.
        qs = historial_visible(self.request.user)
        filters = HistorialFilters(data=self.request.query_params)
        filters.is_valid(raise_exception=True)
        fields = {'invitacion': 'invitacion_id', 'medio': 'medio', 'persona': 'persona_id', 'acceso': 'punto_id', 'terreno': 'terreno_id',
                  'resultado': 'resultado', 'fecha_desde': 'fecha__gte', 'fecha_hasta': 'fecha__lte'}
        qs = qs.filter(**{fields[k]: v for k, v in filters.validated_data.items()})
        return qs.order_by('-fecha', '-id')

    def get_object(self):
        obj = get_object_or_404(Intento, pk=self.kwargs['pk'])
        if not historial_visible(self.request.user).filter(pk=obj.pk).exists():
            raise PermissionDenied('Intento fuera de su ámbito.')
        return obj

    def create(self, request, *args, **kwargs):
        serializer = IntentoInput(data=request.data)
        serializer.is_valid(raise_exception=True)
        intento = registrar_intento(request.user, **serializer.validated_data)
        return Response(IntentoSerializer(intento).data, status=201)

    def update(self, request, *args, **kwargs):
        self.get_object()
        raise PermissionDenied('El historial es inmutable.')

    def partial_update(self, request, *args, **kwargs):
        return self.update(request, *args, **kwargs)

    def destroy(self, request, *args, **kwargs):
        self.get_object()
        raise PermissionDenied('El historial es inmutable.')
