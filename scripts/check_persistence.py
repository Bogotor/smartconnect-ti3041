"""Comprueba desde otro proceso la evidencia guardada por run_collection.py."""
import os
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
import django
django.setup()
from django.db import connection
from core.models import Persona, Terreno, Vivienda, Participacion, Intento

houses = Vivienda.objects.filter(codigo__startswith='NEG-').order_by('pk')
assert houses.exists(), 'Ejecuta primero la colección HTTP.'
for house in houses:
    rows = list(Participacion.objects.filter(vivienda=house).values_list('persona__identificador', 'tipo'))
    assert sorted(rows) == [('DEMO-carla', 'propietario_administrador'), ('DEMO-diego', 'arrendatario')], rows
print(f'Persistencia desde proceso nuevo: {houses.count()} viviendas NEG, cada una con Carla administradora y Diego arrendatario.')
external = Terreno.objects.get(nombre='Demo Externo', administrador__identificador='DEMO-bruno')
assert external.direccion == 'Calle Ficticia 300'
print('La modificación rechazada del terreno externo no cambió su dirección.')
assert Persona.objects.filter(identificador='DEMO-fabian', trabajos__activo=True).exists()
assert not Participacion.objects.filter(persona__identificador='DEMO-fabian').exists()
print('Semilla: trabajador Fabián existe sin vivienda; Carla tiene viviendas en dos terrenos.')
assert Participacion.objects.filter(persona__identificador='DEMO-carla').values('vivienda__terreno').distinct().count() == 2
for persona, punto, resultado, motivo in [
    ('elena', 'Portón Demo Norte', 'permitido', 'autorizacion_activa'),
    ('elena', 'Puerta N-1', 'denegado', 'sin_autorizacion_activa'),
    ('elena', 'Acceso demo deshabilitado', 'denegado', 'acceso_deshabilitado'),
    ('fabian', 'Portón Demo Norte', 'permitido', 'autorizacion_activa'),
    ('bruno', 'Portón Demo Externo', 'permitido', 'autorizacion_activa'),
]:
    assert Intento.objects.filter(persona__identificador=f'DEMO-{persona}', punto__nombre=punto,
                                  resultado=resultado, motivo=motivo, medio='movil').exists(), (persona, punto)
print(f'Clase 4: {Intento.objects.count()} intentos HTTP persistidos, incluidos residente permitido/denegado y trabajador sin vivienda.')
with connection.cursor() as cursor:
    cursor.execute('PRAGMA integrity_check')
    assert cursor.fetchone()[0] == 'ok'
    cursor.execute('PRAGMA foreign_key_check')
    assert cursor.fetchall() == []
print('SQLite: integridad y claves foráneas correctas.')
