# Verificación real de Clase 4 — 3 de diciembre de 2026

Se probó la ampliación sobre la versión de Clase 3, en una rama de trabajo y una BD SQLite separada de la copia local. Python 3.12, mismas dependencias exactas de `requirements.txt`. Se conserva la evidencia del 1 de diciembre como antecedente, sin atribuirla a los cambios nuevos.

## Semillas

`migrate`, `seed_demo` y `scripts/check_seed.py` en una BD vacía produjeron **100 personas, 100 terrenos, 100 viviendas y 100 puntos**, siete cuentas y relaciones coherentes. La segunda ejecución mantuvo todos los conteos, incluidas autorizaciones y participaciones. No creó intentos de acceso artificiales. La prueba automatizada también verifica que no se restablezca una contraseña existente.

Registro real: `clase4-semillas.txt`; variables ficticias: `clase4-datos-demo.json`. Las viviendas e intentos de la colección se agregan posteriormente y no son duplicaciones de la semilla.

## Pruebas automatizadas

Comando: `python manage.py test core --verbosity 2`.

**32 pruebas correctas**, incluidas las 15 previas y 17 de historial/migración. Cubren residente autorizado y denegado, trabajador sin vivienda, punto deshabilitado, revocación con el mismo JWT, imposibilidad de suplantar persona/resultado/fecha, 401/403/404, lectura propia o por terreno, filtros combinados, rango inclusivo local/ISO, valores inválidos, dos páginas con desempate por ID, protección de borrado y ámbito histórico tras mover el punto. Django Admin permite lectura del historial pero prohíbe crear/modificar/eliminar intentos incluso a soporte.

La prueba de migración crea un intento bajo el esquema 0001, migra a 0002 y comprueba conservación de persona, resultado, fecha y terreno completado. Los intentos anteriores al cambio se completan con el terreno del punto al migrar; no se atribuye una capacidad de reconstrucción histórica que el esquema anterior no tenía.

Registro íntegro: `clase4-pruebas-automatizadas.txt`.

## Colección por HTTP

**108/108 peticiones y aserciones correctas**, repetidas dos veces en la misma BD. Se utilizó `scripts/run_collection.py` contra un servidor de prueba local en el puerto 8014, con un entorno temporal cuya única diferencia fue la URL base. El entorno del repositorio conserva puerto 8000 para uso normal.

Las primeras 57 peticiones conservan los escenarios de Clase 3 y verifican también el volumen mínimo de los maestros. Las peticiones 58–108 prueban los nuevos escenarios. Cada ejecución crea 26 intentos verdaderamente enviados a la API; las dos páginas no provienen de insertar historial ficticio directamente en BD. Se comparan los participantes y el historial antes/después de los rechazos correspondientes.

Registros: `clase4-http.txt` y `clase4-http-repeticion.txt`. No contienen access/refresh ni contraseñas reales. Los 109 bloques JavaScript de la colección pasaron una comprobación de sintaxis. **No se ejecutó la aplicación Apidog**: la importación, su motor de scripts y las capturas deben demostrarse allí; el ejecutor HTTP no los sustituye.

## Persistencia e integridad

Tras detener el servidor, un proceso nuevo ejecutó `scripts/check_persistence.py`: dos viviendas de negocio con sus participantes, **52 intentos persistidos**, casos permitido/denegado/trabajador identificables y dirección externa sin alterarse por el rechazo 403. SQLite pasó comprobación de integridad y de claves foráneas.

Registro: `clase4-persistencia.txt`. La base de prueba queda fuera de Git y del ZIP.

## Configuración y migraciones

`manage.py check` sin incidencias y `makemigrations --check --dry-run` sin cambios pendientes. Nueva migración: `0002_intento_terreno_historico`, con backfill e índices. Registros: `clase4-comprobaciones.txt` y `clase4-migraciones.txt`.

GitHub Actions queda configurado para repetir migraciones, pruebas, semilla con segunda carga, colección dos veces y persistencia. Su ejecución real y el commit revisado se identifican mediante los enlaces del PR de esta entrega; no se declaran resultados remotos antes de que terminen.

## Pendientes de evaluación

Demostración en Apidog y defensa individual. No se simularon revisión de un compañero ni capturas. Se mantiene el repositorio privado y no se invita al docente. No se ha integrado RFID, proximidad, apertura física, despliegue ni concurrencia de dispositivos. La pauta es una referencia de cobertura y no una nota asignada.
