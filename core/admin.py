from django.contrib import admin
from .models import Persona, Terreno, Vivienda, PuntoAcceso, Participacion, Trabajo, Autorizacion, Intento, Credencial, Dispositivo, Invitacion, CambioDuracion
for model in [Persona, Vivienda, PuntoAcceso, Participacion, Trabajo, Autorizacion, Credencial]:
    admin.site.register(model)


@admin.register(Intento)
class IntentoAdmin(admin.ModelAdmin):
    list_display = ['id', 'persona', 'punto', 'terreno', 'fecha', 'resultado', 'motivo']
    list_filter = ['resultado', 'terreno']
    date_hierarchy = 'fecha'
    search_fields = ['persona__identificador', 'persona__nombre', 'punto__nombre']
    readonly_fields = [field.name for field in Intento._meta.fields]

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(Invitacion)
class InvitacionAdmin(IntentoAdmin):
    list_display = ['id', 'nombre_invitado', 'solicitante', 'punto', 'estado', 'vence_en']
    list_filter = ['estado', 'terreno']
    date_hierarchy = 'emitida_en'
    search_fields = ['nombre_invitado', 'solicitante__nombre']
    exclude = ['nonce']
    readonly_fields = [f.name for f in Invitacion._meta.fields if f.name != 'nonce']


@admin.register(CambioDuracion)
class CambioDuracionAdmin(IntentoAdmin):
    list_display = ['id', 'terreno', 'invitacion', 'actor', 'anterior', 'nuevo', 'fecha']
    list_filter = ['terreno']
    search_fields = []
    readonly_fields = [f.name for f in CambioDuracion._meta.fields]


@admin.register(Dispositivo)
class DispositivoAdmin(admin.ModelAdmin):
    list_display = ['id', 'nombre', 'punto', 'activo']
    exclude = ['clave_hash']
    def has_add_permission(self, request):
        return False


@admin.register(Terreno)
class TerrenoAdmin(admin.ModelAdmin):
    list_display = ['id', 'nombre', 'administrador', 'duracion_invitacion_minutos']
    readonly_fields = ['duracion_invitacion_minutos']
