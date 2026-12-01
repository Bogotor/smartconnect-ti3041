"""Genera colección Postman v2.1 para importar en Apidog y repetir por HTTP."""
import json
from pathlib import Path

items = []

def add(name, method, path, expected, body=None, token='support_access', capture=None, checks=None, before=None):
    headers = [{'key': 'Content-Type', 'value': 'application/json'}]
    if token:
        headers.append({'key': 'Authorization', 'value': 'Bearer {{' + token + '}}'})
    req = {'method': method, 'header': headers, 'url': '{{base_url}}' + path,
           'description': f'Estado esperado: {expected}. Ejecutar en orden con entorno generado por seed_demo.'}
    if body is not None:
        req['body'] = {'mode': 'raw', 'raw': json.dumps(body, ensure_ascii=False), 'options': {'raw': {'language': 'json'}}}
    js = [f'pm.test("HTTP {expected}", function () {{ pm.response.to.have.status({expected}); }});']
    if capture or checks:
        js += ['const data = pm.response.json();']
    for variable, field in (capture or {}).items():
        expression = 'data' if field == '$' else 'data.' + field
        js.append(f'pm.environment.set("{variable}", JSON.stringify({expression}));' if field == '$' else f'pm.environment.set("{variable}", {expression});')
    for check in checks or []:
        if check['type'] == 'equals_snapshot':
            js.append(f'pm.test("Estado conservado", () => pm.expect(data).to.eql(JSON.parse(pm.environment.get("{check["variable"]}"))));')
        if check['type'] == 'contains_person':
            js.append(f'pm.test("Asignación persistida", () => pm.expect(data.some(x => x.persona === Number(pm.environment.get("{check["variable"]}")))).to.eql(true));')
        if check['type'] == 'excludes_id':
            js.append(f'pm.test("Listado filtrado", () => pm.expect(data.some(x => x.id === Number(pm.environment.get("{check["variable"]}")))).to.eql(false));')
        if check['type'] == 'field':
            js.append(f'pm.test("Valor persistido", () => pm.expect(data.{check["field"]}).to.eql({json.dumps(check["value"])}));')
    item = {'name': f'{len(items)+1:02d} · {name}', 'request': req, 'event': [{'listen': 'test', 'script': {'type': 'text/javascript', 'exec': js}}],
            'x-smartconnect': {'expected': expected, 'capture': capture or {}, 'checks': checks or []}}
    if before:
        item['event'].insert(0, {'listen': 'prerequest', 'script': {'type': 'text/javascript', 'exec': before}})
    items.append(item)


def login(username, prefix, initial=False):
    add('Login ' + username, 'POST', '/api/token/', 200,
        {'username': username, 'password': '{{demo_password}}'}, token=None,
        capture={prefix + '_access': 'access', prefix + '_refresh': 'refresh'},
        before=['pm.environment.set("run_id", Date.now().toString());'] if initial else None)

login('soporte', 'support', initial=True)
add('Sin JWT', 'GET', '/api/personas/', 401, token=None)
add('JWT inválido', 'GET', '/api/terrenos/', 401, token='invalid_token')
add('Renovar access', 'POST', '/api/token/refresh/', 200, {'refresh': '{{support_refresh}}'}, token=None, capture={'support_access': 'access'})

examples = [
    ('personas', {'identificador': 'APIDOG-{{run_id}}', 'nombre': 'Temporal', 'email': 'demo@example.invalid'}, {'nombre': 'Editado'}, {'nombre': 'Parcial'}, 'nombre'),
    ('terrenos', {'nombre': 'Terreno temporal', 'direccion': 'Ficticia 999', 'administrador': '{{persona_ana}}'}, {'nombre': 'Editado'}, {'nombre': 'Parcial'}, 'nombre'),
    ('viviendas', {'terreno': '{{terreno_norte}}', 'codigo': 'API-{{run_id}}', 'tipo': 'casa'}, {'tipo': 'departamento'}, {'tipo': 'casa'}, 'tipo'),
    ('accesos', {'terreno': '{{terreno_norte}}', 'vivienda': None, 'nombre': 'Temporal', 'activo': True}, {'nombre': 'Editado'}, {'nombre': 'Parcial'}, 'nombre'),
]
for resource, data, put_change, patch, field in examples:
    variable = resource + '_id'
    detail = '/api/' + resource + '/{{' + variable + '}}/'
    add(resource + ': crear', 'POST', '/api/' + resource + '/', 201, data, capture={variable: 'id'})
    add(resource + ': listar', 'GET', '/api/' + resource + '/', 200)
    add(resource + ': detalle', 'GET', detail, 200)
    add(resource + ': PUT', 'PUT', detail, 200, dict(data, **put_change))
    add(resource + ': persistencia PUT', 'GET', detail, 200, checks=[{'type': 'field', 'field': field, 'value': put_change[field]}])
    add(resource + ': PATCH', 'PATCH', detail, 200, patch)
    add(resource + ': persistencia PATCH', 'GET', detail, 200, checks=[{'type': 'field', 'field': field, 'value': patch[field]}])
    add(resource + ': borrar', 'DELETE', detail, 204)
    add(resource + ': ya no existe', 'GET', detail, 404)

