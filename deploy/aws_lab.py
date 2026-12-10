"""Despliegue de demostración en AWS Academy. Sin --execute solo inspecciona el plan.
Usa boto3 y las credenciales temporales que el propio laboratorio proporciona.
No crea IAM, usuarios o claves. Guarda estado y secretos fuera del historial Git.
"""
import argparse
import base64
import json
import os
from pathlib import Path
import secrets
import textwrap
import boto3


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--bundle', required=True)
    parser.add_argument('--region', default='us-east-1', choices=['us-east-1','us-west-2'])
    parser.add_argument('--execute', action='store_true')
    args=parser.parse_args()
    session=boto3.Session(region_name=args.region)
    account=session.client('sts').get_caller_identity()['Account']
    ec2=session.client('ec2'); api=session.client('apigatewayv2'); s3=session.client('s3')
    instances=[x for r in ec2.describe_instances(Filters=[{'Name':'instance-state-name','Values':['running','pending']}])['Reservations'] for x in r['Instances']]
    print(json.dumps({'region':args.region,'plan':'1 EC2 t3.micro, EBS 8 GiB, S3 privado y API Gateway HTTP con HTTPS',
                      'instancias_actuales':len(instances),'ejecutar':args.execute}))
    if not args.execute: return
    statefile=Path('deploy/state.json')
    if statefile.exists(): raise SystemExit('Ya existe deploy/state.json. Revisar recursos antes de repetir; no se crean duplicados a ciegas.')
    if len(instances)>=8: raise SystemExit('Se evita superar el límite de instancias del laboratorio.')
    bundle=Path(args.bundle)
    if not bundle.is_file(): raise SystemExit('Falta el ZIP de código.')
    state={'region':args.region,'account':account}
    def save():
        statefile.parent.mkdir(exist_ok=True)
        statefile.write_text(json.dumps(state,indent=2)); statefile.chmod(0o600)
    save()
    suffix=secrets.token_hex(4)
    bucket=f'smartconnect-final-{account}-{suffix}'
    kwargs={'Bucket':bucket}
    if args.region!='us-east-1': kwargs['CreateBucketConfiguration']={'LocationConstraint':args.region}
    s3.create_bucket(**kwargs); state['bucket']=bucket; save()
    s3.put_public_access_block(Bucket=bucket, PublicAccessBlockConfiguration={k:True for k in ['BlockPublicAcls','IgnorePublicAcls','BlockPublicPolicy','RestrictPublicBuckets']})
    s3.upload_file(str(bundle),bucket,'project.zip',ExtraArgs={'ServerSideEncryption':'AES256'})
    gateway=api.create_api(Name='SmartConnectFinal',ProtocolType='HTTP',Tags={'Project':'SmartConnectFinal'})
    state.update(api_id=gateway['ApiId'],url=gateway['ApiEndpoint']); save()
    vpc=ec2.describe_vpcs(Filters=[{'Name':'is-default','Values':['true']}])['Vpcs'][0]['VpcId']
    subnet=ec2.describe_subnets(Filters=[{'Name':'vpc-id','Values':[vpc]},{'Name':'default-for-az','Values':['true']}])['Subnets'][0]['SubnetId']
    sg=ec2.create_security_group(GroupName='smartconnect-'+suffix,Description='Origen de API de demostracion protegido por cabecera secreta',VpcId=vpc)['GroupId']
    state['security_group']=sg;save()
    ec2.authorize_security_group_ingress(GroupId=sg,IpPermissions=[{'IpProtocol':'tcp','FromPort':80,'ToPort':80,'IpRanges':[{'CidrIp':'0.0.0.0/0','Description':'Origen HTTP solo admite cabecera privada de API Gateway'}]}])
    django_key=secrets.token_urlsafe(60); demo_password=secrets.token_urlsafe(24); reader_secret=secrets.token_urlsafe(32); origin_secret=secrets.token_urlsafe(40)
    hostname=gateway['ApiEndpoint'].split('://',1)[1]
    env={'DJANGO_DEBUG':'0','DJANGO_SECRET_KEY':django_key,'DJANGO_ALLOWED_HOSTS':hostname+',localhost,127.0.0.1',
         'DJANGO_CSRF_TRUSTED_ORIGINS':gateway['ApiEndpoint'],'DJANGO_TRUST_PROXY':'1','DJANGO_SSL_REDIRECT':'1',
         'SMARTCONNECT_DB':'/var/lib/smartconnect/db.sqlite3','SMARTCONNECT_DEMO_PASSWORD':demo_password,
         'SMARTCONNECT_READER_SECRET':reader_secret,'SIMULAR_CERCANIA':'1'}
    env64=base64.b64encode('\n'.join(k+'='+json.dumps(v) for k,v in env.items()).encode()).decode()
    userdata=f'''#!/bin/bash
set -eu
exec > /var/log/smartconnect-bootstrap.log 2>&1
dnf install -y python3.12 python3.12-pip nginx unzip
mkdir -p /opt/smartconnect /var/lib/smartconnect
aws s3 cp s3://{bucket}/project.zip /tmp/project.zip --region {args.region}
unzip -q /tmp/project.zip -d /opt/sc-unpack
cp -a /opt/sc-unpack/smartconnect/. /opt/smartconnect/
echo {env64} | base64 -d > /etc/smartconnect.env
chmod 600 /etc/smartconnect.env
set -a
. /etc/smartconnect.env
set +a
cd /opt/smartconnect
python3.12 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python manage.py migrate --noinput
.venv/bin/python manage.py createcachetable
.venv/bin/python manage.py collectstatic --noinput
.venv/bin/python manage.py seed_demo --environment /var/lib/smartconnect/remote.environment.json
.venv/bin/python - <<'PY'
import json
from pathlib import Path
p=Path('/var/lib/smartconnect/remote.environment.json');e=json.loads(p.read_text())
for x in e['values']:
    if x['key']=='base_url': x['value']='{gateway['ApiEndpoint']}'
p.write_text(json.dumps(e,indent=2));p.chmod(0o600)
PY
chown -R ec2-user:ec2-user /var/lib/smartconnect
cat > /etc/systemd/system/smartconnect.service <<'SERVICE'
[Unit]
Description=SmartConnect API
After=network.target
[Service]
User=ec2-user
WorkingDirectory=/opt/smartconnect
EnvironmentFile=/etc/smartconnect.env
ExecStart=/opt/smartconnect/.venv/bin/gunicorn config.wsgi:application --bind 127.0.0.1:8000 --workers 1 --threads 4 --timeout 60
Restart=on-failure
PrivateTmp=true
NoNewPrivileges=true
[Install]
WantedBy=multi-user.target
SERVICE
cat > /etc/nginx/conf.d/smartconnect.conf <<'NGINX'
server {{
 listen 80 default_server;
 server_name _;
 if ($http_x_smartconnect_origin != "{origin_secret}") {{ return 403; }}
 location / {{
  proxy_pass http://127.0.0.1:8000;
  proxy_set_header Host $http_x_original_host;
  proxy_set_header X-Forwarded-Proto https;
  proxy_set_header X-Real-IP $remote_addr;
 }}
}}
NGINX
# Eliminar el bloque default del paquete sin tocar otras instancias o servicios.
python3.12 - <<'PY'
from pathlib import Path
p=Path('/etc/nginx/nginx.conf');s=p.read_text();start=s.find('    server {{')
if start>=0:
 depth=0;end=None
 for i in range(start,len(s)):
  if s[i]=='{{':depth+=1
  if s[i]=='}}':
   depth-=1
   if depth==0:end=i+1;break
 if end:s=s[:start]+s[end:]
p.write_text(s)
PY
systemctl daemon-reload
systemctl enable --now smartconnect
nginx -t
systemctl enable --now nginx
'''
    ami=session.client('ssm').get_parameter(Name='/aws/service/ami-amazon-linux-latest/al2023-ami-kernel-default-x86_64')['Parameter']['Value']
    root=ec2.describe_images(ImageIds=[ami])['Images'][0]['RootDeviceName']
    instance=ec2.run_instances(ImageId=ami,InstanceType='t3.micro',MinCount=1,MaxCount=1,
        IamInstanceProfile={'Name':'LabInstanceProfile'},UserData=userdata,
        MetadataOptions={'HttpTokens':'required'},
        NetworkInterfaces=[{'DeviceIndex':0,'SubnetId':subnet,'Groups':[sg],'AssociatePublicIpAddress':True}],
        BlockDeviceMappings=[{'DeviceName':root,'Ebs':{'VolumeSize':8,'VolumeType':'gp3','Encrypted':True,'DeleteOnTermination':True}}],
        TagSpecifications=[{'ResourceType':'instance','Tags':[{'Key':'Name','Value':'SmartConnectFinal'},{'Key':'Project','Value':'SmartConnectFinal'}]}])['Instances'][0]
    state['instance_id']=instance['InstanceId'];save()
    ec2.get_waiter('instance_running').wait(InstanceIds=[instance['InstanceId']])
    instance=ec2.describe_instances(InstanceIds=[instance['InstanceId']])['Reservations'][0]['Instances'][0]
    state['origin']=instance.get('PublicDnsName') or instance['PublicIpAddress']; state['ip']=instance['PublicIpAddress'];save()
    integration=api.create_integration(ApiId=gateway['ApiId'],IntegrationType='HTTP_PROXY',IntegrationMethod='ANY',
        IntegrationUri='http://'+state['origin'],PayloadFormatVersion='1.0',
        RequestParameters={'overwrite:header.x-smartconnect-origin':"'"+origin_secret+"'",'overwrite:header.x-original-host':'$context.domainName'})
    state['integration_id']=integration['IntegrationId'];save()
    api.create_route(ApiId=gateway['ApiId'],RouteKey='$default',Target='integrations/'+integration['IntegrationId'])
    api.create_stage(ApiId=gateway['ApiId'],StageName='$default',AutoDeploy=True)
    print('Recursos creados. URL HTTPS:',state['url'])
    print('La instancia se inicializa; revisar /var/log/smartconnect-bootstrap.log por SSM. Estado privado:',statefile)

if __name__=='__main__':main()
