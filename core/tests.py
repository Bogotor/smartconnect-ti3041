from datetime import timedelta
from django.contrib.auth import get_user_model
from django.db import IntegrityError, transaction
from django.core.management import call_command
from rest_framework.test import APITestCase, APIClient
from rest_framework_simplejwt.tokens import AccessToken
from .models import Persona, Terreno, Vivienda, Participacion, PuntoAcceso, Trabajo, Autorizacion


class SmartConnectTests(APITestCase):
    @classmethod
    def setUpTestData(cls):
        User = get_user_model()
        cls.users, cls.people = {}, {}
        for name in ['root', 'ana', 'bruno', 'owner', 'resident', 'candidate', 'staff', 'unlinked']:
            u = User.objects.create_user(name, password='test-password-2026', is_superuser=name == 'root', is_staff=name in ['root', 'staff'])
            cls.users[name] = u
            if name != 'unlinked':
                cls.people[name] = Persona.objects.create(identificador=f'TEST-{name}', nombre=name, usuario=u)
        cls.t1 = Terreno.objects.create(nombre='Uno', direccion='Uno 1', administrador=cls.people['ana'])
        cls.t2 = Terreno.objects.create(nombre='Dos', direccion='Dos 2', administrador=cls.people['bruno'])
        cls.t3 = Terreno.objects.create(nombre='Tres', direccion='Tres 3', administrador=cls.people['ana'])
        cls.v1 = Vivienda.objects.create(terreno=cls.t1, codigo='1', tipo='casa')
        cls.v2 = Vivienda.objects.create(terreno=cls.t2, codigo='2', tipo='departamento')
        cls.v3 = Vivienda.objects.create(terreno=cls.t1, codigo='3', tipo='casa')
        for name, vivienda, tipo in [('owner', cls.v1, 'propietario_administrador'), ('owner', cls.v3, 'propietario_administrador'),
                                     ('candidate', cls.v3, 'conviviente'), ('resident', cls.v1, 'arrendatario'),
                                     ('ana', cls.v2, 'arrendatario')]:
            Participacion.objects.create(persona=cls.people[name], vivienda=vivienda, tipo=tipo)
        cls.punto = PuntoAcceso.objects.create(terreno=cls.t1, nombre='Compartido')
        Trabajo.objects.create(persona=cls.people['candidate'], terreno=cls.t1, funcion='Jardín')
        Autorizacion.objects.create(persona=cls.people['candidate'], punto=cls.punto)

    def login(self, name):
        response = self.client.post('/api/token/', {'username': name, 'password': 'test-password-2026'}, format='json')
        self.assertEqual(response.status_code, 200)
        self.client.credentials(HTTP_AUTHORIZATION='Bearer ' + response.data['access'])
        return response.data

    def assign(self, vivienda=None, name='candidate', tipo='arrendatario'):
        return self.client.post(f'/api/viviendas/{(vivienda or self.v1).pk}/asignar-persona/',
                                {'persona': self.people[name].pk, 'tipo': tipo}, format='json')

    def test_401_all_protected_resources_and_business(self):
        for path in ['/api/', '/api/personas/', '/api/terrenos/', '/api/viviendas/', '/api/accesos/', f'/api/viviendas/{self.v1.pk}/participantes/']:
            self.assertEqual(self.client.get(path).status_code, 401)
        self.assertEqual(self.assign().status_code, 401)

    def test_jwt_refresh_and_invalid_credentials(self):
        self.assertEqual(self.client.post('/api/token/', {'username': 'ana', 'password': 'wrong'}).status_code, 401)
        tokens = self.login('ana')
        r = self.client.post('/api/token/refresh/', {'refresh': tokens['refresh']})
        self.assertEqual(r.status_code, 200)
        self.client.credentials(HTTP_AUTHORIZATION='Bearer ' + r.data['access'])
        self.assertEqual(self.client.get('/api/terrenos/').status_code, 200)
        for token in ['invalid', tokens['refresh']]:
            self.client.credentials(HTTP_AUTHORIZATION='Bearer ' + token)
            self.assertEqual(self.client.get('/api/terrenos/').status_code, 401)
        expired = AccessToken.for_user(self.users['ana'])
        expired.set_exp(lifetime=timedelta(seconds=-5))
        self.client.credentials(HTTP_AUTHORIZATION='Bearer ' + str(expired))
        self.assertEqual(self.client.get('/api/terrenos/').status_code, 401)
        self.assertEqual(self.client.post('/api/token/refresh/', {'refresh': tokens['access']}).status_code, 401)

    def test_four_full_cruds_persist_and_delete(self):
        self.login('root')
        examples = [
            ('personas', {'identificador': 'CRUD-DEMO', 'nombre': 'Inicial', 'email': ''}, {'nombre': 'Nuevo'}),
            ('terrenos', {'nombre': 'Inicial', 'direccion': 'Ficticia', 'administrador': self.people['ana'].pk}, {'nombre': 'Nuevo'}),
            ('viviendas', {'terreno': self.t1.pk, 'codigo': 'CRUD-DEMO', 'tipo': 'casa'}, {'tipo': 'departamento'}),
            ('accesos', {'terreno': self.t1.pk, 'vivienda': None, 'nombre': 'Inicial', 'activo': True}, {'nombre': 'Nuevo'}),
        ]
        models = [Persona, Terreno, Vivienda, PuntoAcceso]
        for (resource, data, changes), model in zip(examples, models):
            with self.subTest(resource=resource):
                base = f'/api/{resource}/'
                r = self.client.post(base, data, format='json')
                self.assertEqual(r.status_code, 201, r.data)
                pk = r.data['id']; detail = f'{base}{pk}/'
                self.assertEqual(self.client.get(base).status_code, 200)
                self.assertEqual(self.client.get(detail).status_code, 200)
                self.assertTrue(model.objects.filter(pk=pk).exists())
                updated = dict(data, **changes)
                self.assertEqual(self.client.put(detail, updated, format='json').status_code, 200)
                for key, value in changes.items():
                    self.assertEqual(getattr(model.objects.get(pk=pk), key), value)
                self.assertEqual(self.client.patch(detail, data, format='json').status_code, 200)
                # Una sesión HTTP nueva vuelve a leer los datos almacenados.
                reader = APIClient(); reader.credentials(HTTP_AUTHORIZATION=self.client._credentials['HTTP_AUTHORIZATION'])
                self.assertEqual(reader.get(detail).data['id'], pk)
                self.assertEqual(self.client.delete(detail).status_code, 204)
                self.assertFalse(model.objects.filter(pk=pk).exists())
                self.assertEqual(self.client.get(detail).status_code, 404)

    def test_assignment_persists_and_duplicate_does_not_change_state(self):
        self.login('owner')
        r = self.assign()
        self.assertEqual(r.status_code, 201, r.data)
        saved = Participacion.objects.get(pk=r.data['id'])
        self.assertEqual(saved.asignada_por_id, self.users['owner'].pk)
        self.assertEqual(saved.tipo, 'arrendatario')
        before = list(Participacion.objects.values())
        self.assertEqual(self.assign(tipo='propietario').status_code, 409)
        self.assertEqual(list(Participacion.objects.values()), before)
        self.assertIn(r.data['id'], [p['id'] for p in self.client.get(f'/api/viviendas/{self.v1.pk}/participantes/').data['results']])

    def test_403_rejected_assignment_preserves_database(self):
        for actor, house, tipo in [('resident', self.v1, 'arrendatario'), ('owner', self.v2, 'arrendatario'),
                                   ('owner', self.v1, 'propietario_administrador'), ('ana', self.v2, 'conviviente')]:
            self.login(actor)
            before = list(Participacion.objects.values())
            self.assertEqual(self.assign(house, tipo=tipo).status_code, 403)
            self.assertEqual(list(Participacion.objects.values()), before)

    def test_terrain_admin_can_grant_administrator(self):
        self.login('ana')
        self.assertEqual(self.assign(tipo='propietario_administrador').status_code, 201)

    def test_out_of_scope_target_rejected(self):
        self.login('owner')
        self.assertEqual(self.assign(name='bruno').status_code, 403)
        self.assertFalse(Participacion.objects.filter(persona=self.people['bruno'], vivienda=self.v1).exists())

    def test_domain_roles_vary_by_terrain(self):
        self.login('ana')
        self.assertEqual(self.client.patch(f'/api/terrenos/{self.t1.pk}/', {'nombre': 'Permitido'}).status_code, 200)
        self.assertEqual(self.client.patch(f'/api/terrenos/{self.t2.pk}/', {'nombre': 'Prohibido'}).status_code, 403)
        self.t2.refresh_from_db(); self.assertEqual(self.t2.nombre, 'Dos')
        self.assertEqual(self.client.post('/api/viviendas/', {'terreno': self.t3.pk, 'codigo': 'OK', 'tipo': 'casa'}).status_code, 201)

    def test_lists_filtered_and_detail_403(self):
        self.login('owner')
        self.assertEqual({v['id'] for v in self.client.get('/api/viviendas/').data['results']}, {self.v1.pk, self.v3.pk})
        self.assertEqual(self.client.get(f'/api/viviendas/{self.v2.pk}/').status_code, 403)
        self.assertEqual(self.client.get('/api/viviendas/999999/').status_code, 404)
        self.assertEqual(self.client.get('/api/viviendas/no-es-id/').status_code, 404)
        self.assertNotIn(self.people['bruno'].pk, [p['id'] for p in self.client.get('/api/personas/').data['results']])
        self.login('unlinked')
        for resource in ['personas', 'terrenos', 'viviendas', 'accesos']:
            self.assertEqual(self.client.get(f'/api/{resource}/').data['results'], [])

    def test_worker_without_house_only_sees_authorized_points(self):
        Participacion.objects.filter(persona=self.people['candidate']).delete()
        other = PuntoAcceso.objects.create(terreno=self.t1, nombre='Privado')
        self.login('candidate')
        self.assertEqual(self.client.get('/api/viviendas/').data['results'], [])
        self.assertEqual([p['id'] for p in self.client.get('/api/accesos/').data['results']], [self.punto.pk])
        self.assertEqual(self.client.get(f'/api/accesos/{other.pk}/').status_code, 403)

    def test_staff_is_not_domain_authority_and_no_account_injection(self):
        self.login('staff')
        self.assertEqual(self.client.post('/api/personas/', {'identificador': 'NO', 'nombre': 'NO'}).status_code, 403)
        self.assertEqual(self.client.post('/api/viviendas/', {'terreno': self.t1.pk, 'codigo': 'NO', 'tipo': 'casa'}).status_code, 403)
        self.login('root')
        r = self.client.patch(f'/api/personas/{self.people["staff"].pk}/', {'usuario': self.users['root'].pk, 'is_superuser': True})
        self.assertEqual(r.status_code, 400)
        self.people['staff'].refresh_from_db()
        self.assertEqual(self.people['staff'].usuario_id, self.users['staff'].pk)
        self.users['staff'].refresh_from_db(); self.assertFalse(self.users['staff'].is_superuser)

    def test_infrastructure_scope_checked_on_creation_and_move(self):
        self.login('ana')
        for resource, payload in [('viviendas', {'terreno': self.t2.pk, 'codigo': 'x', 'tipo': 'casa'}),
                                  ('accesos', {'terreno': self.t2.pk, 'nombre': 'Punto ajeno'})]:
            self.assertEqual(self.client.post(f'/api/{resource}/', payload).status_code, 403)
        self.assertEqual(self.client.patch(f'/api/viviendas/{self.v1.pk}/', {'terreno': self.t2.pk}).status_code, 403)
        self.assertEqual(self.client.patch(f'/api/accesos/{self.punto.pk}/', {'terreno': self.t2.pk}).status_code, 403)
        self.assertEqual(self.client.patch(f'/api/terrenos/{self.t1.pk}/', {'administrador': self.people['bruno'].pk}).status_code, 403)
        self.v1.refresh_from_db(); self.assertEqual(self.v1.terreno_id, self.t1.pk)

    def test_relations_validation_and_protected_deletion(self):
        self.login('root')
        self.assertEqual(self.client.post('/api/accesos/', {'terreno': self.t2.pk, 'vivienda': self.v1.pk, 'nombre': 'Wrong'}).status_code, 400)
        PuntoAcceso.objects.create(terreno=self.t1, vivienda=self.v1, nombre='Privado')
        self.assertEqual(self.client.patch(f'/api/viviendas/{self.v1.pk}/', {'terreno': self.t2.pk}).status_code, 400)
        for resource, pk in [('terrenos', self.t1.pk), ('viviendas', self.v1.pk), ('personas', self.people['owner'].pk), ('accesos', self.punto.pk)]:
            self.assertEqual(self.client.delete(f'/api/{resource}/{pk}/').status_code, 409)
        self.assertTrue(Terreno.objects.filter(pk=self.t1.pk).exists())

    def test_bad_inputs_and_unique_constraint(self):
        self.login('root')
        self.assertEqual(self.assign(tipo='inventado').status_code, 400)
        self.assertEqual(self.client.post('/api/viviendas/', {'terreno': self.t1.pk, 'codigo': '1', 'tipo': 'casa'}).status_code, 400)
        self.assertEqual(self.client.post('/api/personas/', {'identificador': 'TEST-ana', 'nombre': 'Duplicado'}).status_code, 400)
        self.assertEqual(self.client.post('/api/viviendas/', {'terreno': 99999, 'codigo': 'x', 'tipo': 'casa'}).status_code, 400)
        with self.assertRaises(IntegrityError), transaction.atomic():
            Participacion.objects.create(persona=self.people['owner'], vivienda=self.v1, tipo='arrendatario')



class SeedTests(APITestCase):
    def test_seed_is_idempotent_and_does_not_reset_password(self):
        import io
        call_command('seed_demo', stdout=io.StringIO())
        self.assertEqual([m.objects.count() for m in [Persona, Terreno, Vivienda, PuntoAcceso]], [100, 100, 100, 100])
        tracked = [Persona, Terreno, Vivienda, PuntoAcceso, Participacion, Trabajo, Autorizacion]
        counts = [m.objects.count() for m in tracked]
        user = get_user_model().objects.get(username='ana'); user.set_password('changed-password'); user.save()
        call_command('seed_demo', stdout=io.StringIO())
        self.assertEqual(counts, [m.objects.count() for m in tracked])
        user.refresh_from_db(); self.assertTrue(user.check_password('changed-password'))
