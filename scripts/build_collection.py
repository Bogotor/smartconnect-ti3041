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
        if check['type'] == 'variable_field':
            js.append(f'pm.test("Identidad y recurso desde servidor", () => pm.expect(data.{check["field"]}).to.eql(Number(pm.environment.get("{check["variable"]}"))));')
        if check['type'] == 'array_min_length':
            js.append(f'pm.test("Volumen de semillas", () => pm.expect(data.length).to.be.at.least({check["value"]}));')
        if check['type'] == 'array_length':
            js.append(f'pm.test("Cantidad del listado", () => pm.expect(data.length).to.eql({check["value"]}));')
        if check['type'] == 'history_rows':
            value = f'Number(pm.environment.get("{check["variable"]}"))' if 'variable' in check else json.dumps(check['value'])
            js.append(f'pm.test("Ámbito y filtros del historial", () => pm.expect(data.results.every(x => x.{check["field"]} === {value})).to.eql(true));')
        if check['type'] == 'history_page':
            js += [f'pm.test("Paginación", () => {{ pm.expect(data.count).to.be.at.least(20); pm.expect(data.results.length).to.eql(10); pm.expect(data.next).to.be.a("string"); }});',
                   'pm.test("Orden por fecha e ID descendentes", () => pm.expect(data.results.every((x,i,a) => i === 0 || Date.parse(a[i-1].fecha) > Date.parse(x.fecha) || (Date.parse(a[i-1].fecha) === Date.parse(x.fecha) && (a[i-1].fecha > x.fecha || (a[i-1].fecha === x.fecha && a[i-1].id > x.id))))).to.eql(true));']
        if check['type'] == 'history_disjoint':
            js.append(f'pm.test("Páginas sin repetidos", () => {{ const prev = JSON.parse(pm.environment.get("{check["variable"]}")); pm.expect(data.results.every(x => !prev.results.some(p => p.id === x.id))).to.eql(true); }});')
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
    add(resource + ': listar', 'GET', '/api/' + resource + '/', 200, checks=[{'type': 'array_min_length', 'value': 100}])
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

# Clase 4: los intentos son operaciones reales, no filas de historial inventadas por la semilla.
add('Historial sin JWT', 'GET', '/api/intentos-acceso/', 401, token=None)
add('Intentar acceso sin JWT', 'POST', '/api/intentos-acceso/', 401, {'acceso': '{{acceso_compartido}}'}, token=None)
add('Residente autorizado', 'POST', '/api/intentos-acceso/', 201, {'acceso': '{{acceso_compartido}}'}, token='resident_access',
    capture={'intento_residente': 'id'}, checks=[{'type': 'field', 'field': 'resultado', 'value': 'permitido'},
                                               {'type': 'variable_field', 'field': 'persona', 'variable': 'persona_elena'}])
add('Residente sin permiso para la puerta', 'POST', '/api/intentos-acceso/', 201, {'acceso': '{{acceso_privado}}'}, token='resident_access',
    capture={'intento_denegado': 'id'}, checks=[{'type': 'field', 'field': 'resultado', 'value': 'denegado'}])
add('Acceso deshabilitado deja registro', 'POST', '/api/intentos-acceso/', 201, {'acceso': '{{acceso_deshabilitado}}'}, token='resident_access',
    checks=[{'type': 'field', 'field': 'motivo', 'value': 'acceso_deshabilitado'}])
login('fabian', 'worker')
add('Trabajador sin vivienda', 'GET', '/api/viviendas/', 200, token='worker_access', checks=[{'type': 'array_length', 'value': 0}])
add('Trabajador autorizado', 'POST', '/api/intentos-acceso/', 201, {'acceso': '{{acceso_compartido}}'}, token='worker_access',
    capture={'intento_trabajador': 'id'}, checks=[{'type': 'field', 'field': 'resultado', 'value': 'permitido'},
                                                {'type': 'variable_field', 'field': 'persona', 'variable': 'persona_fabian'}])
add('Trabajador consulta solo sus datos', 'GET', '/api/intentos-acceso/', 200, token='worker_access',
    checks=[{'type': 'history_rows', 'field': 'persona', 'variable': 'persona_fabian'}])
add('Residente no consulta intento ajeno', 'GET', '/api/intentos-acceso/{{intento_trabajador}}/', 403, token='resident_access')
add('Residente ve intento persistido', 'GET', '/api/intentos-acceso/{{intento_residente}}/', 200, token='resident_access',
    checks=[{'type': 'field', 'field': 'resultado', 'value': 'permitido'}])
add('Propietario no ve todo el historial del terreno', 'GET', '/api/intentos-acceso/{{intento_trabajador}}/', 403, token='owner_access')
login('bruno', 'external_manager')
add('Intento del terreno externo', 'POST', '/api/intentos-acceso/', 201, {'acceso': '{{acceso_externo}}'}, token='external_manager_access',
    capture={'intento_externo': 'id'}, checks=[{'type': 'field', 'field': 'resultado', 'value': 'permitido'}])
