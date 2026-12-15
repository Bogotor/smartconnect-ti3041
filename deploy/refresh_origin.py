"""Actualizar el origen tras reiniciar Learner Lab, sin crear recursos nuevos."""
import argparse
import json
from pathlib import Path
import boto3

p=argparse.ArgumentParser()
p.add_argument('--state', default='deploy/state.json')
p.add_argument('--execute', action='store_true')
a=p.parse_args()
f=Path(a.state);s=json.loads(f.read_text())
session=boto3.Session(region_name=s['region']);ec2=session.client('ec2')
i=ec2.describe_instances(InstanceIds=[s['instance_id']])['Reservations'][0]['Instances'][0]
if i['State']['Name']!='running':raise SystemExit('Inicia primero la instancia existente en el laboratorio.')
origin=i.get('PublicDnsName') or i.get('PublicIpAddress')
if not origin:raise SystemExit('La instancia no tiene origen público.')
print(json.dumps({'url':s['url'],'origen_anterior':s.get('origin'),'origen_actual':origin,'ejecutar':a.execute}))
if a.execute:
 session.client('apigatewayv2').update_integration(ApiId=s['api_id'],IntegrationId=s['integration_id'],IntegrationUri='http://'+origin)
 s.update(origin=origin,ip=i['PublicIpAddress']);f.write_text(json.dumps(s,indent=2));f.chmod(0o600)
 print('Origen actualizado; se conserva la URL HTTPS y la base de datos de la instancia.')
