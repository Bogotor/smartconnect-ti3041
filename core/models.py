from django.conf import settings
from django.db import models
from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator, MaxValueValidator, MinLengthValidator
from django.core import signing
from django.utils import timezone
import secrets

def nuevo_nonce():
    return secrets.token_urlsafe(32)


class Persona(models.Model):
    identificador = models.CharField(max_length=30, unique=True)
    nombre = models.CharField(max_length=120, validators=[MinLengthValidator(3)])
    email = models.EmailField(blank=True)
    usuario = models.OneToOneField(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name='persona')

    def __str__(self):
        return self.nombre


class Terreno(models.Model):
    nombre = models.CharField(max_length=100, validators=[MinLengthValidator(3)])
    direccion = models.CharField(max_length=200)
    duracion_invitacion_minutos = models.PositiveIntegerField(default=30, validators=[MinValueValidator(1), MaxValueValidator(1440)])
    administrador = models.ForeignKey(Persona, on_delete=models.PROTECT, related_name='terrenos_administrados')


class Vivienda(models.Model):
    terreno = models.ForeignKey(Terreno, on_delete=models.PROTECT, related_name='viviendas')
    codigo = models.CharField(max_length=30)
    tipo = models.CharField(max_length=15, choices=[('casa', 'Casa'), ('departamento', 'Departamento')])

    class Meta:
        constraints = [models.UniqueConstraint(fields=['terreno', 'codigo'], name='vivienda_codigo_por_terreno')]


class Participacion(models.Model):
    class Tipo(models.TextChoices):
        ADMIN = 'propietario_administrador', 'Propietario administrador'
        PROPIETARIO = 'propietario', 'Propietario'
        ARRENDATARIO = 'arrendatario', 'Arrendatario'
        CONVIVIENTE = 'conviviente', 'Conviviente'
    persona = models.ForeignKey(Persona, on_delete=models.PROTECT, related_name='participaciones')
    vivienda = models.ForeignKey(Vivienda, on_delete=models.PROTECT, related_name='participaciones')
    tipo = models.CharField(max_length=30, choices=Tipo.choices)
    asignada_por = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True)
    creada = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=['persona', 'vivienda'], name='participacion_unica')]


class Trabajo(models.Model):
    persona = models.ForeignKey(Persona, on_delete=models.PROTECT, related_name='trabajos')
    terreno = models.ForeignKey(Terreno, on_delete=models.PROTECT, related_name='trabajos')
    funcion = models.CharField(max_length=100)
    activo = models.BooleanField(default=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=['persona', 'terreno'], name='trabajo_unico')]


class PuntoAcceso(models.Model):
    terreno = models.ForeignKey(Terreno, on_delete=models.PROTECT, related_name='puntos')
    vivienda = models.ForeignKey(Vivienda, on_delete=models.PROTECT, null=True, blank=True, related_name='puntos')
    nombre = models.CharField(max_length=100, validators=[MinLengthValidator(3)])
    activo = models.BooleanField(default=True)

    def clean(self):
        if self.vivienda_id and self.vivienda.terreno_id != self.terreno_id:
            raise ValidationError({'vivienda': 'Debe pertenecer al mismo terreno.'})


class Credencial(models.Model):
    uid = models.CharField(max_length=100, unique=True)
    persona = models.ForeignKey(Persona, on_delete=models.PROTECT, related_name='credenciales')
    activa = models.BooleanField(default=True)


class Autorizacion(models.Model):
    persona = models.ForeignKey(Persona, on_delete=models.PROTECT, related_name='autorizaciones')
    punto = models.ForeignKey(PuntoAcceso, on_delete=models.PROTECT, related_name='autorizaciones')
    activa = models.BooleanField(default=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=['persona', 'punto'], name='autorizacion_unica')]


