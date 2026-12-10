from django.db import transaction, IntegrityError
from rest_framework.exceptions import PermissionDenied, NotFound
from .exceptions import Conflict
from .models import Persona, Participacion, Vivienda, PuntoAcceso, Autorizacion, Intento, Credencial
from django.conf import settings
from .policies import administra_terreno, administra_vivienda, visibles, persona_id


@transaction.atomic
def registrar_intento(user, acceso):
    pid = persona_id(user)
    if pid is None:
        raise PermissionDenied('La cuenta debe estar vinculada a una persona.')
    try:
        punto = PuntoAcceso.objects.select_for_update().get(pk=acceso)
    except PuntoAcceso.DoesNotExist as exc:
        raise NotFound('El acceso solicitado no existe.') from exc
    if not settings.SIMULAR_CERCANIA:
        resultado, motivo = 'denegado', 'fuera_de_proximidad_simulada'
    elif not punto.activo:
        resultado, motivo = 'denegado', 'acceso_deshabilitado'
    elif not Autorizacion.objects.filter(persona_id=pid, punto=punto, activa=True).exists():
        resultado, motivo = 'denegado', 'sin_autorizacion_activa'
    else:
        resultado, motivo = 'permitido', 'autorizacion_activa'
    return Intento.objects.create(persona_id=pid, punto=punto, terreno_id=punto.terreno_id,
                                  medio='movil', resultado=resultado, motivo=motivo)


def asignar(user, vivienda, persona, tipo):
    # Las comprobaciones de autoridad se repiten aquí para que no dependan de la vista.
    try:
        with transaction.atomic():
            vivienda = Vivienda.objects.select_for_update().select_related('terreno').get(pk=vivienda.pk)
            if not administra_vivienda(user, vivienda):
                raise PermissionDenied('No administra esta vivienda.')
            if tipo == Participacion.Tipo.ADMIN and not administra_terreno(user, vivienda.terreno):
                raise PermissionDenied('Solo el administrador del terreno puede conceder este rol.')
            if not visibles(user, Persona).filter(pk=persona.pk).exists():
                raise PermissionDenied('La persona destino está fuera de su ámbito.')
            if Participacion.objects.filter(persona=persona, vivienda=vivienda).exists():
                raise Conflict('La persona ya está asignada a esta vivienda.')
            return Participacion.objects.create(persona=persona, vivienda=vivienda, tipo=tipo, asignada_por=user)
    except IntegrityError as exc:
        # La restricción única es la última defensa frente a peticiones concurrentes.
        raise Conflict('La asignación no pudo guardarse por conflicto de integridad.') from exc


@transaction.atomic
def registrar_uid(device, acceso, uid):
    if device.punto_id != acceso:
        raise PermissionDenied('El lector no pertenece al acceso solicitado.')
    punto = PuntoAcceso.objects.get(pk=acceso)
    credential = Credencial.objects.filter(uid=uid).first()
    pid = credential.persona_id if credential else None
    if not punto.activo:
        resultado, motivo = 'denegado', 'acceso_deshabilitado'
    elif not credential:
        resultado, motivo = 'denegado', 'uid_desconocido'
    elif not credential.activa:
        resultado, motivo = 'denegado', 'credencial_bloqueada'
    elif not Autorizacion.objects.filter(persona_id=pid, punto=punto, activa=True).exists():
        resultado, motivo = 'denegado', 'sin_autorizacion_activa'
    else:
        resultado, motivo = 'permitido', 'autorizacion_activa'
    return Intento.objects.create(persona_id=pid, credencial=credential, punto=punto, terreno=punto.terreno,
                                  identificador_recibido=uid, medio='uid', resultado=resultado, motivo=motivo)
