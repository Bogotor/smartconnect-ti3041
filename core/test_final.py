import io
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from threading import Barrier
from unittest.mock import patch
from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.core.management import call_command
from django.db import close_old_connections, connection
from django.test import TransactionTestCase, override_settings
from django.utils import timezone
from rest_framework.test import APITestCase, APIClient
from rest_framework_simplejwt.tokens import AccessToken
from .models import Persona, Terreno, PuntoAcceso, Invitacion, Intento, CambioDuracion, Credencial, Dispositivo, Autorizacion
from .invitation_services import emitir, canjear


class FinalTests(APITestCase):
    @classmethod
    def setUpTestData(cls):
        call_command('seed_demo', stdout=io.StringIO())
        cls.users = {u.username: u for u in get_user_model().objects.all()}
        cls.punto = PuntoAcceso.objects.get(nombre='Portón Demo Norte')
        cls.privado = PuntoAcceso.objects.get(nombre='Puerta N-1')
        cls.externo = PuntoAcceso.objects.get(nombre='Portón Demo Externo')
        cls.reader = Dispositivo.objects.get(nombre='Lector demo Norte')
        cls.persona = Persona.objects.get(usuario=cls.users['elena'])

    def setUp(self):
        cache.clear()

    def auth(self, name):
        self.client.credentials(HTTP_AUTHORIZATION='Bearer ' + str(AccessToken.for_user(self.users[name])))

    def create_inv(self, name='carla', point=None):
        self.auth(name)
        r = self.client.post('/api/invitaciones/', {'nombre_invitado': 'Amiga Ficticia', 'acceso': (point or self.punto).pk}, format='json')
        self.assertEqual(r.status_code, 201, r.data)
        return r.data

    def redeem(self, code, point=None):
        self.client.credentials()
        return self.client.post('/api/accesos/invitacion/', {'codigo_qr': code, 'acceso': (point or self.punto).pk}, format='json')

    def test_info_publico_y_404_json_en_produccion(self):
        with override_settings(DEBUG=False):
            r = self.client.get('/api/info/')
            self.assertEqual((r.status_code, r.data['proyecto'], len(r.data['autor'])), (200, 'SmartConnect', 2))
            r = self.client.get('/ruta-inexistente-eva/')
            self.assertEqual((r.status_code, r['Content-Type']), (404, 'application/json'))
            self.auth('soporte')
            self.assertEqual(self.client.get('/api/personas/999999/').status_code, 404)

    def test_uid_autentica_lector_y_rechaza_jwt_residente(self):
        body = {'acceso': self.punto.pk, 'uid': 'DEMO-ELENA-001'}
        self.assertEqual(self.client.post('/api/accesos/uid/', body).status_code, 401)
        self.auth('elena')
        self.assertEqual(self.client.post('/api/accesos/uid/', body).status_code, 401)
        self.client.credentials(HTTP_AUTHORIZATION=f'Device {self.reader.pk}.Local-reader-demo-2026-not-production')
        r = self.client.post('/api/accesos/uid/', body)
        self.assertEqual((r.status_code, r.data['resultado'], r.data['persona'], r.data['medio']),
                         (201, 'permitido', self.persona.pk, 'uid'))
        for uid, reason in [('DEMO-BLOQUEADA-001', 'credencial_bloqueada'), ('UID-DESCONOCIDO', 'uid_desconocido')]:
            r = self.client.post('/api/accesos/uid/', dict(body, uid=uid))
            self.assertEqual((r.status_code, r.data['resultado'], r.data['motivo']), (201, 'denegado', reason))
        self.assertIsNone(Intento.objects.get(pk=r.data['id']).persona_id)
        self.assertEqual(self.client.post('/api/accesos/uid/', dict(body, acceso=self.privado.pk)).status_code, 403)
        self.assertEqual(Intento.objects.count(), 3)

    def test_lector_desactivado_rotacion_y_no_divulgacion(self):
        self.auth('ana')
        r = self.client.post(f'/api/dispositivos/{self.reader.pk}/rotar-clave/')
        self.assertEqual(r.status_code, 200)
        new_key = r.data['credencial_dispositivo']
        listing = self.client.get('/api/dispositivos/').data
        self.assertNotIn('clave_hash', str(listing))
        self.assertNotIn(new_key, str(listing))
        self.client.credentials(HTTP_AUTHORIZATION=f'Device {self.reader.pk}.Local-reader-demo-2026-not-production')
        self.assertEqual(self.client.post('/api/accesos/uid/', {'acceso': self.punto.pk, 'uid': 'DEMO-ELENA-001'}).status_code, 401)
        self.client.credentials(HTTP_AUTHORIZATION='Device ' + new_key)
        self.assertEqual(self.client.post('/api/accesos/uid/', {'acceso': self.punto.pk, 'uid': 'DEMO-FABIAN-001'}).status_code, 201)
        Dispositivo.objects.filter(pk=self.reader.pk).update(activo=False)
        self.assertEqual(self.client.post('/api/accesos/uid/', {'acceso': self.punto.pk, 'uid': 'DEMO-FABIAN-001'}).status_code, 401)

    def test_movil_y_cercania_simulada(self):
        self.auth('elena')
        r = self.client.post('/api/accesos/movil/', {'acceso': self.punto.pk})
        self.assertEqual((r.status_code, r.data['medio'], r.data['resultado']), (201, 'movil', 'permitido'))
        with override_settings(SIMULAR_CERCANIA=False):
            r = self.client.post('/api/accesos/movil/', {'acceso': self.punto.pk})
            self.assertEqual((r.status_code, r.data['resultado']), (201, 'denegado'))
        self.assertEqual(self.client.post('/api/accesos/movil/', {'acceso': self.punto.pk, 'persona': 1}).status_code, 400)

    def test_invitacion_contrato_codigo_imagen_y_permisos(self):
        inv = self.create_inv()
        self.assertEqual(inv['duracion_minutos'], 30)
        row = Invitacion.objects.get(pk=inv['id'])
        self.assertEqual(row.vence_en-row.emitida_en, timedelta(minutes=30))
        self.assertEqual(inv['codigo_qr'], row.codigo_qr)
        self.assertTrue(inv['link_qr'].endswith(f'/api/invitaciones/{row.pk}/qr/'))
        r = self.client.get(f'/api/invitaciones/{row.pk}/qr/')
        self.assertEqual((r.status_code, r['Content-Type']), (200, 'image/svg+xml'))
        self.assertIn(b'<svg', r.content)
        self.assertEqual(Invitacion.objects.get(pk=row.pk).estado, 'vigente')
        for name in ['elena', 'fabian', 'bruno']:
            self.auth(name)
            for suffix in ['', 'qr/']:
                self.assertEqual(self.client.get(f'/api/invitaciones/{row.pk}/'+suffix).status_code, 403)
            self.assertEqual(self.client.post('/api/invitaciones/', {'nombre_invitado': 'Amiga Ficticia', 'acceso': self.punto.pk}).status_code, 403)
        self.auth('ana')
        self.assertEqual(self.client.get(f'/api/invitaciones/{row.pk}/qr/').status_code, 200)
        self.client.credentials()
        self.assertEqual(self.client.get(f'/api/invitaciones/{row.pk}/qr/').status_code, 401)

    def test_un_solo_canje_y_rechazo_sin_datos_personales(self):
        inv = self.create_inv()
        r = self.redeem(inv['codigo_qr'])
        self.assertEqual((r.status_code, r.data['resultado'], r.data['persona']['nombre']), (201, 'permitido', 'Amiga Ficticia'))
        event = Intento.objects.get(pk=r.data['intento_id'])
        self.assertEqual((event.invitacion_id, event.solicitante_id, event.nombre_invitado), (inv['id'], Invitacion.objects.get(pk=inv['id']).solicitante_id, 'Amiga Ficticia'))
        self.assertIsNone(event.persona_id)
        self.assertNotIn(inv['codigo_qr'], event.identificador_recibido)
        r = self.redeem(inv['codigo_qr'])
        self.assertEqual((r.status_code, r.data['resultado'], r.data['motivo']), (201, 'denegado', 'invitacion_utilizada'))
        self.assertNotIn('persona', r.data)
        self.assertNotIn('Amiga', str(r.data))
        r = self.redeem('codigo-desconocido')
        self.assertEqual((r.status_code, r.data['resultado']), (201, 'denegado'))
        self.assertIsNone(Intento.objects.get(pk=r.data['intento_id']).invitacion_id)
        self.assertEqual(Intento.objects.count(), 3)

    def test_puerta_incorrecta_no_consume_y_consulta_imagen_tampoco(self):
        inv = self.create_inv()
        r = self.redeem(inv['codigo_qr'], self.privado)
        self.assertEqual(r.data['motivo'], 'acceso_incorrecto')
        self.assertEqual(Invitacion.objects.get(pk=inv['id']).estado, 'vigente')
        self.assertEqual(self.redeem(inv['codigo_qr']).data['resultado'], 'permitido')

    def test_vencida_revocada_y_emisor_sin_autoridad(self):
        for case in ['vencida', 'revocada', 'sin_autoridad']:
            inv = self.create_inv()
            if case == 'vencida':
                Invitacion.objects.filter(pk=inv['id']).update(vence_en=timezone.now()-timedelta(seconds=1))
            elif case == 'revocada':
                self.assertEqual(self.client.post(f'/api/invitaciones/{inv["id"]}/revocar/').status_code, 200)
            else:
                Autorizacion.objects.filter(persona__usuario=self.users['carla'], punto=self.punto).update(activa=False)
            r = self.redeem(inv['codigo_qr'])
            self.assertEqual(r.data['resultado'], 'denegado', case)
            self.assertNotIn('persona', r.data)

    def test_duracion_default_y_ajuste_no_cambian_emision_o_codigo(self):
        original = self.create_inv()
        self.auth('ana')
        path = f'/api/terrenos/{self.punto.terreno_id}/duracion-invitaciones/'
        self.assertEqual(self.client.patch(path, {'duracion_minutos': 60}).status_code, 200)
        self.assertEqual(Invitacion.objects.get(pk=original['id']).duracion_minutos, 30)
        new = self.create_inv()
        self.assertEqual(new['duracion_minutos'], 60)
        self.auth('ana')
        r = self.client.post(f'/api/invitaciones/{original["id"]}/ajustar-duracion/', {'duracion_minutos': 90})
        self.assertEqual((r.status_code, r.data['codigo_qr'], r.data['emitida_en']), (200, original['codigo_qr'], original['emitida_en']))
        self.assertEqual(CambioDuracion.objects.count(), 2)
        self.assertEqual(list(CambioDuracion.objects.values_list('anterior','nuevo')), [(30,60),(30,90)])
        self.assertEqual(self.redeem(original['codigo_qr']).data['resultado'], 'permitido')

    def test_duracion_invalidas_sin_autoridad_y_no_reactivacion(self):
        inv = self.create_inv()
        path = f'/api/invitaciones/{inv["id"]}/ajustar-duracion/'
        self.assertEqual(self.client.post(path, {'duracion_minutos': 60}).status_code, 403)
        self.auth('ana')
        for value in [0, -1, 1441, 'x']:
            self.assertEqual(self.client.post(path, {'duracion_minutos': value}).status_code, 400)
        self.redeem(inv['codigo_qr'])
        self.auth('ana')
        self.assertEqual(self.client.post(path, {'duracion_minutos': 60}).status_code, 409)
        self.assertEqual(CambioDuracion.objects.count(), 0)
        for state in ['revocada', 'vencida']:
            other = self.create_inv()
            if state=='revocada':
                self.client.post(f'/api/invitaciones/{other["id"]}/revocar/')
            else:
                Invitacion.objects.filter(pk=other['id']).update(vence_en=timezone.now()-timedelta(seconds=1))
            self.auth('ana')
            self.assertEqual(self.client.post(f'/api/invitaciones/{other["id"]}/ajustar-duracion/', {'duracion_minutos': 60}).status_code, 409)
        self.auth('carla')
        self.assertEqual(self.client.post('/api/invitaciones/', {'nombre_invitado': 'Amiga Ficticia', 'acceso': self.punto.pk, 'duracion_minutos': 999}).status_code, 400)

    def test_fallo_al_registrar_no_consume_invitacion(self):
        inv = self.create_inv()
        with patch('core.invitation_services.Intento.objects.create', side_effect=RuntimeError('Fallo de almacenamiento simulado')):
            with self.assertRaises(RuntimeError):
                canjear(inv['codigo_qr'], self.punto.pk)
        self.assertEqual(Invitacion.objects.get(pk=inv['id']).estado, 'vigente')
        self.assertEqual(Intento.objects.count(), 0)
        self.assertEqual(self.redeem(inv['codigo_qr']).data['resultado'], 'permitido')

    def test_limite_endpoint_publico(self):
        from .final_api import PublicQRThrottle
        with patch.object(PublicQRThrottle, 'rate', '2/min', create=True):
            for i in range(2):
                self.assertEqual(self.redeem('desconocido-'+str(i)).status_code, 201)
            self.assertEqual(self.redeem('desconocido-3').status_code, 429)
        self.assertEqual(Intento.objects.count(), 2)

    def test_nombres_uid_unico_y_listados_paginados_ordenables(self):
        self.auth('soporte')
        self.assertEqual(self.client.post('/api/personas/', {'identificador': 'CORTO','nombre':'AB'}).status_code, 400)
        self.assertEqual(self.client.post('/api/credenciales/', {'uid':'DEMO-ELENA-001','persona':self.persona.pk}).status_code, 400)
        for resource in ['personas','terrenos','viviendas','accesos']:
            first=self.client.get(f'/api/{resource}/', {'ordering':'id'})
            second=self.client.get(f'/api/{resource}/', {'ordering':'id','page':2})
            last=self.client.get(f'/api/{resource}/', {'ordering':'-id'})
            self.assertEqual((first.status_code,len(first.data['results']),len(second.data['results'])),(200,10,10))
            a=[x['id'] for x in first.data['results']]; b=[x['id'] for x in second.data['results']]
            self.assertTrue(set(a).isdisjoint(b))
            self.assertGreater(last.data['results'][0]['id'],a[0])
            self.assertEqual(self.client.get(f'/api/{resource}/', {'ordering':'campo_inexistente'}).status_code,400)

    def test_operador_lectura_sin_autoridad_de_gestion(self):
        self.auth('operador')
        self.assertGreater(self.client.get('/api/viviendas/').data['count'],0)
        self.assertEqual(self.client.post('/api/viviendas/', {'codigo':'OP-1','terreno':self.punto.terreno_id,'tipo':'casa'}).status_code,403)
        self.assertEqual(self.client.post('/api/invitaciones/', {'nombre_invitado':'Amiga Demo','acceso':self.punto.pk}).status_code,403)
        self.assertEqual(self.client.get('/api/intentos-acceso/').data['count'],0)


class CanjeConcurrenteTests(TransactionTestCase):
    def test_dos_canjes_concurrentes_un_solo_exito(self):
        call_command('seed_demo', stdout=io.StringIO())
        user=get_user_model().objects.get(username='carla')
        punto=PuntoAcceso.objects.get(nombre='Portón Demo Norte')
        inv=emitir(user,punto.pk,'Invitado Concurrente')
        code=inv.codigo_qr
        barrier=Barrier(2)
        def task():
            close_old_connections()
            barrier.wait(timeout=10)
            try:
                return canjear(code,punto.pk)[0].resultado
            finally:
                connection.close()
        with ThreadPoolExecutor(max_workers=2) as pool:
            results=list(pool.map(lambda _:task(),range(2)))
        self.assertCountEqual(results,['permitido','denegado'])
        self.assertEqual(Intento.objects.filter(invitacion=inv).count(),2)
        self.assertEqual(Intento.objects.filter(invitacion=inv,resultado='permitido').count(),1)
        inv.refresh_from_db(); self.assertEqual(inv.estado,'utilizada')
