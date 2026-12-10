# Contratos de la API final

Todas las rutas retornan JSON salvo la imagen SVG del QR. Usar barra final. Base local `http://127.0.0.1:8000`; base AWS `https://smibs2jfk7.execute-api.us-east-1.amazonaws.com`, verificada en `docs/final/aws-publico.json`.

## Identidad, respuesta y seguridad

JWT: `Authorization: Bearer <access>`. Lector: `Authorization: Device <id>.<secreto>`, solo para UID; un JWT de residente no identifica un lector. Canje QR e información son públicos. Errores: `detail` u objeto por campo, estados 400 entrada inválida, 401 autenticación ausente/inválida, 403 fuera del ámbito, 404 objeto/ruta inexistente, 409 duplicado o conflicto de estado y 429 límite público. Un intento válido guardado retorna 201 tanto permitido como denegado.

Los listados usan `count`, `next`, `previous`, `results`, diez por página, `page=2`. `ordering=nombre` ordena ascendente y `ordering=-nombre` descendente. Se agrega ID como desempate con el sentido del primer atributo. Campo inválido: 400. El ámbito se limita antes de ordenar y paginar. Las respuestas de detalle y operaciones son objetos.

## Recursos

| Ruta | Métodos | Permisos y orden disponible |
|---|---|---|
| `/api/info/` | GET | Público. Autor, asignatura, proyecto, descripción y versión |
| `/api/token/` | POST | Público. username/password; entrega access/refresh |
| `/api/token/refresh/` | POST | Público. refresh; entrega access |
| `/api/personas/` y `{id}/` | GET, POST, PUT, PATCH, DELETE | Lectura por ámbito; escritura soporte. Orden: id, nombre, identificador |
| `/api/terrenos/` y `{id}/` | GET, POST, PUT, PATCH, DELETE | Lectura por ámbito. Soporte crea/elimina/cambia responsable; administrador propio edita nombre/dirección. Orden: id, nombre, administrador |
| `/api/viviendas/` y `{id}/` | GET, POST, PUT, PATCH, DELETE | Lectura por ámbito. Escritura administrador del terreno o soporte. Orden: id, codigo, terreno, tipo |
| `/api/accesos/` y `{id}/` | GET, POST, PUT, PATCH, DELETE | Igual alcance de infraestructura. Orden: id, nombre, terreno, activo |
| `/api/viviendas/{id}/asignar-persona/` | POST | Administrador del terreno/propietario administrador de esa vivienda; no duplicidad. Solo terreno/soporte concede propietario administrador |
| `/api/viviendas/{id}/participantes/` | GET | Administrador de esa vivienda, paginado. Orden: id, persona, tipo, creada |
| `/api/credenciales/` y `{id}/` | GET, POST, PUT, PATCH, DELETE | Soporte gestiona; persona lee las suyas. UID único, sensible a mayúsculas. Orden: id, uid, persona, activa |
| `/api/autorizaciones/` y `{id}/` | GET, POST, PUT, PATCH, DELETE | Persona ve las propias; administrador gestiona las de sus terrenos con persona vinculada. Orden: id, persona, punto, activa |
| `/api/dispositivos/` y `{id}/` | GET, POST, PUT, PATCH, DELETE | Solo administrador de terreno/soporte. Orden: id, nombre, punto, activo |
| `/api/dispositivos/{id}/rotar-clave/` | POST | Administrador del terreno; devuelve nuevo secreto una vez |
| `/api/accesos/uid/` | POST | Lector autenticado vinculado al acceso. Body: uid y acceso |
| `/api/accesos/movil/` | POST | JWT. Body: acceso. Identidad desde cuenta |
| `/api/intentos-acceso/` | GET, POST | GET historial; POST alias móvil conservado. Orden: fecha, id, resultado, persona, medio; predeterminado -fecha,-id |
| `/api/intentos-acceso/{id}/` | GET | Historial propio, emitido por invitación propia o de terreno administrado. Soporte ve todos. PUT/PATCH/DELETE: 403 |
| `/api/invitaciones/` | GET, POST | Crear: administrador del terreno o propietario administrador con autorización activa y ámbito sobre el punto. Lista solo propias o del terreno administrado |
| `/api/invitaciones/{id}/` | GET | Solicitante o administrador de ese terreno. Orden de lista: id, emitida_en, vence_en, nombre_invitado; predeterminado -emitida_en,-id |
| `/api/invitaciones/{id}/qr/` | GET | Mismo permiso; SVG contiene codigo_qr, no URL. No consume ingreso |
| `/api/invitaciones/{id}/ajustar-duracion/` | POST | Solo administrador del terreno. Body: duracion_minutos |
| `/api/invitaciones/{id}/revocar/` | POST | Solicitante o administrador. Utilizada: 409 |
| `/api/terrenos/{id}/duracion-invitaciones/` | PATCH | Solo administrador del terreno/soporte. Body: duracion_minutos |
| `/api/accesos/invitacion/` | POST | Público, sin JWT. Body: codigo_qr y acceso. 60 solicitudes/minuto por IP remota; 429 al superar |
| `/api/cambios-duracion/` y `{id}/` | GET | Auditoría solo administradores de su terreno/soporte. Orden: id, fecha, anterior, nuevo |

