import io
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.db import connection
from django.db.migrations.executor import MigrationExecutor
from django.test import TransactionTestCase
from django.utils import timezone
from rest_framework.test import APITestCase
from rest_framework_simplejwt.tokens import AccessToken
from .models import Persona, Terreno, Vivienda, PuntoAcceso, Autorizacion, Intento, Participacion, Trabajo
from .services import registrar_intento


class HistorialTests(APITestCase):
    @classmethod
    def setUpTestData(cls):
        call_command('seed_demo', stdout=io.StringIO())
        cls.users = {u.username: u for u in get_user_model().objects.all()}
        cls.personas = {p.usuario.username: p for p in Persona.objects.exclude(usuario=None).select_related('usuario')}
        cls.compartido = PuntoAcceso.objects.get(nombre='Portón Demo Norte')
        cls.privado = PuntoAcceso.objects.get(nombre='Puerta N-1')
        cls.inactivo = PuntoAcceso.objects.get(nombre='Acceso demo deshabilitado')
        cls.externo = PuntoAcceso.objects.get(nombre='Portón Demo Externo')
        cls.norte = cls.compartido.terreno
        cls.sur_externo = cls.externo.terreno

    def auth(self, name):
        self.client.credentials(HTTP_AUTHORIZATION='Bearer ' + str(AccessToken.for_user(self.users[name])))

    def post(self, name, point):
        self.auth(name)
        return self.client.post('/api/intentos-acceso/', {'acceso': point.pk}, format='json')

    def record(self, name, point):
        return registrar_intento(self.users[name], point.pk)

    def test_residente_y_trabajador_autorizados_persisten(self):
        for name in ['elena', 'fabian']:
            r = self.post(name, self.compartido)
            self.assertEqual(r.status_code, 201, r.data)
            row = Intento.objects.get(pk=r.data['id'])
            self.assertEqual((row.persona_id, row.punto_id, row.terreno_id),
                             (self.personas[name].pk, self.compartido.pk, self.norte.pk))
            self.assertEqual((row.resultado, row.motivo, row.medio), ('permitido', 'autorizacion_activa', 'app'))
            self.assertIsNone(row.credencial_id)
            self.assertLess(abs((timezone.now() - row.fecha).total_seconds()), 10)
        self.assertFalse(Participacion.objects.filter(persona=self.personas['fabian']).exists())
        self.assertTrue(Trabajo.objects.filter(persona=self.personas['fabian'], activo=True).exists())
        self.assertEqual(Intento.objects.count(), 2)

    def test_denegado_sin_autorizacion_revocada_y_acceso_inactivo(self):
        r = self.post('elena', self.privado)
        self.assertEqual(r.status_code, 201)
        self.assertEqual((r.data['resultado'], r.data['motivo']), ('denegado', 'sin_autorizacion_activa'))
        Autorizacion.objects.filter(persona=self.personas['elena'], punto=self.compartido).update(activa=False)
        r = self.post('elena', self.compartido)
        self.assertEqual((r.status_code, r.data['resultado']), (201, 'denegado'))
        Autorizacion.objects.create(persona=self.personas['elena'], punto=self.inactivo)
        r = self.post('elena', self.inactivo)
        self.assertEqual((r.status_code, r.data['motivo']), (201, 'acceso_deshabilitado'))
        self.assertEqual(Intento.objects.filter(resultado='denegado').count(), 3)

    def test_administradores_no_omiten_autorizacion_de_apertura(self):
        for name in ['carla', 'ana', 'soporte']:
            r = self.post(name, self.compartido)
            self.assertEqual((r.status_code, r.data['resultado']), (201, 'denegado'))

    def test_sin_jwt_y_cuenta_sin_persona(self):
        for method in ['get', 'post']:
            self.assertEqual(getattr(self.client, method)('/api/intentos-acceso/').status_code, 401)
        self.client.credentials(HTTP_AUTHORIZATION='Bearer invalid')
        self.assertEqual(self.client.post('/api/intentos-acceso/', {'acceso': self.compartido.pk}).status_code, 401)
        u = get_user_model().objects.create_user('sin-persona')
        self.client.credentials(HTTP_AUTHORIZATION='Bearer ' + str(AccessToken.for_user(u)))
        self.assertEqual(self.client.post('/api/intentos-acceso/', {'acceso': self.compartido.pk}).status_code, 403)
        self.assertEqual(self.client.get('/api/intentos-acceso/').data['count'], 0)
        self.assertEqual(Intento.objects.count(), 0)

    def test_entrada_invalida_suplantacion_y_acceso_inexistente(self):
        self.auth('elena')
        for body in [{}, {'acceso': None}, {'acceso': 'x'}, {'acceso': 0}, {'acceso': 10**30}, [],
                     {'acceso': self.compartido.pk, 'persona': self.personas['fabian'].pk},
                     {'acceso': self.compartido.pk, 'resultado': 'permitido'},
                     {'acceso': self.compartido.pk, 'fecha': '2000-01-01'},
                     {'acceso': self.compartido.pk, 'medio': 'rfid'},
                     {'acceso': self.compartido.pk, 'motivo': 'inventado'}]:
            self.assertEqual(self.client.post('/api/intentos-acceso/', body, format='json').status_code, 400, body)
        self.assertEqual(self.client.post('/api/intentos-acceso/', {'acceso': 999999999}).status_code, 404)
        self.assertEqual(Intento.objects.count(), 0)

    def test_residente_trabajador_y_propietario_solo_ven_sus_intentos(self):
        own = self.record('elena', self.privado)
        worker = self.record('fabian', self.compartido)
        self.record('bruno', self.externo)
        for name, allowed in [('elena', [own.pk]), ('fabian', [worker.pk]), ('carla', [])]:
            self.auth(name)
            r = self.client.get('/api/intentos-acceso/')
            self.assertEqual([x['id'] for x in r.data['results']], allowed)
        self.auth('elena')
        self.assertEqual(self.client.get(f'/api/intentos-acceso/{worker.pk}/').status_code, 403)
        self.assertEqual(self.client.get('/api/intentos-acceso/999999/').status_code, 404)
        self.assertEqual(self.client.get('/api/intentos-acceso/no-es-id/').status_code, 404)
        self.assertEqual(self.client.get(f'/api/intentos-acceso/{own.pk}/').status_code, 200)

    def test_administrador_limita_terrenos_y_arrendar_no_da_autoridad(self):
        n1 = self.record('elena', self.compartido)
        n2 = self.record('fabian', self.compartido)
        hidden = self.record('bruno', self.externo)
        own_external = self.record('ana', self.externo)
        self.auth('ana')
        ids = {x['id'] for x in self.client.get('/api/intentos-acceso/').data['results']}
        self.assertEqual(ids, {n1.pk, n2.pk, own_external.pk})
        self.assertNotIn(hidden.pk, ids)
        self.assertEqual(self.client.get(f'/api/intentos-acceso/{hidden.pk}/').status_code, 403)
        r = self.client.get('/api/intentos-acceso/', {'terreno': self.sur_externo.pk})
        self.assertEqual([x['id'] for x in r.data['results']], [own_external.pk])
        self.auth('soporte')
        self.assertEqual(self.client.get('/api/intentos-acceso/').data['count'], 4)

    def test_historial_inmutable_incluso_para_soporte(self):
        row = self.record('elena', self.privado)
        before = list(Intento.objects.values())
        for name in ['elena', 'ana', 'soporte', 'bruno']:
            self.auth(name)
            for method in ['put', 'patch', 'delete']:
                r = getattr(self.client, method)(f'/api/intentos-acceso/{row.pk}/', {'resultado': 'permitido'}, format='json')
                self.assertEqual(r.status_code, 403)
                self.assertEqual(list(Intento.objects.values()), before)

    def test_filtros_intersectan_ambito_sin_ampliarlo(self):
        allowed = self.record('elena', self.compartido)
        denied = self.record('elena', self.privado)
        worker = self.record('fabian', self.compartido)
        self.record('bruno', self.externo)
        self.auth('ana')
        cases = [({'resultado': 'denegado'}, [denied.pk]),
                 ({'persona': self.personas['elena'].pk, 'acceso': self.compartido.pk,
                   'resultado': 'permitido', 'terreno': self.norte.pk}, [allowed.pk]),
                 ({'persona': self.personas['fabian'].pk}, [worker.pk]),
                 ({'persona': self.personas['bruno'].pk}, []),
                 ({'acceso': self.externo.pk}, []), ({'terreno': self.sur_externo.pk}, [])]
        for filters, expected in cases:
            r = self.client.get('/api/intentos-acceso/', filters)
            self.assertEqual(r.status_code, 200)
            self.assertEqual([x['id'] for x in r.data['results']], expected)
        self.auth('elena')
        self.assertEqual(self.client.get('/api/intentos-acceso/', {'persona': self.personas['fabian'].pk}).data['count'], 0)

    def test_fechas_inclusivas_dia_local_y_limites_iso8601(self):
        zone = ZoneInfo('America/Santiago')
        start = datetime(2026, 12, 3, tzinfo=zone)
        end = start + timedelta(days=1) - timedelta(microseconds=1)
        rows = []
        for moment in [start - timedelta(microseconds=1), start, end, end + timedelta(microseconds=1)]:
            row = self.record('elena', self.compartido)
            Intento.objects.filter(pk=row.pk).update(fecha=moment)
            rows.append(row.pk)
        self.auth('elena')
        r = self.client.get('/api/intentos-acceso/', {'fecha_desde': '2026-12-03', 'fecha_hasta': '2026-12-03'})
        self.assertEqual([x['id'] for x in r.data['results']], [rows[2], rows[1]])
        r = self.client.get('/api/intentos-acceso/', {'fecha_desde': start.isoformat(), 'fecha_hasta': start.isoformat()})
        self.assertEqual([x['id'] for x in r.data['results']], [rows[1]])

    def test_filtros_invalidos_y_rango_invertido(self):
        self.auth('ana')
        for filters in [{'persona': 'x'}, {'acceso': -1}, {'terreno': 0}, {'resultado': 'inventado'},
                        {'fecha_desde': 'no-es-fecha'}, {'fecha_hasta': '2026-02-31'},
                        {'fecha_desde': '2026-12-04', 'fecha_hasta': '2026-12-03'}]:
            self.assertEqual(self.client.get('/api/intentos-acceso/', filters).status_code, 400, filters)

    def test_dos_paginas_orden_estable_y_sin_registros_ajenos(self):
        rows = [self.record('elena', self.compartido) for _ in range(25)]
        self.record('bruno', self.externo)
        ids = [r.pk for r in rows]
        Intento.objects.filter(pk__in=ids).update(fecha=timezone.now())
        expected = sorted(ids, reverse=True)
        self.auth('ana')
        collected = []
        for page, expected_size in [(1, 10), (2, 10), (3, 5)]:
            r = self.client.get('/api/intentos-acceso/', {'page': page, 'page_size': 1000, 'ordering': 'fecha'})
            self.assertEqual((r.status_code, r.data['count'], len(r.data['results'])), (200, 25, expected_size))
            self.assertEqual(r.data['previous'] is not None, page > 1)
            self.assertEqual(r.data['next'] is not None, page < 3)
            collected.extend(x['id'] for x in r.data['results'])
        self.assertEqual(collected, expected)
        self.assertEqual(len(set(collected)), 25)
        self.assertEqual(self.client.get('/api/intentos-acceso/', {'page': 4}).status_code, 404)

    def test_cambiar_acceso_de_terreno_no_cambia_ambito_historico(self):
        old = self.record('elena', self.compartido)
        self.auth('soporte')
        r = self.client.patch(f'/api/accesos/{self.compartido.pk}/', {'terreno': self.sur_externo.pk})
        self.assertEqual(r.status_code, 200)
        new = self.record('elena', self.compartido)
        old.refresh_from_db()
        self.assertEqual(old.terreno_id, self.norte.pk)
        self.assertEqual(new.terreno_id, self.sur_externo.pk)
        for name, expected in [('ana', [old.pk]), ('bruno', [new.pk])]:
            self.auth(name)
            self.assertEqual([x['id'] for x in self.client.get('/api/intentos-acceso/').data['results']], expected)

    def test_revocacion_se_aplica_sin_renovar_jwt_y_no_reescribe_historia(self):
        self.auth('elena')
        r = self.client.post('/api/intentos-acceso/', {'acceso': self.compartido.pk})
        first = r.data['id']
        Autorizacion.objects.filter(persona=self.personas['elena'], punto=self.compartido).update(activa=False)
        r = self.client.post('/api/intentos-acceso/', {'acceso': self.compartido.pk})
        self.assertEqual((r.status_code, r.data['resultado']), (201, 'denegado'))
        self.assertEqual(Intento.objects.get(pk=first).resultado, 'permitido')
        self.assertEqual(Intento.objects.count(), 2)

    def test_intento_protege_acceso_y_terreno_contra_borrado(self):
        self.record('elena', self.compartido)
        self.auth('soporte')
        self.assertEqual(self.client.delete(f'/api/accesos/{self.compartido.pk}/').status_code, 409)
        self.assertEqual(self.client.delete(f'/api/terrenos/{self.norte.pk}/').status_code, 409)
        self.assertEqual(Intento.objects.count(), 1)

    def test_admin_permite_ver_historial_pero_no_fabricarlo_o_modificarlo(self):
        row = self.record('elena', self.privado)
        before = list(Intento.objects.values())
        self.client.force_login(self.users['soporte'])
        self.assertEqual(self.client.get('/admin/core/intento/').status_code, 200)
        for path in ['add/', f'{row.pk}/change/', f'{row.pk}/delete/']:
            self.assertEqual(self.client.post('/admin/core/intento/' + path, {'resultado': 'permitido'}).status_code, 403)
        self.assertEqual(list(Intento.objects.values()), before)


class MigracionHistorialTests(TransactionTestCase):
    def test_migracion_conserva_intento_previo_y_completa_terreno(self):
        executor = MigrationExecutor(connection)
        executor.migrate([('core', '0001_initial')])
        try:
            old = executor.loader.project_state([('core', '0001_initial')]).apps
            p = old.get_model('core', 'Persona').objects.create(identificador='MIGRACION', nombre='Ficticia')
            terreno = old.get_model('core', 'Terreno').objects.create(nombre='Migración', direccion='Ficticia', administrador=p)
            punto = old.get_model('core', 'PuntoAcceso').objects.create(terreno=terreno, nombre='Migración')
            row = old.get_model('core', 'Intento').objects.create(persona=p, punto=punto, medio='app',
                                                                resultado='denegado', motivo='sin_autorizacion_activa')
            pk, fecha, tid = row.pk, row.fecha, terreno.pk
        finally:
            executor = MigrationExecutor(connection)
            executor.migrate([('core', '0002_intento_terreno_historico')])
        row = Intento.objects.get(pk=pk)
        self.assertEqual((row.terreno_id, row.fecha, row.resultado), (tid, fecha, 'denegado'))
