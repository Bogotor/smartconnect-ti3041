"""Repite las peticiones y aserciones de la colección por HTTP; no controla Apidog."""
import argparse
import json
import re
import time
import urllib.request
import urllib.error
from pathlib import Path


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--environment', default='apidog/demo.environment.json')
    parser.add_argument('--evidence', help='Guardar evidencia JSON sin credenciales ni códigos QR')
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    env = json.loads(Path(args.environment).read_text())
    variables = {v['key']: str(v['value']) for v in env['values'] if v.get('enabled', True)}
    collection = json.loads((root / 'apidog/SmartConnect.postman_collection.json').read_text())
    variables.update({v['key']: str(v['value']) for v in collection.get('variable', [])})
    variables['run_id'] = str(time.time_ns())

    def render(s):
        return re.sub(r'\{\{(\w+)\}\}', lambda m: variables[m[1]], s)

    evidence = []
    def redact(value):
        if isinstance(value, dict):
            return {k: ('[OCULTO]' if k in ['password','access','refresh','codigo_qr','credencial_dispositivo','nonce'] else redact(v)) for k,v in value.items()}
        if isinstance(value, list): return [redact(v) for v in value]
        return value

    for item in collection['item']:
        spec = item['request']; expected = item['x-smartconnect']
        url = spec['url']['raw'] if isinstance(spec['url'], dict) else spec['url']
        body = render(spec['body']['raw']).encode() if 'body' in spec else None
        request = urllib.request.Request(render(url), data=body, method=spec['method'],
                                         headers={h['key']: render(h['value']) for h in spec['header']})
        try:
            with urllib.request.urlopen(request, timeout=15) as response:
                code, raw = response.status, response.read()
        except urllib.error.HTTPError as response:
            code, raw = response.code, response.read()
        if code != expected['expected']:
            raise AssertionError(f'{item["name"]}: HTTP {code}, esperado {expected["expected"]}')
        data = json.loads(raw) if raw and expected.get('json', True) else None
        rows = data if isinstance(data, list) else (data or {}).get('results', [])
        for variable, field in expected['capture'].items():
            variables[variable] = json.dumps(data) if field == '$' else str(data[field])
        for check in expected['checks']:
            kind = check['type']
            if kind == 'equals_snapshot':
                assert data == json.loads(variables[check['variable']]), item['name']
            elif kind == 'contains_person':
                assert any(x['persona'] == int(variables[check['variable']]) for x in rows), item['name']
            elif kind == 'excludes_id':
                assert all(x['id'] != int(variables[check['variable']]) for x in rows), item['name']
            elif kind == 'field':
                assert data[check['field']] == check['value'], item['name']
            elif kind == 'variable_field':
                assert data[check['field']] == int(variables[check['variable']]), item['name']
            elif kind == 'array_min_length':
                assert (len(data) if isinstance(data, list) else data['count']) >= check['value'], item['name']
            elif kind == 'array_length':
                assert (len(data) if isinstance(data, list) else data['count']) == check['value'], item['name']
            elif kind == 'history_rows':
                value = int(variables[check['variable']]) if 'variable' in check else check['value']
                assert all(x[check['field']] == value for x in data['results']), item['name']
            elif kind == 'history_page':
                from datetime import datetime
                assert data['count'] >= 20 and len(data['results']) == 10 and isinstance(data['next'], str), item['name']
                keys = [(datetime.fromisoformat(x['fecha'].replace('Z', '+00:00')), x['id']) for x in data['results']]
                assert keys == sorted(keys, reverse=True), item['name']
            elif kind == 'history_disjoint':
                previous = json.loads(variables[check['variable']])
                assert {x['id'] for x in data['results']}.isdisjoint(x['id'] for x in previous['results']), item['name']
            elif kind == 'absent':
                assert check['field'] not in data, item['name']
            elif kind == 'string_variable_field':
                assert data[check['field']] == variables[check['variable']], item['name']
            else:
                raise AssertionError(f'Aserción desconocida: {kind}')
        evidence.append({'name': item['name'], 'method': spec['method'], 'url': render(url), 'request': redact(json.loads(body)) if body else None, 'status': code, 'response': redact(data) if data is not None else '[Imagen SVG protegida]'})
        print(f'{item["name"]}: HTTP {code} OK')
    if args.evidence:
        Path(args.evidence).write_text(json.dumps(evidence,ensure_ascii=False,indent=2))
    print(f'TOTAL: {len(collection["item"])} peticiones y sus aserciones correctas. Ejecución HTTP, no interfaz Apidog.')


if __name__ == '__main__':
    main()
