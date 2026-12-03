from django.conf import settings
from django.db import models
from django.core.exceptions import ValidationError


class Persona(models.Model):
    identificador = models.CharField(max_length=30, unique=True)
    nombre = models.CharField(max_length=120)
    email = models.EmailField(blank=True)
    usuario = models.OneToOneField(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name='persona')

    def __str__(self):
        return self.nombre


class Terreno(models.Model):
    nombre = models.CharField(max_length=100)
    direccion = models.CharField(max_length=200)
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
    nombre = models.CharField(max_length=100)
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
    identificador_recibido = models.CharField(max_length=100, blank=True)
    medio = models.CharField(max_length=10, choices=[('rfid', 'RFID'), ('app', 'Aplicación')])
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
