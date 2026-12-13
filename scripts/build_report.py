"""Generar informe a partir de contratos, esquema y evidencia reales. pip install reportlab"""
import json,re,textwrap,subprocess
from pathlib import Path
from html import escape
from reportlab.platypus import SimpleDocTemplate,Paragraph,Spacer,PageBreak,Table,TableStyle,Preformatted,KeepTogether
from reportlab.lib.styles import getSampleStyleSheet,ParagraphStyle
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.graphics.shapes import Drawing,Rect,String,Line,Polygon
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'docs';DATA=OUT/'final'
# Arial del sistema si está disponible; Helvetica conserva portabilidad en otros equipos.
font='Helvetica';bold='Helvetica-Bold'
f=Path('/System/Library/Fonts/Supplemental/Arial.ttf')
if f.exists():
 pdfmetrics.registerFont(TTFont('Arial',str(f)));pdfmetrics.registerFont(TTFont('ArialBold',str(f.with_name('Arial Bold.ttf'))));font='Arial';bold='ArialBold'
styles=getSampleStyleSheet()
for n in ['Normal','BodyText','Heading1','Heading2','Heading3','Title']:
 styles[n].fontName=bold if n.startswith('Heading') or n=='Title' else font
styles['BodyText'].fontSize=10;styles['BodyText'].leading=14;styles['BodyText'].spaceAfter=8
styles['Heading1'].textColor=colors.HexColor('#123746');styles['Heading1'].fontSize=20
styles.add(ParagraphStyle(name='SmallSC',fontName=font,fontSize=8,leading=11,spaceAfter=5))
styles.add(ParagraphStyle(name='CodeSC',fontName='Courier',fontSize=7.2,leading=9,spaceAfter=7,backColor=colors.HexColor('#eff3f5'),borderPadding=6))
W=499
story=[]
def para(t,style='BodyText'):
 return Paragraph(escape(str(t)).replace('\n','<br/>'),styles[style])
def add(t,style='BodyText'):story.append(para(t,style))
def head(t):story.append(PageBreak());add(t,'Heading1')
def code(obj):
 s=obj if isinstance(obj,str) else json.dumps(obj,indent=2,ensure_ascii=False)
 s='\n'.join('\n'.join(textwrap.wrap(x,92,break_long_words=True,replace_whitespace=False,drop_whitespace=False)) or ' ' for x in s.splitlines())
 story.append(Preformatted(s,styles['CodeSC']))
def table(rows,widths=None):
 t=Table([[para(c,'SmallSC') for c in row] for row in rows],colWidths=widths or [W/len(rows[0])]*len(rows[0]),repeatRows=1,hAlign='LEFT')
 t.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),colors.HexColor('#d9e8ed')),('VALIGN',(0,0),(-1,-1),'TOP'),('GRID',(0,0),(-1,-1),.3,colors.HexColor('#c5d0d6')),('LEFTPADDING',(0,0),(-1,-1),7),('RIGHTPADDING',(0,0),(-1,-1),7),('TOPPADDING',(0,0),(-1,-1),6),('BOTTOMPADDING',(0,0),(-1,-1),5)]));story.append(t);story.append(Spacer(1,10))
def footer(c,d):
 c.setFont(font,8);c.setFillColor(colors.HexColor('#51646c'));c.drawString(48,27,'SmartConnect | TI3041 | Integración final');c.drawRightString(547,27,str(d.page))
