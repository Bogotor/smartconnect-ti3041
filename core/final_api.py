import secrets
from django.contrib.auth.hashers import make_password
from django.db.models import Q
from django.http import HttpResponse
from django.shortcuts import get_object_or_404
from rest_framework import serializers, mixins
from rest_framework.decorators import action, api_view, permission_classes, authentication_classes
from rest_framework.exceptions import PermissionDenied
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.viewsets import ModelViewSet, ReadOnlyModelViewSet, GenericViewSet
from rest_framework.throttling import SimpleRateThrottle
from .api_support import StrictInput
from .device_auth import DeviceAuthentication
from .history import IntentoInput, IntentoSerializer
from .models import Persona, Terreno, PuntoAcceso, Invitacion, CambioDuracion, Credencial, Autorizacion, Dispositivo
from .policies import persona_id, administra_terreno, visibles
from .invitation_services import emitir, ajustar, revocar, duracion_predeterminada
from .services import registrar_uid, registrar_intento


class DuracionInput(StrictInput, serializers.Serializer):
    duracion_minutos = serializers.IntegerField(min_value=1, max_value=1440)


class InvitacionInput(StrictInput, serializers.Serializer):
    nombre_invitado = serializers.CharField(min_length=3, max_length=120)
    acceso = serializers.IntegerField(min_value=1, max_value=9223372036854775807)


class InvitacionSerializer(serializers.ModelSerializer):
    acceso = serializers.IntegerField(source='punto_id', read_only=True)
    estado = serializers.CharField(source='estado_actual', read_only=True)
    codigo_qr = serializers.CharField(read_only=True)
    link_qr = serializers.SerializerMethodField()

    def get_link_qr(self, obj):
        return self.context['request'].build_absolute_uri(f'/api/invitaciones/{obj.pk}/qr/')

    class Meta:
        model = Invitacion
        fields = ['id', 'nombre_invitado', 'acceso', 'terreno', 'solicitante', 'emitida_en',
                  'duracion_minutos', 'vence_en', 'estado', 'codigo_qr', 'link_qr']
        read_only_fields = fields


class InvitacionViewSet(mixins.CreateModelMixin, mixins.ListModelMixin, mixins.RetrieveModelMixin,
                        GenericViewSet):
    queryset = Invitacion.objects.all()
    serializer_class = InvitacionSerializer
    ordering_fields = ['id', 'emitida_en', 'vence_en', 'nombre_invitado']
    ordering = ['-emitida_en', '-id']

    def get_queryset(self):
        qs = Invitacion.objects.select_related('punto', 'terreno')
        if self.request.user.is_superuser:
            return qs
        pid = persona_id(self.request.user)
        return qs.filter(Q(solicitante_id=pid) | Q(terreno__administrador_id=pid)) if pid else qs.none()

    def get_object(self):
        from rest_framework.generics import get_object_or_404
        obj = get_object_or_404(Invitacion, pk=self.kwargs['pk'])
        if not self.get_queryset().filter(pk=obj.pk).exists():
            raise PermissionDenied('Invitación fuera de su ámbito.')
        return obj

    def create(self, request, *args, **kwargs):
        body = InvitacionInput(data=request.data); body.is_valid(raise_exception=True)
        inv = emitir(request.user, **body.validated_data)
        return Response(self.get_serializer(inv).data, status=201, headers={'Cache-Control': 'no-store'})

    @action(detail=True, methods=['get'])
    def qr(self, request, pk=None):
        import qrcode
        import qrcode.image.svg
        inv = self.get_object()
        image = qrcode.make(inv.codigo_qr, image_factory=qrcode.image.svg.SvgPathImage)
        response = HttpResponse(image.to_string(), content_type='image/svg+xml')
        response['Cache-Control'] = 'no-store'
        response['X-Content-Type-Options'] = 'nosniff'
        return response

    @action(detail=True, methods=['post'], url_path='ajustar-duracion')
    def ajustar_duracion(self, request, pk=None):
        inv = self.get_object()
        body = DuracionInput(data=request.data); body.is_valid(raise_exception=True)
        return Response(self.get_serializer(ajustar(request.user, inv, body.validated_data['duracion_minutos'])).data)

    @action(detail=True, methods=['post'])
    def revocar(self, request, pk=None):
        return Response(self.get_serializer(revocar(request.user, self.get_object())).data)


