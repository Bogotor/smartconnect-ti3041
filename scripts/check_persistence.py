"""Comprueba desde otro proceso la evidencia guardada por run_collection.py."""
import os
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
import django
django.setup()
from django.db import connection
from core.models import Persona, Terreno, Vivienda, Participacion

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
with connection.cursor() as cursor:
    cursor.execute('PRAGMA integrity_check')
    assert cursor.fetchone()[0] == 'ok'
    cursor.execute('PRAGMA foreign_key_check')
    assert cursor.fetchall() == []
print('SQLite: integridad y claves foráneas correctas.')