add('Ana no ve historial externo por arrendar allí', 'GET', '/api/intentos-acceso/{{intento_externo}}/', 403, token='manager_access')

for numero in range(1, 22):
    add(f'Generar historial real para paginar {numero:02d}', 'POST', '/api/intentos-acceso/', 201,
        {'acceso': '{{acceso_compartido}}'}, token='resident_access', checks=[{'type': 'field', 'field': 'resultado', 'value': 'permitido'}])

add('Administrador: primera página de su terreno', 'GET', '/api/intentos-acceso/?terreno={{terreno_norte}}', 200,
    token='manager_access', capture={'history_page_one': '$'},
    checks=[{'type': 'history_page'}, {'type': 'history_rows', 'field': 'terreno', 'variable': 'terreno_norte'}])
add('Administrador: segunda página sin repetidos', 'GET', '/api/intentos-acceso/?terreno={{terreno_norte}}&page=2', 200,
    token='manager_access', checks=[{'type': 'history_page'}, {'type': 'history_disjoint', 'variable': 'history_page_one'},
                                  {'type': 'history_rows', 'field': 'terreno', 'variable': 'terreno_norte'}])
add('Filtrar denegados', 'GET', '/api/intentos-acceso/?resultado=denegado&terreno={{terreno_norte}}', 200,
    token='manager_access', checks=[{'type': 'history_rows', 'field': 'resultado', 'value': 'denegado'}])
add('Combinar persona, acceso, resultado y fechas', 'GET',
    '/api/intentos-acceso/?persona={{persona_elena}}&acceso={{acceso_compartido}}&resultado=permitido&fecha_desde=2000-01-01&fecha_hasta=2100-01-01',
    200, token='manager_access', checks=[{'type': 'history_rows', 'field': 'persona', 'variable': 'persona_elena'},
                                       {'type': 'history_rows', 'field': 'acceso', 'variable': 'acceso_compartido'},
                                       {'type': 'history_rows', 'field': 'resultado', 'value': 'permitido'}])
add('Filtrar persona ajena no amplía permisos', 'GET', '/api/intentos-acceso/?persona={{persona_fabian}}', 200,
    token='resident_access', checks=[{'type': 'field', 'field': 'count', 'value': 0}])
add('Administrador no amplía alcance filtrando terreno ajeno', 'GET', '/api/intentos-acceso/?terreno={{terreno_externo}}', 200,
    token='manager_access', checks=[{'type': 'field', 'field': 'count', 'value': 0}])
add('Rango invertido', 'GET', '/api/intentos-acceso/?fecha_desde=2026-12-04&fecha_hasta=2026-12-03', 400, token='manager_access')
add('Estado antes de peticiones rechazadas', 'GET', '/api/intentos-acceso/', 200, token='resident_access', capture={'history_before_reject': '$'},
    checks=[{'type': 'history_rows', 'field': 'persona', 'variable': 'persona_elena'}])
add('Intento sin acceso', 'POST', '/api/intentos-acceso/', 400, {}, token='resident_access')
add('Acceso inexistente', 'POST', '/api/intentos-acceso/', 404, {'acceso': 999999999}, token='resident_access')
add('No se puede suplantar persona ni resultado', 'POST', '/api/intentos-acceso/', 400,
    {'acceso': '{{acceso_compartido}}', 'persona': '{{persona_fabian}}', 'resultado': 'permitido'}, token='resident_access')
add('No se modifica el historial', 'PATCH', '/api/intentos-acceso/{{intento_denegado}}/', 403, {'resultado': 'permitido'}, token='resident_access')
add('No se elimina el historial', 'DELETE', '/api/intentos-acceso/{{intento_denegado}}/', 403, token='resident_access')
add('Rechazos conservan historial', 'GET', '/api/intentos-acceso/', 200, token='resident_access',
    checks=[{'type': 'equals_snapshot', 'variable': 'history_before_reject'}])
add('Denegación original conservada', 'GET', '/api/intentos-acceso/{{intento_denegado}}/', 200, token='resident_access',
    checks=[{'type': 'field', 'field': 'resultado', 'value': 'denegado'}])

collection = {'info': {'name': 'SmartConnect TI3041 — Clases 3 y 4: CRUD, JWT, accesos e historial',
    'schema': 'https://schema.getpostman.com/json/collection/v2.1.0/collection.json',
    'description': 'Datos ficticios. Ejecutar en orden. Conserva una vivienda con dos participantes e intentos de acceso reales por ejecución; los CRUD temporales se eliminan. No se ha ejecutado en la interfaz de Apidog.'},
    'variable': [{'key': 'invalid_token', 'value': 'invalid'}], 'item': items}
path = Path(__file__).resolve().parents[1] / 'apidog' / 'SmartConnect.postman_collection.json'
path.write_text(json.dumps(collection, ensure_ascii=False, indent=2))
print(f'{len(items)} peticiones generadas')