class CanjeInput(StrictInput, serializers.Serializer):
    codigo_qr = serializers.CharField(max_length=512, trim_whitespace=False)
    acceso = serializers.IntegerField(min_value=1, max_value=9223372036854775807)


class PublicQRThrottle(SimpleRateThrottle):
    scope = 'qr_publico'

    def get_cache_key(self, request, view):
        # No confiar en X-Forwarded-For enviado arbitrariamente por el cliente.
        return self.cache_format % {'scope': self.scope, 'ident': request.META.get('REMOTE_ADDR', 'unknown')}


class CanjeView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]
    throttle_classes = [PublicQRThrottle]

    def post(self, request):
        from .invitation_services import canjear
        body = CanjeInput(data=request.data); body.is_valid(raise_exception=True)
        event, inv = canjear(body.validated_data['codigo_qr'], body.validated_data['acceso'])
        data = {'intento_id': event.pk, 'resultado': event.resultado, 'motivo': event.motivo}
        if event.resultado == 'permitido':
            data.update(persona={'nombre': inv.nombre_invitado, 'tipo': 'invitado'},
                        acceso={'id': event.punto_id, 'nombre': event.punto.nombre}, invitacion_estado='utilizada')
        return Response(data, status=201, headers={'Cache-Control': 'no-store'})


class UIDInput(StrictInput, serializers.Serializer):
    acceso = serializers.IntegerField(min_value=1, max_value=9223372036854775807)
    uid = serializers.CharField(max_length=100)


class UIDView(APIView):
    authentication_classes = [DeviceAuthentication]

    def post(self, request):
        body = UIDInput(data=request.data); body.is_valid(raise_exception=True)
        return Response(IntentoSerializer(registrar_uid(request.auth, **body.validated_data)).data, status=201)


class MovilView(APIView):
    def post(self, request):
        body = IntentoInput(data=request.data); body.is_valid(raise_exception=True)
        return Response(IntentoSerializer(registrar_intento(request.user, **body.validated_data)).data, status=201)


class CambioDuracionSerializer(serializers.ModelSerializer):
    class Meta:
        model = CambioDuracion
        fields = ['id', 'terreno', 'invitacion', 'actor', 'anterior', 'nuevo', 'fecha']
        read_only_fields = fields


class CambioDuracionViewSet(ReadOnlyModelViewSet):
    serializer_class = CambioDuracionSerializer
    queryset = CambioDuracion.objects.all()
    ordering_fields = ['id', 'fecha', 'anterior', 'nuevo']
    ordering = ['-fecha', '-id']

    def get_queryset(self):
        return self.queryset if self.request.user.is_superuser else self.queryset.filter(terreno__administrador__usuario=self.request.user)

    def get_object(self):
        from rest_framework.generics import get_object_or_404
        obj = get_object_or_404(CambioDuracion, pk=self.kwargs['pk'])
        if not self.get_queryset().filter(pk=obj.pk).exists():
            raise PermissionDenied('Auditoría fuera de su ámbito.')
        return obj


class CredencialSerializer(StrictInput, serializers.ModelSerializer):
    class Meta:
        model = Credencial
        fields = ['id', 'uid', 'persona', 'activa']


class AutorizacionSerializer(StrictInput, serializers.ModelSerializer):
    class Meta:
        model = Autorizacion
        fields = ['id', 'persona', 'punto', 'activa']


class DispositivoSerializer(StrictInput, serializers.ModelSerializer):
    nombre = serializers.CharField(min_length=3, max_length=100)
    class Meta:
        model = Dispositivo
        fields = ['id', 'nombre', 'punto', 'activo']


