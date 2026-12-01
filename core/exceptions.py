from django.db.models.deletion import ProtectedError
from rest_framework.exceptions import APIException
from rest_framework.views import exception_handler


class Conflict(APIException):
    status_code = 409
    default_detail = 'El registro está en uso o ya existe.'


def handler(exc, context):
    if isinstance(exc, ProtectedError):
        exc = Conflict('No se puede eliminar: existen relaciones protegidas.')
    return exception_handler(exc, context)