POST corresponde a colección y PUT/PATCH/DELETE a detalle donde estén disponibles. Soporte es una cuenta de mantenimiento; no obtiene autorización implícita para ingresar. El grupo Operador lee los maestros de los terrenos a los que está vinculado, sin administrar ni invitar; su historial sigue siendo propio.

## Ejemplos por operación

Maestros (POST o PUT; sustituir IDs):

```json
{"identificador":"DEMO-NUEVA","nombre":"Persona Ficticia","email":"persona@example.invalid"}
```
```json
{"nombre":"Terreno Ficticio","direccion":"Calle Ficticia 1","administrador":2}
```
```json
{"terreno":1,"codigo":"CASA-101","tipo":"casa"}
```
```json
{"terreno":1,"vivienda":null,"nombre":"Portón Ficticio","activo":true}
```

Creación 201 devuelve los mismos campos más `id`; detalle/actualización 200 devuelve el objeto; DELETE 204 sin cuerpo y GET posterior 404. Nombres mínimos tres caracteres, tipo casa/departamento, relaciones existentes y punto/vivienda del mismo terreno. Campos no declarados o de solo lectura se rechazan. No enviar `id` o duración en escrituras genéricas de maestros.

Asignación: `{"persona":5,"tipo":"arrendatario"}`. Retorna 201 con id/persona/vivienda/tipo/asignada_por/creada. Participación válida y pareja persona/vivienda única; duplicado 409 sin sobrescribir. Tipos: propietario_administrador, propietario, arrendatario, conviviente.

Credencial: `{"uid":"UID-FICTICIO-001","persona":5,"activa":true}`; autorización: `{"persona":5,"punto":1,"activa":true}`. Cada creación retorna 201 con id y campos. UID duplicado o asociación inválida 400; gestión ajena 403.

Lector: POST `{"nombre":"Lector Ficticio","punto":1,"activo":true}` retorna metadatos y `credencial_dispositivo` solo en creación o rotación. Se guarda hash, nunca el secreto. GET no devuelve hash ni clave. Desactivar o rotar invalida la credencial anterior.

Móvil: `{"acceso":1}`. UID: `{"uid":"UID-FICTICIO-001","acceso":1}`. Ambos retornan 201 con id/persona/acceso/terreno/fecha/resultado/motivo/medio. UID desconocido guarda persona nula. JWT no sirve como credencial de lector; lector de otra puerta: 403. Móvil obtiene persona desde request.user. `SIMULAR_CERCANIA=1` representa cercanía de prueba; `0` deniega por proximidad. No se mide ubicación ni se abre hardware.

Invitación: `{"nombre_invitado":"Camila Ficticia","acceso":1}`. Retorna 201 con id, solicitante, acceso, terreno, nombre_invitado, emitida_en, duración aplicada, vence_en, estado, codigo_qr y link_qr. El cliente no envía duración. Código aleatorio firmado con secreto del servidor; se reconstruye para el solicitante y administrador. Guardar el secreto Django estable: rotarlo invalida los códigos existentes.

Duración: `{"duracion_minutos":60}`. Rango 1–1440, predeterminado 30. Cambiar el predeterminado afecta nuevas invitaciones. Ajustar conserva emisión y código y recalcula emisión+duración, solo si continúa vigente. Nunca reactiva utilizada/revocada/vencida. Auditoría registra actor, fecha, terreno, invitación opcional, anterior y nuevo. Duración inválida 400; falta autoridad 403; estado incompatible 409.

Canje: `{"codigo_qr":"CODIGO_OBTENIDO_AL_CREAR","acceso":1}`. Permitido 201 devuelve intento_id/resultado/motivo, persona invitada mínima, acceso e invitacion_estado. Denegado 201 devuelve solo intento_id/resultado/motivo. Desconocida, utilizada, revocada, vencida, puerta incorrecta o solicitante sin autoridad se rechazan y registran. Una puerta incorrecta y descargar imagen no consumen el ingreso. Código completo y tokens nunca se guardan en Intento; solo huella SHA-256 del código.

Historial: `?persona=5&acceso=1&resultado=denegado&fecha_desde=2026-12-01&fecha_hasta=2026-12-10&ordering=-fecha&page=2`. También permite terreno, invitacion y medio (uid/movil/qr). Fechas ISO 8601 con hora o día local inclusivo. Rango invertido/valor inválido: 400. Se conserva el terreno original; mover el punto no cambia la visibilidad de intentos previos. Los previos a esta columna se completaron con el terreno disponible al migrar.