class GestionViewSet(ModelViewSet):
    ordering_fields = ['id']

    def get_queryset(self):
        user = self.request.user
        if user.is_superuser:
            return self.queryset
        if self.queryset.model is Credencial:
            return self.queryset.filter(persona__usuario=user)
        if self.queryset.model is Autorizacion:
            return self.queryset.filter(Q(persona__usuario=user) | Q(punto__terreno__administrador__usuario=user))
        return self.queryset.filter(punto__terreno__administrador__usuario=user)

    def get_object(self):
        from rest_framework.generics import get_object_or_404
        obj = get_object_or_404(self.queryset, pk=self.kwargs['pk'])
        if not self.get_queryset().filter(pk=obj.pk).exists():
            raise PermissionDenied('Recurso fuera de su ámbito.')
        return obj

    def _write(self, data, instance=None):
        u = self.request.user
        if self.queryset.model is Credencial:
            if not u.is_superuser:
                raise PermissionDenied('Solo soporte administra credenciales.')
            return
        if instance and not administra_terreno(u, instance.punto.terreno):
            raise PermissionDenied('No administra el terreno de origen.')
        punto = data.get('punto', getattr(instance, 'punto', None))
        if punto is None or not administra_terreno(u, punto.terreno):
            raise PermissionDenied('No administra este acceso.')
        if self.queryset.model is Autorizacion:
            persona = data.get('persona', getattr(instance, 'persona', None))
            if not (punto.terreno.administrador_id == persona.pk or
                    persona.participaciones.filter(vivienda__terreno=punto.terreno).exists() or
                    persona.trabajos.filter(terreno=punto.terreno, activo=True).exists()):
                raise serializers.ValidationError('La persona debe estar vinculada al terreno.')

    def perform_create(self, serializer):
        self._write(serializer.validated_data)
        serializer.save()

    def perform_update(self, serializer):
        self._write(serializer.validated_data, serializer.instance)
        serializer.save()

    def perform_destroy(self, instance):
        self._write({}, instance)
        instance.delete()


class CredencialViewSet(GestionViewSet):
    queryset = Credencial.objects.all()
    serializer_class = CredencialSerializer
    ordering_fields = ['id', 'uid', 'persona', 'activa']


class AutorizacionViewSet(GestionViewSet):
    queryset = Autorizacion.objects.all()
    serializer_class = AutorizacionSerializer
    ordering_fields = ['id', 'persona', 'punto', 'activa']


class DispositivoViewSet(GestionViewSet):
    queryset = Dispositivo.objects.all()
    serializer_class = DispositivoSerializer
    ordering_fields = ['id', 'nombre', 'punto', 'activo']

    def create(self, request, *args, **kwargs):
        body = self.get_serializer(data=request.data); body.is_valid(raise_exception=True)
        self._write(body.validated_data)
        secret = secrets.token_urlsafe(32)
        device = body.save(clave_hash=make_password(secret))
        return Response(dict(self.get_serializer(device).data, credencial_dispositivo=f'{device.pk}.{secret}'), status=201,
                        headers={'Cache-Control': 'no-store'})

    @action(detail=True, methods=['post'], url_path='rotar-clave')
    def rotar_clave(self, request, pk=None):
        device = self.get_object(); self._write({}, device)
        secret = secrets.token_urlsafe(32)
        device.clave_hash = make_password(secret); device.save(update_fields=['clave_hash'])
        return Response({'id': device.pk, 'credencial_dispositivo': f'{device.pk}.{secret}'}, headers={'Cache-Control': 'no-store'})


@api_view(['GET'])
@authentication_classes([])
@permission_classes([AllowAny])
def info(request):
    from django.conf import settings
    return Response({'autor': [settings.PROJECT_AUTHOR], 'asignatura': 'Programación Back End',
                     'proyecto': 'SmartConnect', 'descripcion': 'Control de accesos simulado por UID, móvil e invitaciones QR.', 'version': '1.0'})
