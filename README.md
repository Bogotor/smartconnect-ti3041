# SmartConnect · TI3041

API académica de Programación Back End, INACAP La Serena. Integrantes: Claudio Tomás Romo Pizarro y Harold Concha. Docente: Javier Ahumada. Entrega: 15 de diciembre de 2026.

Gestiona cuatro maestros, asignaciones, permisos contextuales, JWT, accesos por UID/móvil/QR e historial. El lector, la proximidad y la apertura son simulados: `permitido` es una decisión de software y no acredita apertura física.

- [Informe técnico PDF](docs/Informe_Tecnico_SmartConnect.pdf)
- [Entrega, rúbrica y guion de defensa](docs/ENTREGA_FINAL.md)
- [Contrato completo de la API](docs/API_FINAL.md)
- [DER y supuestos](docs/DER.md)
- [Colaboración y revisión pendiente](docs/COLABORACION.md)
- [Guía Apidog](apidog/README.md)
- Los documentos de Clase 3 y Clase 4 conservan evidencias históricas; el contrato vigente es API_FINAL.

## Ejecutar en Mac

Requiere Python 3.12 o 3.13. La copia de trabajo está en `~/Developer/inacap/smartconnect-ti3041`.

```bash
cd ~/Developer/inacap/smartconnect-ti3041
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python manage.py migrate
python manage.py createcachetable
python manage.py collectstatic --noinput
python manage.py seed_demo --environment apidog/demo.environment.json
python manage.py runserver 127.0.0.1:8000
```

Visita http://127.0.0.1:8000/api/info/ para ver la información pública y http://127.0.0.1:8000/admin/ para gestionar el dominio. Las otras rutas requieren autenticación; abrirlas sin JWT puede devolver 401. No hay una aplicación móvil ni un portal visual desarrollado para esta entrega.

Para volver a ejecutar: activa `.venv` e inicia `runserver`. Control+C detiene el servidor. `db.sqlite3` conserva los datos; no se incluye en Git ni en el ZIP. La semilla es repetible, no borra evidencia ni restablece contraseñas existentes. Para probar desde cero sin borrar tu trabajo: exporta `SMARTCONNECT_DB="$PWD/demo_nueva.sqlite3"` antes de migrar, sembrar y ejecutar en todas las terminales.

## Cuentas ficticias

La contraseña inicial común de desarrollo es `SmartConnect-demo-2026!`. En AWS se genera una contraseña diferente, fuera del repositorio.

| Cuenta | Contexto |
|---|---|
| soporte | Superusuario para preparar y gestionar el dominio |
| ana | Administra Norte y Sur; arrienda en Externo sin administrarlo |
| bruno | Administra Externo |
| carla | Propietaria administradora de N-1/N-2; autorizada al portón Norte |
| diego | Conviviente y trabajador de Norte |
| elena | Arrendataria N-1; autorizada al portón, sin permiso a su puerta privada |
| fabian | Trabajador autorizado al portón, sin vivienda |
| operador | Consulta maestros del ámbito Norte; no administra |

Una BD vacía contiene 100 personas, terrenos, viviendas y puntos. Una BD con avances anteriores puede conservar más registros. No se insertan intentos ficticios: las peticiones generan los eventos.

## API y permisos

JWT: `POST /api/token/` con username/password; `POST /api/token/refresh/` con refresh. Access dura 15 minutos y refresh un día. En rutas protegidas envía `Authorization: Bearer <access>`. El QR público no requiere JWT. El lector usa `Authorization: Device <id>.<secreto>` y está vinculado a una puerta; no acepta un JWT de residente como sustituto.

Cuatro CRUD: `/api/personas/`, `/api/terrenos/`, `/api/viviendas/`, `/api/accesos/`, con detalle `{id}/`. Asignación: `POST /api/viviendas/{id}/asignar-persona/`. Los permisos se comprueban contra relaciones actuales de terreno y vivienda en la base de datos. `is_staff` no concede autoridad de negocio. Solo soporte escribe personas; el administrador gestiona su infraestructura y autorizaciones; el propietario administrador asigna participantes de sus viviendas e invita dentro de su autoridad. No se permite escalar el rol ni duplicar la participación.

