<h1 align="center">
  <img src="docs/assets/smartconnect.svg" alt="SmartConnect · API de accesos residenciales · TI3041" />
</h1>

<p align="center">
  <strong>Python 3.12–3.13</strong> · Django 5.2 · Django REST Framework 3.16 · SQLite · JWT
</p>

<p align="center">
  <a href="#inicio-rápido">Inicio rápido</a> ·
  <a href="#demostración">Demostración</a> ·
  <a href="#referencia-de-la-api">API</a> ·
  <a href="#pruebas-y-evidencias">Pruebas</a> ·
  <a href="#contribuidores">Contribuidores</a>
</p>

SmartConnect es una API académica de **Programación Back End TI3041** para gestionar personas, terrenos, viviendas y puntos de acceso. Permite asignar participantes a una vivienda, decidir si una persona está autorizada en un punto y consultar el historial según los permisos de cada cuenta.

| Gestión residencial | Decisión de acceso | Historial |
| --- | --- | --- |
| Cuatro CRUD y asignación transaccional de personas a viviendas. | Identidad por JWT y autorización explícita para cada punto. | Intentos permitidos y denegados, filtros combinables y páginas de 10 registros. |

La **Clase 3** cubre CRUD, asignaciones y JWT. La **Clase 4** incorpora datos de demostración, decisiones de acceso e historial. La integración final agrega UID, ingreso móvil simulado e invitaciones QR de un solo uso. La API registra la decisión; el lector físico, la geolocalización, la app móvil y la apertura real quedan como trabajo futuro. [Entrega final y rúbrica](docs/ENTREGA_FINAL.md) · [Informe técnico](docs/Informe_Tecnico_SmartConnect.pdf). [Rúbrica de Clase 3](docs/RUBRICA.md) · [Contrato y pauta de Clase 4](docs/CLASE4.md)

## Cómo funciona

```mermaid
flowchart TD
    Login["Iniciar sesión y obtener un JWT"] --> Intento["Enviar el ID del punto de acceso"]
    Intento --> Decision{"¿Punto activo y autorización activa?"}
    Decision -->|Sí| Permitido["Permitido"]
    Decision -->|No| Denegado["Denegado"]
    Permitido --> Registro["Guardar intento con persona, fecha, motivo y terreno"]
    Denegado --> Registro
    Registro --> Historial["Consultar historial dentro del ámbito autorizado"]
```

En el ingreso móvil, la API obtiene la persona desde el JWT y consulta sus autorizaciones en cada solicitud. El lector UID usa una credencial Device y el canje QR identifica la invitación. Un intento válido devuelve **HTTP 201** en ambos resultados. El campo `resultado` indica la decisión. El historial conserva el terreno del momento del intento, incluso si el punto se traslada después. [Flujo y decisiones de diseño](docs/DER.md)

## Inicio rápido

Necesitas **Python 3.12 o 3.13** y acceso al repositorio privado. Si ya tienes el proyecto descargado, abre una terminal en su carpeta.

```bash
git clone https://github.com/Bogotor/smartconnect-ti3041.git
cd smartconnect-ti3041
```

