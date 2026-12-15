from rest_framework.generics import get_object_or_404
from rest_framework import status
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied
from rest_framework.response import Response
from rest_framework.viewsets import ModelViewSet
from .models import Persona, Terreno, Vivienda, PuntoAcceso
from .policies import visibles, administra_terreno, administra_vivienda
from .serializers import (PersonaSerializer, TerrenoSerializer, ViviendaSerializer,
                          PuntoAccesoSerializer, AsignacionInput, ParticipacionSerializer)
from .services import asignar
from .api_support import ordenar


class ScopedViewSet(ModelViewSet):
    ordering_fields = ['id']
    def get_queryset(self):
        return visibles(self.request.user, self.queryset.model).order_by('pk')

    def get_object(self):
        # Separar objeto inexistente (404) de objeto existente sin permiso (403).
        obj = get_object_or_404(self.queryset, pk=self.kwargs['pk'])
        if not self.get_queryset().filter(pk=obj.pk).exists():
            raise PermissionDenied('Recurso fuera de su ámbito.')
        self.check_object_permissions(self.request, obj)
        return obj

    def check_write(self, instance=None, data=None, deleting=False):
        raise NotImplementedError

    def create(self, request, *args, **kwargs):
        self.check_write()
        return super().create(request, *args, **kwargs)

    def update(self, request, *args, **kwargs):
        self.check_write(self.get_object())
        return super().update(request, *args, **kwargs)

    def perform_create(self, serializer):
        self.check_write(data=serializer.validated_data)
        serializer.save()

    def perform_update(self, serializer):
        self.check_write(serializer.instance, serializer.validated_data)
        serializer.save()

    def perform_destroy(self, instance):
        self.check_write(instance, deleting=True)
        instance.delete()


class PersonaViewSet(ScopedViewSet):
    queryset = Persona.objects.all()
    serializer_class = PersonaSerializer
    ordering_fields = ['id', 'nombre', 'identificador']

    def check_write(self, instance=None, data=None, deleting=False):
        if not self.request.user.is_superuser:
            raise PermissionDenied('El directorio de personas lo administra el soporte.')


class TerrenoViewSet(ScopedViewSet):
    queryset = Terreno.objects.all()
    serializer_class = TerrenoSerializer
    ordering_fields = ['id', 'nombre', 'administrador']

    @action(detail=True, methods=['patch'], url_path='duracion-invitaciones')
    def duracion_invitaciones(self, request, pk=None):
        from .final_api import DuracionInput
        from .invitation_services import duracion_predeterminada
        terreno = self.get_object()
        body = DuracionInput(data=request.data); body.is_valid(raise_exception=True)
        terreno = duracion_predeterminada(request.user, terreno, body.validated_data['duracion_minutos'])
        return Response(self.get_serializer(terreno).data)


    def check_write(self, instance=None, data=None, deleting=False):
        user = self.request.user
        if user.is_superuser:
            return
        if not instance or deleting or not administra_terreno(user, instance):
            raise PermissionDenied('No puede realizar esta operación sobre el terreno.')
        if data and 'administrador' in data and data['administrador'].pk != instance.administrador_id:
            raise PermissionDenied('Solo soporte puede cambiar al administrador.')


class InfraestructuraViewSet(ScopedViewSet):
    def check_write(self, instance=None, data=None, deleting=False):
        user = self.request.user
        if user.is_superuser:
            return
        if instance and not administra_terreno(user, instance.terreno):
            raise PermissionDenied('No administra el terreno de origen.')
        if data and 'terreno' in data and not administra_terreno(user, data['terreno']):
            raise PermissionDenied('No administra el terreno de destino.')
        if not instance and not data and not Terreno.objects.filter(administrador__usuario=user).exists():
            raise PermissionDenied('No administra ningún terreno.')


class ViviendaViewSet(InfraestructuraViewSet):
    queryset = Vivienda.objects.select_related('terreno').all()
    serializer_class = ViviendaSerializer
    ordering_fields = ['id', 'codigo', 'terreno', 'tipo']

    @action(detail=True, methods=['post'], url_path='asignar-persona')
    def asignar_persona(self, request, pk=None):
        vivienda = self.get_object()
        serializer = AsignacionInput(data=request.data)
        serializer.is_valid(raise_exception=True)
        participacion = asignar(request.user, vivienda, **serializer.validated_data)
        return Response(ParticipacionSerializer(participacion).data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=['get'])
    def participantes(self, request, pk=None):
        vivienda = self.get_object()
        if not administra_vivienda(request.user, vivienda):
            raise PermissionDenied('Solo quien administra puede consultar los participantes.')
        qs = ordenar(request, vivienda.participaciones.all(), ['id', 'tipo', 'persona', 'creada'])
        page = self.paginate_queryset(qs)
        return self.get_paginated_response(ParticipacionSerializer(page, many=True).data)


class PuntoAccesoViewSet(InfraestructuraViewSet):
    queryset = PuntoAcceso.objects.select_related('terreno', 'vivienda').all()
    serializer_class = PuntoAccesoSerializer
    ordering_fields = ['id', 'nombre', 'terreno', 'activo']