Ingresos: `POST /api/accesos/uid/`, `/api/accesos/movil/`, `/api/accesos/invitacion/`. Invitaciones: `/api/invitaciones/`, imagen protegida `{id}/qr/`, acciones `{id}/ajustar-duracion/` y `{id}/revocar/`. Duración inicial de 30 minutos; administrador del terreno puede cambiarla entre 1 y 1440. Cambiar el valor predeterminado afecta solo las nuevas invitaciones. El ajuste individual conserva emisión/código y queda auditado. No reactiva invitaciones vencidas, utilizadas o revocadas.

El canje permitido consume el QR y guarda el intento en una transacción; dos solicitudes concurrentes producen un solo éxito. Una puerta incorrecta no consume. Los rechazos públicos no revelan datos personales. El historial guarda una huella del código, nunca el QR completo ni JWT. El endpoint público limita 60 solicitudes por minuto por dirección observada; detrás del proxy de esta demostración el límite es conservador y compartido.

Todas las colecciones tienen diez filas por página, `page`, `ordering` y desempate estable por ID. Historial `/api/intentos-acceso/` admite filtros por persona, acceso, terreno, medio, invitacion, resultado y fechas. Consulta los atributos de ordenamiento por recurso en API_FINAL.

Los intentos válidos permitidos y denegados responden 201. Los errores de entrada usan 400; autenticación 401; autoridad 403; inexistentes 404; conflictos de negocio 409. Historial inmutable. Un UID desconocido produce un intento denegado con persona nula.

## Pruebas reproducibles

Con el servidor activo, en otra terminal:

```bash
source .venv/bin/activate
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py test core --verbosity 2
python scripts/check_seed.py
python scripts/run_collection.py --environment apidog/demo.environment.json
python scripts/check_concurrency_http.py --environment apidog/demo.environment.json
```

La colección contiene 147 peticiones. `run_collection.py` comprueba HTTP y aserciones equivalentes; no ejecuta el motor JavaScript ni demuestra que se haya usado Apidog. Las evidencias reales locales están en `docs/final/`: 47 pruebas automatizadas, 147 peticiones dos veces y dos canjes HTTP concurrentes. En AWS se verificaron 147 peticiones dos veces, concurrencia, persistencia y once consultas de detalle desde Mac; evidencia en la misma carpeta. GitHub Actions repite la verificación con DEBUG=False.

Para Apidog importa `apidog/SmartConnect.postman_collection.json` y el entorno generado para tu BD, selecciona el entorno y ejecuta en orden. El entorno contiene contraseña, secreto del lector y un QR vencido de prueba: se ignora en Git. No lo publiques.

## AWS y configuración

URL base: https://smibs2jfk7.execute-api.us-east-1.amazonaws.com

Infraestructura autorizada de AWS Academy: EC2 t3.micro, disco persistente cifrado de 8 GiB, S3 privado para código y API Gateway HTTP con URL HTTPS. Gunicorn y Nginx sirven Django con DEBUG=False; secretos externos en `/etc/smartconnect.env`. El origen exige una cabecera privada que añade API Gateway. No hay SSH público. SQLite persiste en `/var/lib/smartconnect/db.sqlite3`. PostgreSQL es opcional mediante DATABASE_URL.

El despliegue está en `deploy/aws_lab.py`; sin `--execute` solo muestra el plan. No vuelvas a crear recursos para reiniciar: conserva `deploy/state.json`, que no se versiona. Al detener el laboratorio cambia la IP pública de EC2 y debe actualizarse el origen de API Gateway. La disponibilidad depende del Learner Lab y su saldo. No hay dominio propio, SLA ni validación de hardware.

`.env.example` describe variables; Django no carga ese archivo automáticamente. En producción son obligatorios DJANGO_SECRET_KEY, DJANGO_DEBUG=0, hosts y secretos de semilla externos. No publiques archivos de entorno generados, bases de datos ni claves.

## Git y entrega

Repositorio privado: https://github.com/Bogotor/smartconnect-ti3041

Revisión final: https://github.com/Bogotor/smartconnect-ti3041/pull/3. La copia de Developer usa `revision/evaluacion-final`; la rama remota es `feat/evaluacion-final`. La PR sigue abierta para la revisión de Harold antes de integrar en main.

Se utilizan ramas y pull requests reales. La incorporación inicial y la implementación final se realizaron con asistencia de Codex bajo autorización de Claudio; no se atribuyen commits o aprobaciones a Harold. Hvsh-bit fue invitado el 10 de diciembre de 2026; debe aceptar y realizar su revisión. El docente todavía no ha sido invitado por instrucción del usuario. Cada integrante debe entregar el hash revisado y preparar su defensa. Obtén el hash real con `git rev-parse HEAD`.