En macOS o Linux, crea un entorno virtual, aplica las migraciones y carga los datos ficticios. Si instalaste Python 3.13, usa `python3.13` en la primera línea.

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python manage.py migrate
python manage.py seed_demo --environment apidog/demo.environment.json
python manage.py runserver 127.0.0.1:8000
```

| Destino | Dirección |
| --- | --- |
| API JSON protegida por JWT | [127.0.0.1:8000/api/](http://127.0.0.1:8000/api/) |
| Django Admin | [127.0.0.1:8000/admin/](http://127.0.0.1:8000/admin/) |

En una base vacía, la semilla carga **100 personas, 100 terrenos, 100 viviendas y 100 puntos de acceso**, además de ocho cuentas vinculadas a esas personas. Volver a cargarla conserva los datos y contraseñas existentes. Los intentos se generan al llamar a la API.

<details>
<summary>Ver cuentas de demostración y roles</summary>

Contraseña inicial de las cuentas ficticias para uso local: `SmartConnect-demo-2026!`.

| Cuenta | Escenario |
| --- | --- |
| `soporte` | Superusuario para gestionar los catálogos y consultar todo el historial. |
| `ana` | Administra Demo Norte y Demo Sur. Arrienda en Demo Externo. |
| `bruno` | Administra Demo Externo y tiene autorización para su portón. |
| `carla` | Propietaria administradora de N-1 y N-2. También es propietaria en S-1. |
| `diego` | Conviviente en N-2 y trabajador de Demo Norte. Sirve para probar asignaciones. |
| `elena` | Arrendataria de N-1. Tiene autorizado el portón de Norte. |
| `fabian` | Trabajador de Norte sin vivienda. Tiene autorizado el portón compartido. |
| `operador` | Consulta maestros del ámbito Norte, sin autoridad de administración. |

</details>

SQLite guarda los datos en `db.sqlite3`. Para aislar una nueva demostración, ejecuta `export SMARTCONNECT_DB="$PWD/demo_nueva.sqlite3"` antes de migrar y usa el mismo valor en las terminales de la demo. La semilla genera `apidog/demo.environment.json` con los IDs de esa base. [Configuración local](config/settings.py) · [Dependencias exactas](requirements.txt)

## Demostración

Con el servidor activo, abre otra terminal en la raíz del proyecto. El siguiente recorrido inicia sesión como Elena, envía un intento al **Portón Demo Norte** y otro a la **Puerta N-1**, y consulta los intentos denegados de su cuenta.

```bash
source .venv/bin/activate
API=http://127.0.0.1:8000/api

TOKEN=$(curl -fsS "$API/token/" \
  -H 'Content-Type: application/json' \
  -d '{"username":"elena","password":"SmartConnect-demo-2026!"}' |
  python -c 'import json, sys; print(json.load(sys.stdin)["access"])')

