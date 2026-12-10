from django.contrib.auth.hashers import check_password
from rest_framework.authentication import BaseAuthentication, get_authorization_header
from rest_framework.exceptions import AuthenticationFailed
from .models import Dispositivo


class DeviceAuthentication(BaseAuthentication):
    def authenticate_header(self, request):
        return 'Device'

    def authenticate(self, request):
        parts = get_authorization_header(request).split()
        if not parts:
            return None
        if len(parts) != 2 or parts[0] != b'Device':
            raise AuthenticationFailed('Se requiere credencial de lector.')
        try:
            pk, secret = parts[1].decode().split('.', 1)
            if not pk.isdecimal() or len(pk) > 18 or not secret or len(secret) > 128:
                raise ValueError
            device = Dispositivo.objects.select_related('punto').get(pk=pk, activo=True)
        except (ValueError, UnicodeError, Dispositivo.DoesNotExist):
            raise AuthenticationFailed('Credencial de lector inválida.')
        if not check_password(secret, device.clave_hash):
            raise AuthenticationFailed('Credencial de lector inválida.')
        return device, device
