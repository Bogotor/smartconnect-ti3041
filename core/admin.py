from django.contrib import admin
from .models import Persona, Terreno, Vivienda, PuntoAcceso, Participacion, Trabajo
# Las tablas de integración futura no se exponen para evitar simular un flujo completo.
for model in [Persona, Terreno, Vivienda, PuntoAcceso, Participacion, Trabajo]:
    admin.site.register(model)
