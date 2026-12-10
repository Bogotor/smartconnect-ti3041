"""Dos canjes HTTP simultáneos de un código nuevo; nunca imprime credenciales."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
import urllib.request
from pathlib import Path
from threading import Barrier


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--environment', default='apidog/demo.environment.json')
    parser.add_argument('--evidence')
    args=parser.parse_args()
    env={x['key']:str(x['value']) for x in json.loads(Path(args.environment).read_text())['values']}
    base=env['base_url'].rstrip('/')
    def request(path, body=None, token=None):
        headers={'Content-Type':'application/json'}
        if token: headers['Authorization']='Bearer '+token
        req=urllib.request.Request(base+path, data=json.dumps(body).encode() if body is not None else None, headers=headers)
        with urllib.request.urlopen(req,timeout=30) as r: return json.load(r)
    login=request('/api/token/',{'username':'carla','password':env['demo_password']})
    invitation=request('/api/invitaciones/',{'nombre_invitado':'Invitado concurrente HTTP','acceso':int(env['acceso_compartido'])},login['access'])
    barrier=Barrier(2)
    def redeem():
        barrier.wait(timeout=10)
        return request('/api/accesos/invitacion/',{'codigo_qr':invitation['codigo_qr'],'acceso':int(env['acceso_compartido'])})
    with ThreadPoolExecutor(max_workers=2) as pool:
        results=list(pool.map(lambda _:redeem(),range(2)))
    assert sorted(x['resultado'] for x in results)==['denegado','permitido'], results
    history=request('/api/intentos-acceso/?invitacion='+str(invitation['id']),token=login['access'])
    assert history['count']==2
    assert sum(x['resultado']=='permitido' for x in history['results'])==1
    record={'base_url':base,'invitacion_id':invitation['id'],'resultados':results,'historial':history}
    if args.evidence: Path(args.evidence).write_text(json.dumps(record,ensure_ascii=False,indent=2))
    print('Concurrencia HTTP real: dos canjes, un permitido, un denegado y dos registros persistidos. Sin códigos ni tokens en la evidencia.')

if __name__=='__main__': main()