def diagram(nodes,edges,title,*,flow=False):
 """Flechas para flujo; multiplicidad junto a cada entidad para relaciones ER."""
 import math
 d=Drawing(W,545)
 ink=colors.HexColor('#315e70')
 d.add(String(12,527,title,fontName=bold,fontSize=12,fillColor=colors.HexColor('#123746')))
 labels=[]
 for a,b,label in edges:
  x,y=nodes[a];u,v=nodes[b];dx=u-x;dy=v-y
  length=math.hypot(dx,dy);ux=dx/length;uy=dy/length
  # Recortar la conexión exactamente en el borde de cada caja 112x42.
  factor=max(abs(dx)/56,abs(dy)/21)
  sx=x+dx/factor;sy=y+dy/factor;ex=u-dx/factor;ey=v-dy/factor
  d.add(Line(sx,sy,ex,ey,strokeColor=ink,strokeWidth=1.3))
  if flow:
   # La punta señala la caja de destino; el texto queda fuera de la línea.
   tipx=ex-ux*1.5;tipy=ey-uy*1.5
   bx=tipx-ux*8;by=tipy-uy*8
   d.add(Polygon([tipx,tipy,bx-uy*3.5,by+ux*3.5,bx+uy*3.5,by-ux*3.5],fillColor=ink,strokeColor=ink))
   mx=(sx+ex)/2;my=(sy+ey)/2
   if abs(dx)>=abs(dy):labels.append((mx,my+11,label))
   else:labels.append((mx+13,my+2,label,'start'))
  else:
   near_a,near_b=[c.strip() for c in label.split('/')]
   # Un rótulo por extremo, sin borrar ningún tramo de la conexión.
   offset=min(25,math.hypot(ex-sx,ey-sy)*0.22)
   for px,py,tx,ty,value in [(sx,sy,ux,uy,near_a),(ex,ey,-ux,-uy,near_b)]:
    lx=px+tx*offset;ly=py+ty*offset
    if abs(dx)<1:lx+=15
    else:ly+=10
    labels.append((lx,ly,value))
 for name,(x,y) in nodes.items():
  d.add(Rect(x-56,y-21,112,42,rx=5,fillColor=colors.HexColor('#edf4f6'),strokeColor=ink))
  d.add(String(x,y+1,name,textAnchor='middle',fontName=bold,fontSize=9))
 for item in labels:
  lx,ly,value,*anchor=item
  d.add(String(lx,ly,value,textAnchor=anchor[0] if anchor else 'middle',fontName=font,fontSize=8.5,fillColor=ink))
 if flow:
  d.add(String(12,30,'Las flechas indican la dirección de la solicitud entre las capas.',fontName=font,fontSize=8))
 else:
  d.add(String(12,30,'1 = exactamente uno; 0..1 = ninguno o uno; 0..N = cero o muchos.',fontName=font,fontSize=8))
  d.add(String(12,16,'Cada extremo indica la cantidad posible de esa entidad en la relación.',fontName=font,fontSize=8))
 return d

def markdown(text):
 lines=text.splitlines();i=0;buf=[]
 def flush():
  if buf:add(' '.join(buf));buf.clear()
 while i<len(lines):
  l=lines[i]
  if l.startswith('```'):
   flush();i+=1;chunk=[]
   while i<len(lines) and not lines[i].startswith('```'):chunk.append(lines[i]);i+=1
   code('\n'.join(chunk))
  elif l.startswith('|'):
   flush();rows=[]
   while i<len(lines) and lines[i].startswith('|'):
    cells=[x.strip().replace('`','') for x in lines[i].strip('|').split('|')]
    if not all(set(x)<=set('-: ') for x in cells):rows.append(cells)
    i+=1
   if rows:table(rows,[166,83,250] if len(rows[0])==3 else None)
   continue
  elif l.startswith('#'):
   flush();add(l.lstrip('# ').replace('`',''),'Heading2' if l.startswith('##') else 'Heading3')
  elif not l.strip():flush()
  else:buf.append(l.replace('`','').replace('**',''))
  i+=1
 flush()

