# SmartConnect — Programación Back End TI3041

API académica local basada en los cinco PDF de Unidad 3. Conserva los cuatro CRUD, asignación persona–vivienda y JWT de Clase 3 (pauta de 30 puntos). La Clase 4 agrega semillas de volumen, decisiones de acceso e historial con filtros, permisos y paginación (pauta de 20 puntos). La calificación depende de la revisión docente y de la demostración individual.

Empieza por [DER y decisiones](docs/DER.md), luego [Clase 4: contrato, pruebas y defensa](docs/CLASE4.md). La [rúbrica de Clase 3](docs/RUBRICA.md) se mantiene como antecedente. Los PDF originales y su extracción de texto están en `docs/fuentes/`.

## Ejecutar en Mac

Requisito: Python 3.12 o 3.13 instalado (por ejemplo desde [python.org](https://www.python.org/downloads/macos/)). El Python 3.9 incluido en algunos Mac no sirve para estas dependencias. Abre Terminal dentro de la carpeta descomprimida `smartconnect`:

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python manage.py migrate
python manage.py seed_demo --environment apidog/demo.environment.json
python manage.py test core
python manage.py runserver 127.0.0.1:8000
```

Si instalaste Python 3.13, sustituye `python3.12` por `python3.13`. El entorno virtual del autor no se incluye en el ZIP: hay que crearlo en tu Mac. Para volver a entrar después basta `source .venv/bin/activate` y `python manage.py runserver`.

API: `http://127.0.0.1:8000/api/`. Sin token devuelve 401, también desde el navegador. Admin: `http://127.0.0.1:8000/admin/`. SQLite crea `db.sqlite3` tras migrar; sobrevive a reinicios. El ZIP no incluye la BD: la semilla la reproduce. Detén el servidor con Control+C.

La semilla usa `get_or_create`: repetirla no borra datos, no restablece contraseñas ni revoca cambios. Si ya existe una cuenta demo vinculada a otra persona, aborta con un mensaje. Para una demostración totalmente separada, usa una BD nueva sin borrar la anterior:

```bash
export SMARTCONNECT_DB="$PWD/demo_nueva.sqlite3"
python manage.py migrate
python manage.py seed_demo --environment apidog/demo.environment.json
python manage.py runserver 127.0.0.1:8000
```

Usa el mismo `SMARTCONNECT_DB` en todas las terminales que trabajen con esa BD.

## Cuentas y datos ficticios

`seed_demo` prepara **100 personas, 100 terrenos, 100 viviendas y 100 puntos de acceso** en una BD vacía, con relaciones válidas. De las 100 personas, siete tienen cuentas de demostración y las demás son fichas ficticias sin login. Repetirlo no multiplica registros; una BD con trabajo previo puede superar esos conteos. Comprueba la repetición con `python scripts/check_seed.py`. No se insertan intentos de acceso simulados: la colección los genera mediante solicitudes reales.

Contraseña inicial común: `SmartConnect-demo-2026!`. Son credenciales públicas de demostración local.

| Cuenta | Contexto |
|---|---|
| soporte | Superusuario para administrar los cuatro maestros y preparar cuentas |
| ana | Administra Demo Norte y Demo Sur; arrienda en Demo Externo sin administrarlo |
| bruno | Administra Demo Externo; tiene autorización explícita para su portón |
| carla | Propietaria administradora de N-1 y N-2; propietaria en S-1, otro terreno |
| diego | Conviviente N-2 y trabajador de Norte; candidato para asignación |
| elena | Arrendataria N-1; autorizada al portón Norte, sin permiso para Puerta N-1 ni autoridad de asignación |
| fabian | Trabajador de Norte sin vivienda; autorizado solo al portón compartido |

La vinculación cuenta/persona se prepara por semilla o Django Admin. El API de personas no acepta cambiar cuentas ni privilegios. Para una persona nueva: soporte crea su ficha y prepara una relación al ámbito mediante Admin o asignación. El propietario administrador solo ve personas de sus viviendas; no puede buscar un directorio global.

## Rutas y permisos

| Recurso | Colección | Detalle |
|---|---|---|
| Personas | `/api/personas/` | `/api/personas/{id}/` |
| Terrenos | `/api/terrenos/` | `/api/terrenos/{id}/` |
| Viviendas | `/api/viviendas/` | `/api/viviendas/{id}/` |
| Puntos de acceso | `/api/accesos/` | `/api/accesos/{id}/` |

Colección: GET lista filtrada y POST crea. Detalle: GET consulta, PUT reemplaza campos obligatorios, PATCH modifica parcialmente y DELETE elimina si no hay relaciones protegidas. Los listados de maestros conservan arrays sin paginación; el historial nuevo utiliza páginas de diez registros. Campos opcionales omitidos en PUT conservan el valor según ModelSerializer de DRF.

| Acción | Soporte | Administrador de terreno | Propietario administrador | Residente/trabajador |
|---|---|---|---|---|
| Leer maestros | Todos | Su ámbito | Su ámbito | Su ficha, sus terrenos/viviendas y accesos autorizados |
| Escribir personas | Sí | No | No | No |
| Crear/borrar terreno o cambiar responsable | Sí | No | No | No |
| Editar nombre/dirección terreno | Sí | Solo el propio | No | No |
| Escribir viviendas/puntos | Sí | Solo su terreno | No | No |
| Asignar participantes | Sí | Solo su terreno | Solo sus viviendas | No |
| Conceder propietario administrador | Sí | Solo su terreno | No | No |

`is_staff` no concede permisos del dominio. La autoridad se consulta en BD en cada petición, no se congela en un claim del JWT. La autorización de un punto también se comprueba en cada intento: desactivarla afecta la siguiente solicitud sin renovar el token. Los listados ocultan registros; acceder directamente a uno existente fuera de ámbito devuelve 403. Ver todos los supuestos en el DER.

Ejemplos de POST (sustituye IDs por los de tu BD):

```json
{"identificador":"FICTICIO-100","nombre":"Persona Demo","email":"demo@example.invalid"}
```

```json
{"nombre":"Terreno Demo","direccion":"Calle ficticia 1","administrador":2}
```

```json
{"terreno":1,"codigo":"A-20","tipo":"casa"}
```

```json
{"terreno":1,"vivienda":null,"nombre":"Portón compartido","activo":true}
```

`vivienda: null` indica punto compartido. Si se informa una vivienda debe pertenecer al terreno del punto. El cambio de terreno se valida tanto sobre origen como destino.

## JWT y operación de negocio

1. POST `/api/token/` con `{"username":"carla","password":"SmartConnect-demo-2026!"}` entrega `access` y `refresh`.
2. En rutas protegidas: encabezado `Authorization: Bearer <access>`.
3. POST `/api/token/refresh/` con `{"refresh":"<refresh>"}` entrega otro access.
4. POST `/api/viviendas/{id}/asignar-persona/` con `{"persona":5,"tipo":"arrendatario"}` asigna si el actor administra esa vivienda y la persona está en su ámbito visible.
5. GET `/api/viviendas/{id}/participantes/` permite al administrador comprobar lo persistido.

Tipos: `propietario_administrador`, `propietario`, `arrendatario`, `conviviente`. Una pareja persona/vivienda solo puede tener un tipo. La asignación graba autor y fecha, dentro de una transacción y con unicidad en BD. Un rechazo no sustituye roles ni deja asignaciones parciales.

Estados: 200 consulta/actualización/login, 201 creación, 204 borrado, 400 entrada o relación inválida, 401 sin JWT/vencido/inválido, 403 sin autoridad, 404 ID inexistente, 409 duplicado de asignación o borrado protegido. Un duplicado de campo de un maestro devuelve 400 por validación del serializer.

Access dura 15 minutos; refresh 1 día. No hay endpoint de logout ni lista de revocación en este avance. Un token robado conserva vigencia hasta expirar; antes de un despliegue habrá que resolver revocación, HTTPS, límites de intentos y configuración de producción.

## Clase 4: intentos de acceso e historial

`POST /api/intentos-acceso/` recibe solo `{"acceso": 1}` (usa el ID de tu entorno). La API identifica a la persona desde el JWT y calcula fecha, resultado y motivo. Un punto activo con autorización activa genera `permitido`; sin autorización o con punto deshabilitado genera `denegado`. **Ambos se guardan y responden 201**. Administrar una vivienda o terreno no concede apertura automática.

Campos extra como `persona`, `resultado` o `fecha` se rechazan con 400. Cuenta sin persona: 403; acceso inexistente: 404; sin JWT: 401. Los errores de solicitud no generan intentos sin relaciones válidas.

`GET /api/intentos-acceso/` entrega `count`, `next`, `previous` y `results`. Cada página contiene hasta diez intentos, ordenados por `-fecha, -id`. Residente, trabajador y propietario administrador consultan solo sus propios intentos. Administrador de terreno consulta los suyos y los de sus terrenos; soporte consulta todos. PUT, PATCH y DELETE se rechazan con 403 incluso para soporte. Django Admin permite ver los intentos, pero tampoco crearlos, modificarlos o borrarlos.

Filtros combinables: `persona`, `acceso`, `terreno`, `resultado`, `fecha_desde` y `fecha_hasta`. Primero se aplica el ámbito permitido; un filtro nunca lo amplía. Las fechas aceptan ISO 8601 con hora o YYYY-MM-DD, incluyendo todo el día local si la fecha final no tiene hora. Ejemplo:

```text
/api/intentos-acceso/?resultado=denegado&fecha_desde=2026-12-01&fecha_hasta=2026-12-03&page=1
```

Desde la migración 0002 cada intento conserva el terreno al crearse; los registros anteriores se completan usando el terreno del punto al migrar. Mover un punto de acceso a otro terreno no cambia la autoridad sobre el historial ya guardado. Las autorizaciones se preparan en la semilla o Django Admin; su gestión por API y los dispositivos siguen pendientes.

## Apidog y pruebas

Lee [guía reproducible](apidog/README.md). La colección tiene 108 peticiones ordenadas, variables, captura de tokens/IDs y aserciones. Ejecuta todos los CRUD, la asignación y la Clase 4; conserva una vivienda de negocio nueva con dos participantes y 26 intentos de acceso por ejecución. No borra datos previos.

En otra terminal, con el servidor activo:

```bash
source .venv/bin/activate
python scripts/run_collection.py
```

Este programa repite las mismas peticiones y aserciones por HTTP; no abre Apidog ni ejecuta su motor JavaScript. Los resultados actuales están en [verificación de Clase 4](docs/VERIFICACION_CLASE4.md); se conserva la [verificación inicial](docs/VERIFICACION.md). Los scripts `pm.*` deben comprobarse tras importar en Apidog. La semilla genera `apidog/demo.environment.json` con los IDs de tu BD; ese archivo local se ignora en Git. Se versiona solo `demo.environment.example.json` como referencia.

Pruebas independientes de la BD demo:

```bash
python manage.py test core --verbosity 2
python manage.py check
python manage.py makemigrations --check --dry-run
```

Se usa SQLite temporal en las pruebas; la BD demo no se borra. La colección no debe ejecutarse contra datos reales. No se han hecho pruebas de carga ni concurrencia de hardware.

## Organización y alcance

`config/`: configuración/rutas. `core/models.py`: dominio. `serializers.py`: entrada/relaciones. `policies.py`: alcance. `services.py`: asignación y decisión transaccionales. `history.py`: contrato de intentos, filtros y paginación. `views.py`: CRUD y acciones. `core/migrations/`: esquema versionado. `core/tests.py` y `core/test_history.py`: pruebas y migración. `apidog/`: colección y entorno ficticio. `docs/`: DER, rúbrica, evidencia y fuentes.

Autorizaciones e intentos ya participan en el flujo actual. Las tablas de credenciales RFID y confirmaciones quedan preparadas para integración futura. No existe integración con lector, app móvil, proximidad o dispositivo de apertura. Una autorización de software y una confirmación física son eventos separados en el diseño. Clase 1 es el laboratorio preparatorio de equipos; no se mezcla ese catálogo en SmartConnect.

Dependencias exactas en `requirements.txt`. Configuración local: `DJANGO_DEBUG=1`, hosts localhost y clave de desarrollo. Para otro contexto exporta `DJANGO_SECRET_KEY`, `DJANGO_DEBUG=0` y revisa hosts, almacenamiento y despliegue. No se carga `.env` automáticamente. SQLite es una decisión académica local.

Referencias técnicas consultadas: [compatibilidad Django 5.2](https://docs.djangoproject.com/en/5.2/releases/5.2/), [DRF 3.16](https://www.django-rest-framework.org/community/3.16-announcement/), [Simple JWT](https://django-rest-framework-simplejwt.readthedocs.io/), [importación Apidog](https://docs.apidog.com/import-from-postman-635043m0).

## Repositorio y entrega Git

Repositorio del proyecto: [Bogotor/smartconnect-ti3041](https://github.com/Bogotor/smartconnect-ti3041). Publicación autorizada por el usuario; acceso privado. Para descargar con Git:

```bash
git clone https://github.com/Bogotor/smartconnect-ti3041.git
cd smartconnect-ti3041
```

El historial inicial registra la incorporación real del proyecto preparado con asistencia de Codex. Las ramas y el pull request de incorporación no acreditan aportes ni revisiones de un segundo integrante. GitHub Actions ejecuta las pruebas, la colección HTTP dos veces y la comprobación de persistencia en cada cambio a `main` o PR dirigido a ella; consulta el resultado real en la pestaña Actions.

Lee [colaboración y evidencias pendientes](docs/COLABORACION.md). La entrega es individual, según confirmó el titular de Bogotor. Quedan pendientes la demostración en Apidog y la defensa individual. Por instrucción del usuario, todavía no se agrega al docente; para su revisión posterior deberá tener acceso. El ZIP contiene las fuentes sin metadatos Git; para conservar historial y ramas usa `git clone`.
