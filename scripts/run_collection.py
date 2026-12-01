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
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    env = json.loads(Path(args.environment).read_text())
    variables = {v['key']: str(v['value']) for v in env['values'] if v.get('enabled', True)}
    collection = json.loads((root / 'apidog/SmartConnect.postman_collection.json').read_text())
    variables.update({v['key']: str(v['value']) for v in collection.get('variable', [])})
    variables['run_id'] = str(time.time_ns())

    def render(s):
        return re.sub(r'\{\{(\w+)\}\}', lambda m: variables[m[1]], s)

    for item in collection['item']:
        spec = item['request']; expected = item['x-smartconnect']
        body = render(spec['body']['raw']).encode() if 'body' in spec else None
        request = urllib.request.Request(render(spec['url']), data=body, method=spec['method'],
                                         headers={h['key']: render(h['value']) for h in spec['header']})
        try:
            with urllib.request.urlopen(request, timeout=15) as response:
                code, raw = response.status, response.read()
        except urllib.error.HTTPError as response:
            code, raw = response.code, response.read()
        if code != expected['expected']:
            raise AssertionError(f'{item["name"]}: HTTP {code}, esperado {expected["expected"]}')
        data = json.loads(raw) if raw else None
        for variable, field in expected['capture'].items():
            variables[variable] = json.dumps(data) if field == '$' else str(data[field])
        for check in expected['checks']:
            kind = check['type']
            if kind == 'equals_snapshot':
                assert data == json.loads(variables[check['variable']]), item['name']
            elif kind == 'contains_person':
                assert any(x['persona'] == int(variables[check['variable']]) for x in data), item['name']
            elif kind == 'excludes_id':
                assert all(x['id'] != int(variables[check['variable']]) for x in data), item['name']
            elif kind == 'field':
                assert data[check['field']] == check['value'], item['name']
        print(f'{item["name"]}: HTTP {code} OK')
    print(f'TOTAL: {len(collection["item"])} peticiones y sus aserciones correctas. Ejecución HTTP, no interfaz Apidog.')


if __name__ == '__main__':
    main()