aws=json.loads((DATA/'aws-publico.json').read_text());attempts=json.loads((DATA/'intentos-aws-persistidos.json').read_text());models=json.loads((DATA/'modelo-fisico.json').read_text());ev=json.loads((DATA/'evidencia-aws.json').read_text());con=json.loads((DATA/'concurrencia-aws.json').read_text())
add('1. Portada e identificación','Heading1');story.append(Spacer(1,65));add('SmartConnect','Title');add('Informe técnico - Evaluación Sumativa IV','Heading2');add('Programación Back End | TI3041 | Unidad 3');story.append(Spacer(1,30));table([['Identificación','Entrega'],['Institución / sede','INACAP / La Serena'],['Sección','TI3041'],['Docente','Javier Ahumada'],['Integrantes','Claudio Tomás Romo Pizarro\nHarold Concha'],['Fecha de entrega','15 de diciembre de 2026'],['Evidencia técnica','Verificaciones del 10 de diciembre de 2026']],[150,349]);add('Implementación académica con asistencia de Codex. Los resultados HTTP incluidos fueron ejecutados contra AWS. La revisión de Harold y la demostración en Apidog permanecen pendientes; no se presentan como realizadas.');add('Repositorio privado: https://github.com/Bogotor/smartconnect-ti3041','SmallSC')
head('2. Contexto, problema y objetivo');add('SmartConnect resuelve la administración de residentes, trabajadores y accesos en conjuntos residenciales. Una misma persona puede participar en varias viviendas o terrenos con permisos diferentes. El sistema identifica quién solicita el ingreso, comprueba su autorización para esa puerta y conserva un historial de la decisión.');add('Objetivo: entregar una API RESTful reproducible con cuatro maestros, asignación autorizada, JWT y tres medios de ingreso: UID, móvil e invitación QR. El invitado no necesita cuenta. El propietario administrador puede invitar dentro de su ámbito, mientras el administrador de terreno controla la infraestructura y la duración.');add('Se simulan lector, proximidad móvil y apertura. Un resultado permitido no confirma movimiento de un portón ni ubicación real. No se exige ni se entrega hardware o aplicación móvil. El trabajador Fabián demuestra autorización sin vivienda.');table([['Fuente','Uso'],['SmartConnect_Problematica_TI3041.pdf','Dominio, personas, terrenos, viviendas y accesos'],['U3 Clases 1-3','Primer GET, cuatro CRUD, asignación, JWT y permisos'],['U3 Clase 4','Semillas, intentos e historial con persistencia'],['EVA Sumativa 4 Back End.pdf','Integración final, UID/QR, AWS, documentación y defensa']],[200,299])
head('3. Arquitectura y organización');add('config contiene configuración y rutas; core contiene modelos, serializers, políticas, servicios y vistas. Las migraciones versionan el esquema. scripts y apidog reproducen pruebas; deploy prepara el laboratorio AWS.');table([['Capa','Responsabilidad'],['URLs → ViewSet/APIView','Seleccionar operación; autenticar JWT o lector; comprobar acción'],['Serializer → políticas','Validar campos y relaciones; limitar terreno/vivienda/persona'],['Servicios → transacción','Decidir ingreso; serializar canje; persistir estado e intento'],['Modelos → SQLite en EBS','Unicidad, FK, integridad y persistencia'],['Respuesta JSON','201 permitido/denegado o error de solicitud 400/401/403/404/409']],[175,324]);add('Recorrido QR: la ruta pública valida código y acceso; el servicio verifica firma y nonce, inicia transacción y bloquea por escritura la invitación. Comprueba puerta, estado, vencimiento y autoridad actual; consume y crea Intento conjuntamente. Solo entonces devuelve 201. Si guardar falla, la transacción revierte el consumo.');story.append(diagram({'Rutas':(90,460),'Vistas':(250,460),'Serializers':(410,460),'Políticas':(410,320),'Servicios':(250,320),'Modelos/BD':(90,320)},[('Rutas','Vistas','despacha'),('Vistas','Serializers','valida'),('Serializers','Políticas','ámbito'),('Políticas','Servicios','autoriza'),('Servicios','Modelos/BD','transacción')],'Flujo de una solicitud',flow=True))
head('4. Modelo de base de datos');add('DER v3. Las cardinalidades y claves derivan de los modelos implementados. El archivo docs/final/DER.mmd permite visualizar el DER completo en Mermaid; docs/DER.md documenta 25 supuestos y decisiones. Las siguientes vistas separan el dominio para mantener legibilidad.');story.append(diagram({'Cuenta':(410,330),'Persona':(250,330),'Terreno':(90,330),'Trabajo':(250,170),'Vivienda':(90,460),'Participación':(250,460)},[('Cuenta','Persona','0..1 / 0..1'),('Persona','Terreno','1 / 0..N'),('Terreno','Vivienda','1 / 0..N'),('Persona','Trabajo','1 / 0..N'),('Terreno','Trabajo','1 / 0..N'),('Persona','Participación','1 / 0..N'),('Vivienda','Participación','1 / 0..N')],'ER A - Roles por relaciones'))
story.append(PageBreak());add('4. Modelo de base de datos - accesos','Heading2');story.append(diagram({'Persona':(80,465),'PuntoAcceso':(420,465),'Credencial':(80,320),'Autorización':(250,385),'Dispositivo':(420,320),'Intento':(250,185),'Confirmación':(250,65)},[('Persona','Credencial','1 / 0..N'),('Persona','Autorización','1 / 0..N'),('PuntoAcceso','Autorización','1 / 0..N'),('PuntoAcceso','Dispositivo','1 / 0..N'),('PuntoAcceso','Intento','1 / 0..N'),('Persona','Intento','0..1 / 0..N'),('Credencial','Intento','0..1 / 0..N'),('Intento','Confirmación','1 / 0..N')],'ER B - Credenciales y eventos'));add('PuntoAcceso pertenece a un Terreno y opcionalmente a una Vivienda del mismo terreno. Intento conserva el Terreno original. Confirmacion queda preparada para eventos físicos futuros y no se expone como apertura real.')
story.append(PageBreak());add('4. Modelo de base de datos - invitación','Heading2');story.append(diagram({'Persona':(250,460),'Terreno':(90,330),'PuntoAcceso':(410,330),'Invitación':(250,330),'Intento':(250,170),'CambioDuración':(90,170)},[('Persona','Invitación','1 / 0..N'),('Terreno','Invitación','1 / 0..N'),('PuntoAcceso','Invitación','1 / 0..N'),('Invitación','Intento','0..1 / 0..N'),('Invitación','CambioDuración','0..1 / 0..N'),('Terreno','CambioDuración','1 / 0..N')],'ER C - Invitaciones y auditoría'));add('Cuenta se relaciona también con Participacion.asignada_por, Invitacion.revocada_por y CambioDuracion.actor; son referencias anulables al eliminar una cuenta. Los vínculos del dominio usan PROTECT, evitando eliminar evidencia. La tabla física siguiente contiene todas las FK, incluidas las no dibujadas en estas vistas.')
story.append(PageBreak());add('4. Modelo físico implementado','Heading2');add('Esquema SQLite de migraciones 0001-0003. PK/UK/FK indican clave primaria, unicidad y foránea. ? indica nulo permitido. Los validadores de mínimo tres caracteres y duración 1-1440 pertenecen a la aplicación. DDL completo sin datos: docs/final/esquema-sqlite.sql. Django aporta además auth_user, grupos/permisos, sesiones, admin log, content types, migraciones y caché. Cuenta corresponde a auth_user; Group representa Operador. No hay dispositivos con MAC.','SmallSC')
for m in models:
 add(m['tabla'],'Heading3');rows=[['Columna','Tipo SQL','Claves / referencia']]
 for f in m['campos']:
  rows.append([f['columna']+(' ?' if f['nulo'] else ''),f['tipo'],f['claves']+(' → '+f['referencia']+'.id' if f['referencia'] else '')])
 t=Table([[para(c,'SmallSC') for c in row] for row in rows],colWidths=[190,140,169],repeatRows=1)
 t.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),colors.HexColor('#d9e8ed')),('VALIGN',(0,0),(-1,-1),'TOP'),('GRID',(0,0),(-1,-1),.25,colors.lightgrey),('LEFTPADDING',(0,0),(-1,-1),6),('TOPPADDING',(0,0),(-1,-1),4),('BOTTOMPADDING',(0,0),(-1,-1),4)]));story.append(t)
 if m['unicidad']:add('Unicidad compuesta: '+str(m['unicidad']),'SmallSC')
 if m['indices']:add('Índices explícitos: '+str(m['indices']),'SmallSC')
 story.append(Spacer(1,10))