add('Borrado con relaciones protegido', 'DELETE', '/api/terrenos/{{terreno_norte}}/', 409)
add('Punto y vivienda de terrenos distintos', 'POST', '/api/accesos/', 400,
    {'terreno': '{{terreno_externo}}', 'vivienda': '{{vivienda_n1}}', 'nombre': 'Inválido'})
add('Crear vivienda de demostración del negocio', 'POST', '/api/viviendas/', 201,
    {'terreno': '{{terreno_norte}}', 'codigo': 'NEG-{{run_id}}', 'tipo': 'casa'}, capture={'business_house': 'id'})
add('Soporte concede administración a Carla', 'POST', '/api/viviendas/{{business_house}}/asignar-persona/', 201,
    {'persona': '{{persona_carla}}', 'tipo': 'propietario_administrador'})
login('carla', 'owner')
add('Listado filtrado de viviendas', 'GET', '/api/viviendas/', 200, token='owner_access', checks=[{'type': 'excludes_id', 'variable': 'vivienda_externa'}])
add('Asignar arrendatario', 'POST', '/api/viviendas/{{business_house}}/asignar-persona/', 201,
    {'persona': '{{persona_diego}}', 'tipo': 'arrendatario'}, token='owner_access')
add('Persistencia antes de rechazos', 'GET', '/api/viviendas/{{business_house}}/participantes/', 200,
    token='owner_access', capture={'before_reject': '$'}, checks=[{'type': 'contains_person', 'variable': 'persona_diego'}])
add('Duplicado sin sobrescritura', 'POST', '/api/viviendas/{{business_house}}/asignar-persona/', 409,
    {'persona': '{{persona_diego}}', 'tipo': 'propietario'}, token='owner_access')
add('No puede conceder administrador', 'POST', '/api/viviendas/{{business_house}}/asignar-persona/', 403,
    {'persona': '{{persona_elena}}', 'tipo': 'propietario_administrador'}, token='owner_access')
add('Vivienda fuera de ámbito', 'POST', '/api/viviendas/{{vivienda_externa}}/asignar-persona/', 403,
    {'persona': '{{persona_diego}}', 'tipo': 'conviviente'}, token='owner_access')
add('Estado conservado tras rechazo', 'GET', '/api/viviendas/{{business_house}}/participantes/', 200,
    token='owner_access', checks=[{'type': 'equals_snapshot', 'variable': 'before_reject'}])
login('elena', 'resident')
add('Arrendatario no asigna en su vivienda', 'POST', '/api/viviendas/{{vivienda_n1}}/asignar-persona/', 403,
    {'persona': '{{persona_diego}}', 'tipo': 'conviviente'}, token='resident_access')
login('ana', 'manager')
add('Administra Norte', 'PATCH', '/api/terrenos/{{terreno_norte}}/', 200, {'direccion': 'Calle Ficticia 100'}, token='manager_access')
add('Arrendar en Externo no da administración', 'PATCH', '/api/terrenos/{{terreno_externo}}/', 403, {'direccion': 'No autorizado'}, token='manager_access')

collection = {'info': {'name': 'SmartConnect TI3041 — CRUD, negocio y JWT',
    'schema': 'https://schema.getpostman.com/json/collection/v2.1.0/collection.json',
    'description': 'Datos ficticios. Ejecutar en orden. La prueba de negocio conserva una vivienda con dos participantes por ejecución; los CRUD temporales se eliminan. No se ha ejecutado en la interfaz de Apidog.'},
    'variable': [{'key': 'invalid_token', 'value': 'invalid'}], 'item': items}
path = Path(__file__).resolve().parents[1] / 'apidog' / 'SmartConnect.postman_collection.json'
path.write_text(json.dumps(collection, ensure_ascii=False, indent=2))
print(f'{len(items)} peticiones generadas')
