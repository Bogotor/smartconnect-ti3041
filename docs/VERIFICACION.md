# Verificación real — 1 de diciembre de 2026

Entorno: Mac, Python 3.12.16; versiones instaladas exactas en `requirements.txt`. SQLite local. Se ejecutaron las migraciones desde BD vacía y la semilla, no solo una revisión estática.

## Pruebas automatizadas

Comando: `python manage.py test core --verbosity 2`.

Resultado: **15 pruebas correctas**, con subcasos para los cuatro maestros. Registro íntegro: `pruebas-automatizadas.txt`. Se verifican escritura y lectura ORM, datos tras PUT/PATCH, DELETE/404, autoridad, unicidad en BD, rechazos sin cambios, cuentas sin persona, trabajador sin vivienda, separación de `is_staff`, permisos de origen/destino y JWT válido/inválido/vencido/renovado.

La primera ejecución descubrió una colisión entre la cuenta `ana` del fixture de tests y la semilla. Se separó la prueba de semilla en una clase con BD limpia y se agregó un error explícito si una cuenta demo ya está vinculada a otra persona. El registro entregado corresponde a la ejecución final corregida.

## Colección por HTTP

Comando con servidor local activo: `python scripts/run_collection.py`.

Resultado: **57/57 peticiones y sus aserciones correctas**, repetidas una segunda vez en la misma base. Registros: `pruebas-http.txt` y `pruebas-http-repeticion.txt`. Incluyen cuatro CRUD completos, lectura después de PUT/PATCH, DELETE seguido de 404, borrado protegido 409, relación inválida 400, login/refresh, 401, 403, asignación válida 201, duplicado 409 y comparación del estado antes/después de rechazos.

El ejecutor interpreta la especificación `x-smartconnect` incluida en cada petición; no ejecuta JavaScript ni el motor de Apidog. Los scripts `pm.*` contienen las aserciones equivalentes para importación. Sus 58 bloques JavaScript pasaron una comprobación de sintaxis con Node; no se ejecutaron en el motor de Apidog. **No se abrió ni ejecutó la interfaz de Apidog**, por lo que su importación, las capturas y el informe de escenario siguen pendientes de realizar allí.

## Persistencia después de detener el servidor

Se detuvo el servidor y se ejecutó `python scripts/check_persistence.py` desde un proceso nuevo. Resultado: ambas viviendas de negocio y sus dos participantes siguieron almacenados, con Diego como arrendatario pese al intento duplicado de cambiarlo a propietario. La dirección externa no se alteró tras el 403. SQLite pasó `integrity_check` y `foreign_key_check`.

Registro: `pruebas-persistencia.txt`. Este comando requiere haber ejecutado la colección sobre la BD demo; no es una prueba inicial sobre una BD vacía. La BD local permanece en el equipo, se excluye del ZIP y se reproduce con migraciones/semilla/colección.

## Migraciones y configuración

`python manage.py check`: sin incidencias. `python manage.py makemigrations --check --dry-run`: sin cambios pendientes. Registro: `comprobaciones.txt`.

## Límites de la evidencia

No hay evidencia de integración RFID, proximidad, apertura física, despliegue, carga ni concurrencia de dispositivos. En la verificación inicial aún no había commits ni publicación. La publicación posterior autorizada incorpora un historial y PR reales; la modalidad individual fue confirmada por el usuario y no se atribuyen contribuciones o revisiones a un segundo integrante. Consultar `COLABORACION.md` y los enlaces de entrega. El objetivo técnico apunta a los 30 puntos, pero no se atribuye una calificación ni se sustituye la revisión docente.