head('5. Endpoints de la API');add('Base AWS: '+aws['url']);add('Los cuerpos y respuestas de esta sección son ejemplos de contrato; IDs se sustituyen por los del entorno. Las respuestas reales de la sección 10 provienen de AWS. PUT/PATCH/DELETE se aplican a detalle; POST a colección o acción. Los endpoints adicionales de gestión usan los mismos errores generales, límites de ámbito y serialización.');markdown((OUT/'API_FINAL.md').read_text())
head('6. Autenticación, roles y permisos');add('Login y renovación son públicos. El access JWT dura 15 minutos; refresh un día. Enviar Authorization: Bearer <access>. Los roles se consultan en la BD en cada petición; no son claims de administrador transferibles entre terrenos. No hay recuperación de contraseña ni endpoint de logout/lista de revocación de JWT en el alcance.');table([['Rol','Autoridad'],['Soporte','Mantiene dominio; no tiene ingreso físico implícito'],['Administrador de terreno','Infraestructura, autorizaciones, duración y eventos de sus terrenos'],['Propietario administrador','Asigna participantes de sus viviendas e invita con autoridad y autorización activa'],['Propietario / arrendatario / conviviente','Consulta ámbito permitido e historial propio; no invita por defecto'],['Trabajador','Puede ingresar con autorización aun sin vivienda; historial propio'],['Operador','Group + vínculo a terreno: solo consulta maestros del ámbito']],[157,342]);add('Los listados limitan primero el ámbito. Un detalle existente fuera de ámbito responde 403, uno inexistente 404. El propietario administrador no recibe el historial completo de su terreno. El solicitante sí consulta los eventos vinculados a sus propias invitaciones. Código e imagen QR son protegidos aunque el canje sea público.');code({'username':'carla','password':'[OCULTO]'});add('Una autenticación ausente no crea un intento de negocio. El lector UID usa un secreto de dispositivo con hash y puerta vinculada, sin aceptar JWT de residente como sustituto.')
head('7. Reglas de negocio e invitaciones temporales');add('Asignación: terreno/soporte puede conceder propietario administrador; propietario administrador solo asigna los otros roles a sus viviendas. Se exige persona visible, tipo válido y unicidad (persona,vivienda). Un duplicado devuelve 409 sin sobrescribir rol ni autor.');add('UID: credencial activa, titular identificado y autorización activa para la puerta. Un UID bloqueado o desconocido deniega; el desconocido guarda persona nula. Móvil: identidad de request.user y autorización al acceso. SIMULAR_CERCANIA=1 representa cercanía ficticia; con 0 se deniega. QR: invitado sin cuenta, puerta correcta, código auténtico, vigencia, no uso/revocación y autoridad vigente del emisor.');add('Invitación: creación con JWT y nombre/acceso. El servidor genera nonce aleatorio único, firma el código y devuelve codigo_qr/link_qr. La imagen codifica el mismo valor. Predeterminado 30 minutos desde emisión. Solo administrador del terreno cambia predeterminado o ajusta duración de una invitación vigente; rango 1-1440. Ajustar conserva emisión y código. Cambios auditados con actor, instante y valores.');add('El solicitante puede revocar la propia invitación; administrador puede hacerlo en su ámbito. No se reactivan utilizadas/revocadas/vencidas. Descargar imagen o probar otra puerta no consume. El canje bloquea por escritura y consume junto con el intento; reintentos SQLite acotados. La prueba de rollback verifica que un fallo al guardar no deja el QR utilizado.');code({'nombre_invitado':'Camila Ficticia','acceso':1});add('Ejemplos reales: Carla crea con 30; Ana cambia el predeterminado a 60 y ajusta una existente a 90. Carla no puede imponer duración (403), cero minutos rechaza (400), volver a ajustar una consumida rechaza (409). La sección 10 y el JSON bruto conservan la ejecución.')
head('8. Paginación, ordenamiento y filtros');add('Todas las colecciones usan páginas de diez: count, next, previous, results. Parámetro page; orden mediante ordering, prefijo - para descendente, varios atributos separados por coma. Se añade ID como desempate con sentido del primer atributo. Predeterminado id salvo historial (-fecha,-id), invitaciones (-emitida_en,-id) y auditoría (-fecha,-id). Los atributos permitidos por recurso están en la sección 5. Un atributo inválido devuelve 400.');code('/api/personas/?ordering=nombre&page=1\n/api/personas/?ordering=nombre&page=2\n/api/personas/?ordering=-nombre&page=1\n/api/intentos-acceso/?resultado=denegado&medio=qr&ordering=-fecha&page=1');add('Historial admite persona, acceso, terreno histórico, invitacion, medio, resultado y fechas desde/hasta. Se eligen para localizar un evento de la demostración sin ampliar permisos. ISO 8601 o fecha local completa; fecha_hasta sin hora incluye ese día. Invertir rango o usar un valor inválido devuelve 400. Las peticiones 111-117 demuestran páginas y sentidos; las 58-108 comprueban paginación e intersección con permisos de historial.');add('Semilla: en BD vacía 100 por maestro y ocho cuentas, vínculos válidos y autorizaciones diferenciadas. Se ejecuta dos veces sin multiplicar registros, preservando las modificaciones existentes. No genera intentos ficticios. Se conservan los intentos HTTP de ambas ejecuciones.')
head('9. Validaciones y manejo de errores');table([['Estado','Interpretación / ejemplo'],['400','Nombre menor de tres, UID duplicado, duración fuera de 1-1440, campos extra, relaciones inválidas'],['401','Sin JWT o sin credencial válida del lector; no crea intento'],['403','Gestión fuera de terreno/vivienda, residente no invita, JWT no da autoridad'],['404','Objeto o ruta inexistente; JSON con DEBUG=False'],['409','Asignación duplicada, borrado protegido o estado incompatible'],['429','Límite del canje público excedido'],['201 denegado','Solicitud válida y autenticada (o QR público) que registra una decisión negativa']],[105,394]);
for ix in [1,2,126,145,146]:
 item=ev[ix];add(item['name']+' | '+str(item['status']),'Heading3');code(item['response'])
