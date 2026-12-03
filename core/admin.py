from django.contrib import admin
from .models import Persona, Terreno, Vivienda, PuntoAcceso, Participacion, Trabajo, Autorizacion, Intento
for model in [Persona, Terreno, Vivienda, PuntoAcceso, Participacion, Trabajo, Autorizacion]:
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
