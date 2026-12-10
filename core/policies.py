from django.db.models import Q
from .models import Persona, Terreno, Vivienda, PuntoAcceso, Participacion, Intento


def persona_id(user):
    return getattr(getattr(user, 'persona', None), 'pk', None)


def administra_terreno(user, terreno):
    return user.is_superuser or terreno.administrador_id == persona_id(user) and persona_id(user) is not None


def administra_vivienda(user, vivienda):
    return administra_terreno(user, vivienda.terreno) or Participacion.objects.filter(
        vivienda=vivienda, persona_id=persona_id(user), tipo=Participacion.Tipo.ADMIN).exists()


def historial_visible(user):
    if user.is_superuser:
        return Intento.objects.all()
    pid = persona_id(user)
    if pid is None:
        return Intento.objects.none()
    return Intento.objects.filter(Q(persona_id=pid) | Q(solicitante_id=pid) | Q(terreno__administrador_id=pid))


def visibles(user, model):
    if user.is_superuser:
        return model.objects.all()
    pid = persona_id(user)
    if pid is None:
        return model.objects.none()
    lectura = Q(administrador_id=pid)
    if user.groups.filter(name='Operador').exists():
        lectura |= Q(trabajos__persona_id=pid, trabajos__activo=True) | Q(viviendas__participaciones__persona_id=pid)
    terrenos = Terreno.objects.filter(lectura).values('pk')
    viviendas_admin = Participacion.objects.filter(persona_id=pid, tipo=Participacion.Tipo.ADMIN).values('vivienda_id')
    if model is Terreno:
        q = Q(pk__in=terrenos) | Q(viviendas__participaciones__persona_id=pid) | Q(trabajos__persona_id=pid, trabajos__activo=True)
    elif model is Vivienda:
        q = Q(terreno_id__in=terrenos) | Q(participaciones__persona_id=pid)
    elif model is Persona:
        q = Q(pk=pid) | Q(participaciones__vivienda__terreno_id__in=terrenos) | Q(participaciones__vivienda_id__in=viviendas_admin) | Q(trabajos__terreno_id__in=terrenos, trabajos__activo=True)
    elif model is PuntoAcceso:
        q = Q(terreno_id__in=terrenos) | Q(autorizaciones__persona_id=pid, autorizaciones__activa=True)
    else:
        raise ValueError('Modelo no soportado')
    return model.objects.filter(q).distinct()