add('La imagen SVG es la excepción intencional al JSON. El handler404 global y el handler500 evitan páginas de depuración en configuración de producción. El origen Nginx rechaza acceso directo antes de Django si falta la cabecera privada del gateway.')
head('10. Pruebas de funcionamiento desde AWS');add('Ejecución real contra '+aws['url']+' el 10 de diciembre de 2026. Se ejecutó en EC2 mediante SSM usando la URL HTTPS pública y se verificaron once registros adicionales desde el Mac mediante GET de detalle. No es una ejecución de la interfaz Apidog. Los archivos evidencia-aws.json e intentos-aws-persistidos.json contienen los 147 intercambios y registros seleccionados con secretos ocultos.');add('Resultado: 147 peticiones y sus aserciones correctas, repetidas dos veces. check_seed confirmó repetición; check_persistence leyó la BD desde un proceso nuevo: dos viviendas de negocio y 76 intentos acumulados, con integridad SQLite y FK correctas.');table([['Caso obligatorio','Resultado verificado'],['UID activo y autorizado','201 permitido, persona identificada'],['UID bloqueado','201 denegado, persona identificada'],['Móvil autorizado','201 permitido, identidad desde JWT'],['Móvil sin autorización','201 denegado'],['QR vigente','201 permitido; invitación utilizada'],['QR segundo canje','201 denegado; sin datos personales']],[230,269]);
for prefix in ['118','119','122','123','135','136']:
 item=next(x for x in attempts if x['prueba']['name'].startswith(prefix));p=item['prueba'];story.append(PageBreak());add('10. '+p['name'],'Heading2');add(p['method']+' '+p['url'],'SmallSC');add('Solicitud (autenticación sensible omitida)','Heading3');code(p['request']);add('Respuesta HTTP '+str(p['status']),'Heading3');code(p['response']);add('Registro persistido: GET /api/intentos-acceso/'+str(item['persistido']['id'])+'/ con soporte','Heading3');code(item['persistido'])
