"""Comprueba el volumen y una segunda carga real, sin borrar la BD demo."""
import io
import os
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
import django
django.setup()
from django.apps import apps
from django.core.management import call_command
from django.contrib.auth import get_user_model
from django.db.models import F
from core.models import Persona, Terreno, Vivienda, PuntoAcceso

models = list(apps.get_app_config('core').get_models()) + [get_user_model()]
before = {model.__name__: model.objects.count() for model in models}
assert all(model.objects.count() >= 100 for model in [Persona, Terreno, Vivienda, PuntoAcceso]), 'Ejecuta seed_demo primero.'
call_command('seed_demo', stdout=io.StringIO())
after = {model.__name__: model.objects.count() for model in models}
assert before == after, (before, after)
assert not PuntoAcceso.objects.exclude(vivienda=None).exclude(terreno_id=F('vivienda__terreno_id')).exists()
print('Semillas: volumen de al menos 100 registros por maestro y segunda ejecución sin duplicados en todas las tablas.')
print('Conteos:', after)
print('Relaciones punto/vivienda/terreno coherentes; la semilla no fabrica intentos.')