class Intento(models.Model):
    persona = models.ForeignKey(Persona, on_delete=models.PROTECT, null=True, blank=True)
    credencial = models.ForeignKey(Credencial, on_delete=models.PROTECT, null=True, blank=True)
    punto = models.ForeignKey(PuntoAcceso, on_delete=models.PROTECT)
    terreno = models.ForeignKey(Terreno, on_delete=models.PROTECT, related_name='intentos')
    invitacion = models.ForeignKey('Invitacion', on_delete=models.PROTECT, null=True, blank=True, related_name='intentos')
    solicitante = models.ForeignKey(Persona, on_delete=models.PROTECT, null=True, blank=True, related_name='intentos_invitados')
    nombre_invitado = models.CharField(max_length=120, blank=True)
    identificador_recibido = models.CharField(max_length=100, blank=True)
    medio = models.CharField(max_length=10, choices=[('uid', 'UID'), ('movil', 'Móvil'), ('qr', 'QR')])
    resultado = models.CharField(max_length=10, choices=[('permitido', 'Permitido'), ('denegado', 'Denegado')])
    motivo = models.CharField(max_length=200)
    fecha = models.DateTimeField(auto_now_add=True)

    class Meta:
        indexes = [models.Index(fields=['punto', 'fecha']), models.Index(fields=['persona', 'fecha']),
                   models.Index(fields=['terreno', 'fecha'], name='intento_terreno_fecha'),
                   models.Index(fields=['-fecha', '-id'], name='intento_fecha_id_desc')]


class Confirmacion(models.Model):
    intento = models.ForeignKey(Intento, on_delete=models.PROTECT, related_name='confirmaciones')
    abierto = models.BooleanField()
    fecha = models.DateTimeField(auto_now_add=True)
    detalle = models.CharField(max_length=200, blank=True)


class Dispositivo(models.Model):
    nombre = models.CharField(max_length=100, validators=[MinLengthValidator(3)])
    punto = models.ForeignKey(PuntoAcceso, on_delete=models.PROTECT, related_name='dispositivos')
    clave_hash = models.CharField(max_length=256, editable=False)
    activo = models.BooleanField(default=True)

    @property
    def is_authenticated(self):
        return True


class Invitacion(models.Model):
    solicitante = models.ForeignKey(Persona, on_delete=models.PROTECT, related_name='invitaciones')
    punto = models.ForeignKey(PuntoAcceso, on_delete=models.PROTECT, related_name='invitaciones')
    terreno = models.ForeignKey(Terreno, on_delete=models.PROTECT, related_name='invitaciones')
    nombre_invitado = models.CharField(max_length=120, validators=[MinLengthValidator(3)])
    nonce = models.CharField(max_length=64, unique=True, default=nuevo_nonce, editable=False)
    emitida_en = models.DateTimeField(default=timezone.now, editable=False)
    duracion_minutos = models.PositiveIntegerField(validators=[MinValueValidator(1), MaxValueValidator(1440)])
    vence_en = models.DateTimeField()
    estado = models.CharField(max_length=12, default='vigente', choices=[('vigente', 'Vigente'), ('utilizada', 'Utilizada'), ('revocada', 'Revocada')])
    utilizada_en = models.DateTimeField(null=True, blank=True)
    revocada_en = models.DateTimeField(null=True, blank=True)
    revocada_por = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL)

    @property
    def estado_actual(self):
        if self.estado == 'vigente' and self.vence_en <= timezone.now():
            return 'vencida'
        return self.estado

    @property
    def codigo_qr(self):
        return signing.Signer(salt='smartconnect.qr.v1').sign(f'{self.pk}.{self.nonce}')


class CambioDuracion(models.Model):
    terreno = models.ForeignKey(Terreno, on_delete=models.PROTECT, related_name='cambios_duracion')
    invitacion = models.ForeignKey(Invitacion, null=True, blank=True, on_delete=models.PROTECT)
    actor = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL)
    anterior = models.PositiveIntegerField()
    nuevo = models.PositiveIntegerField()
    fecha = models.DateTimeField(auto_now_add=True)