story.append(PageBreak());add('10. Pruebas adicionales y concurrencia','Heading2');rows=[['Caso','HTTP / resultado']]
for p in ev:
 if p['name'].startswith(tuple(str(i) for i in [124,128,129,130,131,132,133,134,137,138,139,140,141,142,144])):
  rows.append([p['name'],str(p['status'])+' / '+str(p['response'].get('resultado',p['response'].get('duracion_minutos',p['response'].get('duracion_invitacion_minutos','ver JSON'))))])
table(rows,[325,174]);add('Dos solicitudes HTTP simultáneas se sincronizaron con una barrera. Solo una consumió la invitación. El historial contiene los dos intentos y no guarda el QR completo. Evidencia bruta: concurrencia-aws.json.');code('Invitación: '+str(con['invitacion_id'])+' | Registros: '+str(con['historial']['count'])+'\n'+'\n'.join('Respuesta '+str(x['intento_id'])+': '+x['resultado']+' / '+x['motivo'] for x in con['resultados'])+'\n'+'\n'.join('GET persistido '+str(x['id'])+': '+x['resultado']+' / '+x['medio'] for x in con['historial']['results']))
head('11. Despliegue y configuración en AWS');table([['Elemento','Configuración verificada'],['URL HTTPS',aws['url']],['Región / origen público','us-east-1 / 184.196.67.198'],['Instancia','i-02a5cfce2fab50be4 / t3.micro / Amazon Linux 2023'],['Almacenamiento','EBS gp3 cifrado 8 GiB; SQLite en /var/lib/smartconnect/db.sqlite3'],['S3','Bucket privado para ZIP de código y resultados; bloqueo de acceso público y SSE AES256'],['API Gateway','HTTP API; HTTPS público; integración HTTP al origen con cabecera privada'],['Aplicación','Nginx → Gunicorn (1 worker, 4 threads) → Django; systemd'],['Seguridad','DEBUG=False, hosts explícitos, JWT, cookies seguras, sin SSH público']],[145,354]);add('Pasos reproducibles: preparar ZIP con prefijo smartconnect; ejecutar deploy/aws_lab.py desde CloudShell con la identidad temporal del Learner Lab. Crea S3 privado, API Gateway, grupo de seguridad e instancia con LabInstanceProfile. User-data instala dependencias, migra, crea caché, recoge estáticos y siembra datos con contraseña aleatoria. Inicia Gunicorn/Nginx con servicios systemd. Se comprobó el arranque mediante SSM.');add('Secretos: /etc/smartconnect.env con permiso 0600. El entorno remoto para pruebas también es privado, fuera de Git. No publicar contraseñas, firma Django, secreto de lector o cabecera del origen. El repositorio conserva .env.example sin valores. El proyecto no carga .env automáticamente.');add('Se corrigió una cabecera estática del HTTP API que incluía comillas literales: inicialmente devolvía 403 en Nginx; tras corregirla pasaron las pruebas. Referencia técnica: https://docs.aws.amazon.com/apigateway/latest/developerguide/http-api-parameter-mapping.html');add('Tras detener/iniciar Learner Lab puede cambiar IP/DNS de EC2. Ejecutar deploy/refresh_origin.py --execute con state.json privado actualiza la integración sin crear recursos. Conservar estado y datos; no repetir el creador a ciegas. La demostración consume saldo y depende de la sesión del laboratorio. HTTPS termina en API Gateway; el salto de origen de esta demostración usa HTTP protegido por cabecera, sin afirmar cifrado extremo a extremo.');code(aws['info']);add('La colección comprueba login y refresh (200), sin JWT (401), fuera de ámbito (403), info público (200) y errores JSON (404). El historial demuestra persistencia de las decisiones en la BD AWS.')
head('12. Repositorio y aportes de los integrantes');add('Repositorio privado: https://github.com/Bogotor/smartconnect-ti3041');add('Commit técnico de referencia: 0e372c51e2883f06225f0bd532dc09f19e783ddc. Código desplegado inicialmente: 71a7ecb; la corrección del origen se aplicó a AWS y quedó registrada en el commit de referencia. El hash final con este informe se obtiene de la PR o con git rev-parse HEAD; no puede incluirse dentro de sí mismo sin cambiarlo.');table([['Integrante / procedencia','Evidencia trazable'],['Claudio / Bogotor','Responsable del repositorio, instrucciones y autorización de integración; cambios registrados con su identidad Git'],['Asistencia de Codex','Implementación, pruebas, documentación y despliegue realizados en esta sesión; no se simula autoría humana adicional'],['Harold / Hvsh-bit','Incorporado a la entrega el 10/12; invitación de escritura enviada, ID 350740728. Aportes y revisión pendientes; no se atribuyen commits ni aprobaciones']],[173,326]);add('Flujo real: avances conservados en main mediante PR anteriores; integración final en feat/evaluacion-final, commits 81052cd (API), 9166d49 (integrantes), 71a7ecb (CI producción) y 0e372c5 (origen AWS). Actions de 71a7ecb terminó correctamente: https://github.com/Bogotor/smartconnect-ti3041/actions/runs/48548078221. La PR final reúne implementación e informe para revisión.');add('Harold debe aceptar la invitación, revisar el diff, ejecutar las pruebas y dejar su revisión real. Ambos deben entregar el hash revisado y explicar los servicios, serializers, transacciones y permisos. El docente aún no fue invitado por instrucción del usuario. Dependencias, migraciones, semilla y README permiten reproducción; los entornos privados y bases no se distribuyen en Git.')
head('13. Limitaciones y correcciones realizadas');table([['Estado','Alcance'],['Implementado y probado','Cuatro CRUD, asignación, JWT, permisos, semilla, UID/móvil/QR, historial, paginación/orden, auditoría y AWS HTTPS'],['Correcciones verificadas','CI con DEBUG=False y tabla de caché; cabecera HTTP API; un solo canje concurrente con SQLite y rollback; conservación del ámbito histórico'],['Pendiente humano','Aceptación y revisión por Harold, ejecución/capturas y exportación real desde Apidog/Postman, defensa presencial de ambos y entrega al docente'],['Simulado','Lector RFID, cercanía móvil y apertura. Sin hardware, geolocalización real o aplicación móvil'],['Límites de operación','Una instancia, SQLite, límite QR conservador compartido detrás del proxy, sin carga sostenida, SLA ni recuperación de contraseña'],['Seguridad por completar para producción','Revocación/logout de JWT, cifrado del salto de origen, monitoreo y operación administrada; no se presenta el lab como producción']],[140,359]);add('La colección versionada es un documento Postman v2.1 generado reproduciblemente por scripts/build_collection.py. Su motor HTTP equivalente fue ejecutado; no se afirma exportación desde una aplicación que no se abrió. Para cumplir esa evidencia específica, importar y ejecutar en Apidog/Postman y exportar desde allí, ocultando secretos. La nota y la defensa no se pueden garantizar mediante pruebas automáticas.');add('Guion de defensa: levantar local; mostrar info y login/refresh; CRUD de un maestro y disponibilidad de los otros tres; asignación válida y duplicado; seis ingresos con AWS; modificar duración y conservar código; consultar dos páginas, invertir orden; demostrar historial persistido y rechazo fuera de ámbito. Cada integrante debe poder explicar por qué permitido no equivale a apertura física.');add('Fuentes de evidencia: docs/final/*.json y *.txt; esquema SQL; contratos API_FINAL; fuentes PDF originales. Fecha técnica: 10 de diciembre de 2026. No se fabricaron capturas, contribuciones de terceros ni evidencias ejecutadas.')
SimpleDocTemplate(str(OUT/'Informe_Tecnico_SmartConnect.pdf'),pagesize=A4,rightMargin=48,leftMargin=48,topMargin=48,bottomMargin=48,title='SmartConnect - Informe técnico TI3041',author='Claudio Tomás Romo Pizarro; Harold Concha').build(story,onFirstPage=footer,onLaterPages=footer)
print('Generado',OUT/'Informe_Tecnico_SmartConnect.pdf')
