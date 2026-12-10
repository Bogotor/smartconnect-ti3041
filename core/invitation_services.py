import hashlib
import time
from datetime import timedelta
from django.core import signing
from django.db import transaction, OperationalError, connection
from django.db.models import F
from django.utils import timezone
from rest_framework.exceptions import PermissionDenied, NotFound
from .exceptions import Conflict
from .models import Persona, PuntoAcceso, Participacion, Autorizacion, Invitacion, Intento, CambioDuracion, Terreno
from .policies import administra_terreno, persona_id


def puede_invitar_persona(pid, punto):
    if not pid:
        return False
    if punto.terreno.administrador_id == pid:
        return True
    participation = Participacion.objects.filter(persona_id=pid, tipo=Participacion.Tipo.ADMIN,
                                                  vivienda__terreno_id=punto.terreno_id)
    if punto.vivienda_id:
        participation = participation.filter(vivienda_id=punto.vivienda_id)
    return participation.exists() and Autorizacion.objects.filter(persona_id=pid, punto=punto, activa=True).exists()


def puede_invitar(user, punto):
    return user.is_superuser or puede_invitar_persona(persona_id(user), punto)


@transaction.atomic
def emitir(user, acceso, nombre_invitado):
    pid = persona_id(user)
    if pid is None:
        raise PermissionDenied('La cuenta debe tener una persona vinculada.')
    try:
        punto = PuntoAcceso.objects.select_related('terreno').get(pk=acceso)
    except PuntoAcceso.DoesNotExist as exc:
        raise NotFound('El acceso no existe.') from exc
    if not puede_invitar(user, punto):
        raise PermissionDenied('No puede autorizar invitaciones para este acceso.')
    if not punto.activo:
        raise Conflict('El acceso está deshabilitado.')
    duration = punto.terreno.duracion_invitacion_minutos
    now = timezone.now()
    return Invitacion.objects.create(solicitante_id=pid, punto=punto, terreno=punto.terreno,
                                      nombre_invitado=nombre_invitado, emitida_en=now,
                                      duracion_minutos=duration, vence_en=now + timedelta(minutes=duration))


def invitation_identity(code):
    try:
        raw = signing.Signer(salt='smartconnect.qr.v1').unsign(code)
        pk, nonce = raw.split('.', 1)
        if not pk.isdecimal() or len(pk) > 18:
            return None
        return int(pk), nonce
    except (signing.BadSignature, ValueError):
        return None


def _canjear(code, acceso):
    # La primera consulta dentro de atomic es una escritura. También serializa en SQLite,
    # donde SELECT FOR UPDATE por sí solo no bloquea filas.
    identity = invitation_identity(code)
    try:
        punto = PuntoAcceso.objects.select_related('terreno').get(pk=acceso)
    except PuntoAcceso.DoesNotExist as exc:
        raise NotFound('El acceso no existe.') from exc
    with transaction.atomic():
        inv = None
        if identity:
            pk, nonce = identity
            found = Invitacion.objects.filter(pk=pk, nonce=nonce).update(estado=F('estado'))
            if found:
                inv = Invitacion.objects.select_related('solicitante__usuario', 'terreno', 'punto__terreno').get(pk=pk)
        punto = PuntoAcceso.objects.select_for_update().select_related('terreno').get(pk=acceso)
        now = timezone.now()
        if inv is None:
            result, reason = 'denegado', 'codigo_desconocido'
        elif inv.punto_id != punto.pk or inv.terreno_id != punto.terreno_id:
            result, reason = 'denegado', 'acceso_incorrecto'
        elif not punto.activo:
            result, reason = 'denegado', 'acceso_deshabilitado'
        elif inv.estado != 'vigente':
            result, reason = 'denegado', 'invitacion_' + inv.estado
        elif inv.vence_en <= now:
            result, reason = 'denegado', 'invitacion_vencida'
        elif not (getattr(inv.solicitante.usuario, 'is_superuser', False) or puede_invitar_persona(inv.solicitante_id, punto)):
            result, reason = 'denegado', 'solicitante_sin_autoridad'
        else:
            inv.estado, inv.utilizada_en = 'utilizada', now
            inv.save(update_fields=['estado', 'utilizada_en'])
            result, reason = 'permitido', 'invitacion_vigente'
        event = Intento.objects.create(punto=punto, terreno=punto.terreno, medio='qr', resultado=result,
            motivo=reason, invitacion=inv, solicitante_id=inv.solicitante_id if inv else None,
            nombre_invitado=inv.nombre_invitado if inv else '',
            identificador_recibido='sha256:' + hashlib.sha256(code.encode()).hexdigest())
        return event, inv


def canjear(code, acceso):
    for attempt in range(8):
        try:
            return _canjear(code, acceso)
        except OperationalError as exc:
            if connection.vendor != 'sqlite' or 'locked' not in str(exc).lower() or attempt == 7:
                raise
            time.sleep(min(0.01 * 2 ** attempt, 0.2))


def bloquear_invitacion(pk):
    Invitacion.objects.filter(pk=pk).update(estado=F('estado'))
    return Invitacion.objects.select_related('terreno').get(pk=pk)


@transaction.atomic
def ajustar(user, inv, minutos):
    inv = bloquear_invitacion(inv.pk)
    if not administra_terreno(user, inv.terreno):
        raise PermissionDenied('Solo el administrador del terreno ajusta la duración.')
    if inv.estado_actual != 'vigente':
        raise Conflict('Solo se ajustan invitaciones vigentes.')
    expires = inv.emitida_en + timedelta(minutes=minutos)
    if expires <= timezone.now():
        raise Conflict('La nueva duración ya habría vencido; no se cambia la emisión.')
    anterior = inv.duracion_minutos
    inv.duracion_minutos, inv.vence_en = minutos, expires
    inv.save(update_fields=['duracion_minutos', 'vence_en'])
    CambioDuracion.objects.create(terreno=inv.terreno, invitacion=inv, actor=user, anterior=anterior, nuevo=minutos)
    return inv


@transaction.atomic
def revocar(user, inv):
    inv = bloquear_invitacion(inv.pk)
    if inv.solicitante.usuario_id != user.pk and not administra_terreno(user, inv.terreno):
        raise PermissionDenied('No puede revocar esta invitación.')
    if inv.estado == 'utilizada':
        raise Conflict('La invitación ya fue utilizada.')
    if inv.estado != 'revocada':
        inv.estado, inv.revocada_en, inv.revocada_por = 'revocada', timezone.now(), user
        inv.save(update_fields=['estado', 'revocada_en', 'revocada_por'])
    return inv


@transaction.atomic
def duracion_predeterminada(user, terreno, minutos):
    terreno = Terreno.objects.select_for_update().get(pk=terreno.pk)
    if not administra_terreno(user, terreno):
        raise PermissionDenied('No administra este terreno.')
    anterior = terreno.duracion_invitacion_minutos
    terreno.duracion_invitacion_minutos = minutos
    terreno.save(update_fields=['duracion_invitacion_minutos'])
    CambioDuracion.objects.create(terreno=terreno, actor=user, anterior=anterior, nuevo=minutos)
    return terreno
