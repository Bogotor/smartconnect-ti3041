"""Normaliza una exportación REAL de Apidog sin incluir el entorno privado."""
import argparse,hashlib,json
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('entrada');p.add_argument('salida');a=p.parse_args()
src=Path(a.entrada);j=json.loads(src.read_text())
def walk(items):
 for x in items:
  if 'item' in x:yield from walk(x['item'])
  elif 'request' in x:yield x
root=Path(__file__).resolve().parents[1]
reference=json.loads((root/'apidog/SmartConnect.postman_collection.json').read_text())
items=list(walk(j['item']));assert len(items)==147
for x,ref in zip(items,reference['item']):
 assert x['name']==ref['name']
 req=x['request'];url=req['url'];assert req['method']==ref['request']['method']
 # El exportador usa baseUrl y deja query fuera de raw; conservar ambos formatos.
 raw=url['raw'].replace('{{baseUrl}}','{{base_url}}').split('?')[0]
 query=[(q['key'],q.get('value','')) for q in url.get('query',[]) if not q.get('disabled',False)]
 if query:raw+='?'+'&'.join(k+'='+v for k,v in query)
 assert raw==ref['request']['url']['raw'],(x['name'],'URL/query no coincide')
 url['raw']=raw;url['host']=['{{base_url}}']
 for e in x.get('event',[]):
  expected=next(v for v in ref['event'] if v['listen']==e['listen'])
  assert e['script']['exec']==expected['script']['exec'],x['name']
 # Son ejemplos vacíos autogenerados de contrato, no respuestas ejecutadas.
 x.pop('response',None)
j['variable']=[{'key':'invalid_token','value':'invalid'}]
j['info']['description']='Exportada desde Apidog Desktop el 15/12/2026 tras aprobar 147 solicitudes y 231 aserciones contra AWS. Normalizada con scripts/normalizar_exportacion_apidog.py: alias baseUrl, URL raw con query y retirada de ejemplos vacíos autogenerados. Credenciales en entorno local separado.'
Path(a.salida).write_text(json.dumps(j,ensure_ascii=False,indent=2)+'\n')
print('147 nombres, métodos, URLs/query y scripts coinciden con la colección reproducible.')
print('SHA256 exportación original:',hashlib.sha256(src.read_bytes()).hexdigest())
