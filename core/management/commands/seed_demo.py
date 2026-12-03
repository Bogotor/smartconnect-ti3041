import json
from pathlib import Path
from django.core.management.base import BaseCommand, CommandError
from django.contrib.auth import get_user_model
from django.db import transaction
from core.models import Persona, Terreno, Vivienda, Participacion, Trabajo, PuntoAcceso, Autorizacion


class Command(BaseCommand):
    help = 'Crea datos ficticios idempotentes. Nunca borra datos existentes ni restablece claves existentes.'

    def add_arguments(self, parser):
        parser.add_argument('--environment', help='Escribir entorno Postman v2.1 importable en Apidog')

    @transaction.atomic
    def handle(self, *args, **options):
        personas = {}
        for username, nombre in [('soporte', 'Soporte Demo'), ('ana', 'Ana Demo'), ('bruno', 'Bruno Demo'),
                                  ('carla', 'Carla Demo'), ('diego', 'Diego Demo'), ('elena', 'Elena Demo'), ('fabian', 'Fabián Demo')]:
            user, created = get_user_model().objects.get_or_create(username=username)
            if created:
                user.set_password('SmartConnect-demo-2026!')
                user.is_superuser = username == 'soporte'
                user.is_staff = username == 'soporte'
                user.save()
            if Persona.objects.filter(usuario=user).exclude(identificador=f'DEMO-{username}').exists():
                raise CommandError(f'La cuenta {username} ya pertenece a otra persona; use una BD demo nueva.')
            persona, _ = Persona.objects.get_or_create(identificador=f'DEMO-{username}', defaults={'nombre': nombre, 'usuario': user})
            if persona.usuario_id != user.pk:
                raise CommandError(f'Conflicto de cuenta para {username}; no se modifica el vínculo existente.')
            personas[username] = persona
        t1, _ = Terreno.objects.get_or_create(nombre='Demo Norte', administrador=personas['ana'], defaults={'direccion': 'Calle Ficticia 100'})
        t2, _ = Terreno.objects.get_or_create(nombre='Demo Sur', administrador=personas['ana'], defaults={'direccion': 'Calle Ficticia 200'})
        t3, _ = Terreno.objects.get_or_create(nombre='Demo Externo', administrador=personas['bruno'], defaults={'direccion': 'Calle Ficticia 300'})
        casas = {}
        for codigo, terreno in [('N-1', t1), ('N-2', t1), ('S-1', t2), ('E-1', t3)]:
            casas[codigo], _ = Vivienda.objects.get_or_create(terreno=terreno, codigo=codigo, defaults={'tipo': 'casa'})
        for persona, codigo, tipo in [('carla', 'N-1', 'propietario_administrador'), ('carla', 'N-2', 'propietario_administrador'),
                                      ('carla', 'S-1', 'propietario'), ('diego', 'N-2', 'conviviente'), ('elena', 'N-1', 'arrendatario'),
                                      ('ana', 'E-1', 'arrendatario')]:
            Participacion.objects.get_or_create(persona=personas[persona], vivienda=casas[codigo], defaults={'tipo': tipo})
        Trabajo.objects.get_or_create(persona=personas['diego'], terreno=t1, defaults={'funcion': 'Jardinería'})
        punto, _ = PuntoAcceso.objects.get_or_create(terreno=t1, nombre='Portón Demo Norte', defaults={'activo': True})
        privado, _ = PuntoAcceso.objects.get_or_create(terreno=t1, vivienda=casas['N-1'], nombre='Puerta N-1')
        deshabilitado, _ = PuntoAcceso.objects.get_or_create(terreno=t1, nombre='Acceso demo deshabilitado', defaults={'activo': False})
        externo, _ = PuntoAcceso.objects.get_or_create(terreno=t3, nombre='Portón Demo Externo')
        Trabajo.objects.get_or_create(persona=personas['fabian'], terreno=t1, defaults={'funcion': 'Mantención'})
        Autorizacion.objects.get_or_create(persona=personas['fabian'], punto=punto)
        Autorizacion.objects.get_or_create(persona=personas['diego'], punto=punto)
        Autorizacion.objects.get_or_create(persona=personas['elena'], punto=punto)
        Autorizacion.objects.get_or_create(persona=personas['bruno'], punto=externo)
        # 7+93 personas, 3+97 terrenos, 4+96 viviendas y 4+96 puntos en una BD vacía.
        # No se inventan intentos de acceso: la colección genera las páginas mediante POST reales.
        volumen_personas = []
        for numero in range(1, 94):
            persona, _ = Persona.objects.get_or_create(
                identificador=f'DEMO-C4-P{numero:03d}',
                defaults={'nombre': f'Persona ficticia C4 {numero:03d}', 'email': f'c4-{numero:03d}@example.invalid'})
            volumen_personas.append(persona)
        for numero in range(1, 98):
            terreno, _ = Terreno.objects.get_or_create(
                nombre=f'Terreno demo C4 {numero:03d}',
                defaults={'direccion': f'Calle ficticia C4 {numero:03d}',
                          'administrador': personas['ana' if numero % 2 else 'bruno']})
            if numero <= 96:
                vivienda, _ = Vivienda.objects.get_or_create(
                    terreno=terreno, codigo=f'C4-{numero:03d}',
                    defaults={'tipo': 'casa' if numero % 2 else 'departamento'})
                PuntoAcceso.objects.get_or_create(terreno=terreno, nombre=f'Puerta demo C4 {numero:03d}',
                                                 defaults={'vivienda': vivienda})
                Participacion.objects.get_or_create(
                    persona=volumen_personas[(numero - 1) % len(volumen_personas)], vivienda=vivienda,
                    defaults={'tipo': 'propietario'})
        variables = {'base_url': 'http://127.0.0.1:8000', 'demo_password': 'SmartConnect-demo-2026!',
                     'vivienda_n1': casas['N-1'].pk, 'vivienda_n2': casas['N-2'].pk, 'vivienda_externa': casas['E-1'].pk,
                     'persona_carla': personas['carla'].pk, 'persona_diego': personas['diego'].pk, 'persona_elena': personas['elena'].pk,
                     'persona_ana': personas['ana'].pk, 'persona_fabian': personas['fabian'].pk,
                     'persona_bruno': personas['bruno'].pk, 'terreno_norte': t1.pk, 'terreno_externo': t3.pk,
                     'acceso_compartido': punto.pk, 'acceso_privado': privado.pk,
                     'acceso_deshabilitado': deshabilitado.pk, 'acceso_externo': externo.pk}
        if options['environment']:
            env = {'name': 'SmartConnect local ficticio', 'values': [
                {'key': k, 'value': str(v), 'enabled': True} for k, v in variables.items()],
                '_postman_variable_scope': 'environment'}
            Path(options['environment']).write_text(json.dumps(env, ensure_ascii=False, indent=2))
        self.stdout.write(json.dumps(variables, ensure_ascii=False, indent=2))