for variable in acceso_compartido acceso_privado; do
  ACCESO=$(python -c 'import json, sys
with open("apidog/demo.environment.json") as archivo:
    print(next(item["value"] for item in json.load(archivo)["values"]
               if item["key"] == sys.argv[1]))' "$variable")

  curl -fsS "$API/intentos-acceso/" \
    -H "Authorization: Bearer $TOKEN" \
    -H 'Content-Type: application/json' \
    -d "{\"acceso\":$ACCESO}" \
    -w '\nHTTP %{http_code}\n'
done

curl -fsS "$API/intentos-acceso/?resultado=denegado&page=1" \
  -H "Authorization: Bearer $TOKEN" | python -m json.tool
```

| Punto | HTTP | Resultado en una base recién sembrada |
| --- | --- | --- |
| Portón Demo Norte | 201 | `permitido` · `autorizacion_activa` |
| Puerta N-1 | 201 | `denegado` · `sin_autorizacion_activa` |

Para recorrer los CRUD, asignaciones, JWT e historial, importa la [colección de 147 peticiones](apidog/SmartConnect.postman_collection.json) y el entorno generado. [Guía de Apidog](apidog/README.md)

## Referencia de la API

Las rutas de gestión reciben `Authorization: Bearer <access>`. El lector UID usa `Authorization: Device <id>.<secreto>` y el canje público QR no requiere JWT. El token de acceso dura 15 minutos y el de renovación, un día.

| Método | Ruta | Operación |
| --- | --- | --- |
| `POST` | `/api/token/` | Recibe `username` y `password`. Devuelve `access` y `refresh`. |
| `POST` | `/api/token/refresh/` | Recibe `refresh` y emite otro token de acceso. |
| `GET` · `POST` | `/api/personas/` · `/api/terrenos/` · `/api/viviendas/` · `/api/accesos/` | Lista registros visibles o crea un registro según el rol. |
| `GET` · `PUT` · `PATCH` · `DELETE` | `/api/{recurso}/{id}/` | Consulta, reemplaza, modifica o elimina un registro de los cuatro recursos. |
| `POST` | `/api/viviendas/{id}/asignar-persona/` | Recibe `persona` y `tipo`. Registra quién hizo la asignación y cuándo. |
| `GET` | `/api/viviendas/{id}/participantes/` | Lista los participantes para quien administra la vivienda. |
| `POST` | `/api/intentos-acceso/` | Recibe solo `acceso` y guarda la decisión calculada en el servidor. |
| `GET` | `/api/intentos-acceso/` | Lista el historial visible con filtros y paginación. |
| `GET` | `/api/intentos-acceso/{id}/` | Consulta un intento dentro del ámbito autorizado. |
| `POST` | `/api/accesos/uid/` · `/api/accesos/movil/` · `/api/accesos/invitacion/` | Decide y registra ingresos UID, móvil simulado o QR. |
| `GET` · `POST` | `/api/invitaciones/` | Lista invitaciones propias/visibles o emite una dentro de su autoridad. |
| `GET` · `POST` | `/api/invitaciones/{id}/qr/` · `{id}/ajustar-duracion/` · `{id}/revocar/` | Imagen SVG protegida; ajuste auditado; revocación. |

Consulta los cuerpos, métodos y permisos completos en [API_FINAL.md](docs/API_FINAL.md). La duración inicial es 30 minutos, configurable entre 1 y 1440. Ajustar una invitación vigente conserva su emisión y código; no reactiva una vencida, usada o revocada. El canje y el intento se guardan juntos; dos canjes concurrentes permiten solo uno. Una puerta incorrecta no consume el código. El historial conserva una huella, sin QR completo ni JWT.

<details>
<summary>Ver ejemplos de alta y reglas de asignación</summary>

Sustituye los IDs por los de tu base.

| Recurso | Cuerpo JSON de ejemplo |
| --- | --- |
| Persona | `{"identificador":"FICTICIO-100","nombre":"Persona Demo","email":"demo@example.invalid"}` |
| Terreno | `{"nombre":"Terreno Demo","direccion":"Calle ficticia 1","administrador":2}` |
| Vivienda | `{"terreno":1,"codigo":"A-20","tipo":"casa"}` |
| Punto de acceso | `{"terreno":1,"vivienda":null,"nombre":"Portón compartido","activo":true}` |
| Asignación | `{"persona":5,"tipo":"arrendatario"}` |

Los tipos de asignación son `propietario_administrador`, `propietario`, `arrendatario` y `conviviente`. Cada pareja persona–vivienda admite un solo tipo. La persona debe estar en el ámbito visible de quien asigna. Un punto compartido usa `"vivienda":null`. Cuando se indica una vivienda, debe corresponder al terreno del punto.

</details>

### Permisos

| Rol | Gestión | Historial visible |
| --- | --- | --- |
| Soporte | Gestiona los cuatro recursos, las asignaciones y los roles. | Todos los intentos. |
| Administrador de terreno | Edita nombre y dirección de su terreno y gestiona sus viviendas, puntos y asignaciones. Puede conceder el rol de propietario administrador en su ámbito. | Intentos propios y de los terrenos que administra. |
| Propietario administrador | Gestiona participantes de sus viviendas y puede asignar roles de propietario, arrendatario o conviviente. | Intentos propios. |
| Residente o trabajador | Consulta su ficha, los terrenos y viviendas vinculados y los puntos autorizados. | Intentos propios. |

Las autorizaciones se preparan por semilla o en Django Admin. Son explícitas por persona y punto, incluso para soporte. La API vuelve a consultar los permisos de la cuenta en cada solicitud. [Reglas de visibilidad y escritura](docs/DER.md)

### Historial y respuestas

El historial admite los filtros combinables `persona`, `acceso`, `terreno`, `resultado`, `fecha_desde` y `fecha_hasta` dentro del ámbito del usuario. Las fechas aceptan ISO 8601 o `YYYY-MM-DD`. Una fecha final sin hora abarca todo ese día en `America/Santiago`.

Todas las colecciones responden con `count`, `next`, `previous` y `results`, con diez filas por página y `ordering` con desempate estable por ID. El historial usa fecha e ID descendentes por defecto y es de solo lectura. También admite `medio` e `invitacion`, siempre después de limitar el ámbito del usuario.

- **200 / 201 / 204** corresponden a consulta o actualización, creación y borrado, respectivamente.
- **400 / 401** corresponden a datos inválidos o a un JWT ausente, inválido o vencido.
- **403 / 404** distinguen una operación sin permiso de un ID inexistente.
- **409** indica una asignación duplicada o un borrado bloqueado por relaciones existentes.

## Pruebas y evidencias

```bash
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py test core
python scripts/check_seed.py
```

`check_seed.py` comprueba el volumen y la segunda carga sobre una base de demostración ya preparada. Para probar la colección por HTTP, ejecuta `python scripts/run_collection.py` con el servidor activo. Cada recorrido conserva una vivienda de negocio, dos participaciones y los intentos del recorrido final como evidencia.

| Evidencia | Cobertura |
| --- | --- |
| [Verificación de Clase 4](docs/VERIFICACION_CLASE4.md) | 32 pruebas automatizadas, dos recorridos de 108 peticiones HTTP y persistencia tras detener el servidor. |
| [GitHub Actions](https://github.com/Bogotor/smartconnect-ti3041/actions/workflows/verificacion.yml) | Migraciones, pruebas, semilla, dos ejecuciones HTTP y verificación de persistencia. |
| [Integración final](docs/ENTREGA_FINAL.md) | 47 pruebas automatizadas, 147 peticiones HTTP repetibles, UID/móvil/QR, concurrencia y AWS. |
| [Cierre QA del 15/12](docs/final/cierre-2026-12-15/README.md) | Apidog real: 147 solicitudes y 231 aserciones sin fallos; exportación, HTTP local/AWS y persistencia tras reinicio. |
| [Guion de defensa](docs/GUIA_DEFENSA.md) | Recorrido breve para presentar la rúbrica entre ambos integrantes. |
| [Material de la unidad](docs/fuentes/) | Enunciado del proyecto y guías de clase en PDF y texto. |

## Estructura del proyecto

| Ruta | Responsabilidad |
| --- | --- |
| [`config/`](config/) | Configuración Django, JWT y rutas de la API. |
| [`core/`](core/) | Modelos, serialización, permisos, servicios, historial, migraciones y pruebas. |
| [`apidog/`](apidog/) | Colección Postman 2.1, entorno de ejemplo y guía de importación. |
| [`scripts/`](scripts/) | Ejecutor HTTP, generador de colección y comprobaciones de semilla y persistencia. |
| [`docs/`](docs/) | Modelo de datos, rúbricas, guías de clase y evidencias. |

## Contribuidores

| Persona | Aporte |
| --- | --- |
| [Claudio Tomás Romo Pizarro · @Bogotor](https://github.com/Bogotor) | Responsable del proyecto académico e implementación original. |
| [Harold · @Hvsh-bit](https://github.com/Hvsh-bit) | Rediseño del README, documentación de la API y guía de demostración. |

La entrega final identifica a Claudio y Harold. El aporte de Harold al README consta en el commit `2b8fa78`; la revisión del código final en [PR #3](https://github.com/Bogotor/smartconnect-ti3041/pull/3) debe realizarla con su propia cuenta. [Procedencia y colaboración](docs/COLABORACION.md)

La API pública usa [AWS HTTPS](https://smibs2jfk7.execute-api.us-east-1.amazonaws.com/api/info/). Depende de que Learner Lab esté iniciado. Si cambia la IP, actualiza el origen con `python3 deploy/refresh_origin.py --execute`, sin crear otra instancia. Los secretos y el entorno remoto son privados; no se incluyen en Git ni en el ZIP. El docente aún no está invitado por instrucción del usuario.
