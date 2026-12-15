# Repetir la demostración en Apidog

1. Prepara una BD demo con `migrate` y `seed_demo --environment apidog/demo.environment.json`, desde la raíz del proyecto. No supongas IDs: el comando genera los de tu BD.
2. Inicia el servidor local en `http://127.0.0.1:8000`.
3. En Apidog importa `SmartConnect.postman_collection.json` como colección Postman v2.1. Importa también el entorno `demo.environment.json` y selecciónalo. Revisa la vista previa y conserva las peticiones/casos diferenciados: hay varias peticiones al mismo endpoint con cuerpos y tokens distintos.
4. Comprueba `base_url`, la ruta y las variables. Si Apidog separa la URL base de la ruta, evita duplicar `/api/`. Verifica que los scripts de pre/postprocesamiento se conservaron.
5. Ejecuta las 147 peticiones en orden, comenzando por **Login soporte**. Puedes crear un escenario de prueba con las peticiones ordenadas; no usa `pm.nextRequest`. La primera petición genera `run_id`. Los postprocesadores guardan access/refresh e IDs, y comprueban estados y resultados.
6. Los CRUD recorren POST, GET lista/detalle, PUT, GET de persistencia, PATCH, GET de persistencia, DELETE y GET 404. Se usa soporte para mostrar el ciclo completo sin mezclar restricciones del dominio.
7. El flujo de negocio crea una vivienda nueva, asigna Carla como propietaria administradora y permite que Carla incorpore a Diego. Guarda la lista de participantes antes de rechazos y la compara después. Prueba duplicado 409, intento de conceder administración 403 y vivienda externa 403.
8. Elena demuestra que ser arrendataria no permite asignar participantes. Ana demuestra que administrar Norte y arrendar en Externo tiene alcances distintos. El caso sin token y el de token inválido prueban 401. El refresh se usa en peticiones posteriores.
9. Guarda el informe real del escenario o capturas de método, ruta, estado, respuesta y aserciones. No compartas access/refresh en capturas públicas. Anota fecha, commit real revisado, participantes y observaciones.

El entorno generado contiene IDs, contraseña de prueba, credencial del lector y QR vencido para comprobar expiración; nunca tokens JWT persistidos. No publicarlo. `demo.environment.example.json` es una plantilla de referencia; importa `demo.environment.json`, generado por la semilla para tu propia BD. Este archivo local se excluye de Git para evitar cambios por IDs distintos entre equipos. Los IDs se regeneran mediante semilla. La colección crea identificadores temporales con `run_id`, por lo que puede repetirse en la misma BD. Conserva **una vivienda NEG-…, dos participaciones y los intentos del recorrido final por ejecución** como evidencia; los cuatro CRUD temporales se borran. La semilla no limpia esas evidencias. Para comenzar de cero usa una nueva ruta `SMARTCONNECT_DB`, no borres una BD con trabajo tuyo.

El 15/12/2026 la colección corregida se ejecutó realmente en Apidog Desktop 2.8.56 contra AWS: 147 solicitudes y 231 aserciones aprobadas, cero fallos. El informe HTML y la exportación original están en docs/final/cierre-2026-12-15. Los registros anteriores del ejecutor Python mantienen su procedencia. En caso de que tu versión de Apidog agrupe peticiones de una misma ruta, impórtalas como casos y reconstruye el escenario siguiendo sus nombres numerados. El ejecutor incluido mantiene exactamente ese orden.

Documentación oficial: [importación desde Postman](https://docs.apidog.com/import-from-postman-635043m0), [scripts compatibles y escenarios](https://docs.apidog.com/overview-593582m0), [referencia pm](https://docs.apidog.com/postman-scripts-reference-593586m0).

## Casos añadidos en Clase 4

Las peticiones 58–108 incorporan: 401 sin token; Elena permitida en el portón y denegada en su puerta; acceso deshabilitado; Fabián autorizado sin vivienda; historial propio del trabajador; detalle ajeno 403; Carla sin acceso al historial de todo el terreno; Bruno en terreno externo y Ana sin autoridad allí por ser arrendataria.

La colección envía 21 intentos adicionales permitidos para disponer de dos páginas reales. Consulta página 1 y 2 con Ana, comprueba orden y ausencia de repetidos, y combina filtros por persona, acceso, terreno, resultado y fechas. También prueba rango inválido, acceso inexistente, suplantación, alteración/borrado prohibidos y estado conservado tras esos rechazos.

Antes de importar esta versión, regenera el entorno con la semilla actual: se añadieron `acceso_compartido`, `acceso_privado`, `acceso_deshabilitado`, `acceso_externo`, `persona_fabian` y `persona_bruno`. Importa los casos nuevos o reemplaza la colección anterior; no mezcles una colección nueva con un entorno de Clase 3.

## Integración final UID y QR

Los casos 109–147 verifican info público, paginación/orden de maestros, lector autenticado, UID activo/bloqueado/desconocido, prohibición de suplantar con JWT, móvil permitido/denegado, emisión y descarga protegida de QR, cambios de duración, canje único, puerta incorrecta, expiración, revocación y auditoría. Regenera el entorno con la semilla de esta versión.

Para AWS importa el entorno privado remoto, cambia base_url solo si fue actualizado el despliegue y mantén credenciales fuera de capturas. El código QR activo se genera durante el escenario y se consume; no se incluye en la colección. Ejecuta la prueba concurrente por separado con scripts/check_concurrency_http.py.

## Configuración verificada en Apidog Desktop

- Proyecto 1430640: SmartConnect TI3041 - Entrega final. Módulo vigente: **SmartConnect FINAL corregido - 147 casos**. El módulo anterior conserva el diagnóstico; no combinar ambos.
- Escenario **EVA final - 147 casos AWS - 2026-12-15**, ID 2027084: 147 pasos en orden, una iteración y un hilo, ejecución Local, entorno AWS SmartConnect. Credenciales e IDs en **Valor local**; valor compartido de secretos vacío. No usar proxy cloud para las credenciales privadas.
- Desactivar contratos genéricos 200/JSON creados automáticamente por la importación en Ajustes > Validación de Respuesta (estado y schema). Las 231 aserciones específicas pm.test permanecen activas y comprueban estados, filtros y negocio; no se cambia la seguridad de la API.
- Desmarcar Guardar solicitudes/respuestas en el informe para no sincronizar JWT ni códigos. Mantener valores de variables localmente permite encadenar los pasos. Exportar el informe HTML al terminar.
- La colección fuente usa URL estructurada con query explícito. Comprobar Params del caso 95: terreno y page=2; caso 100: fecha_desde/fecha_hasta invertidas. Las URL como cadenas perdían esos filtros en esta versión de Apidog.
- Para reimportar la exportación normalizada usar `SmartConnect.exportado_Apidog.postman_collection.json`; para generar de nuevo la fuente usar `python scripts/build_collection.py`.

Normalización verificable de la exportación original:

```bash
python scripts/normalizar_exportacion_apidog.py \
  docs/final/cierre-2026-12-15/Apidog_exportacion_original.postman.json \
  /tmp/SmartConnect_exportado_normalizado.json
```

El exportador cambia base_url por baseUrl y deja query fuera de raw. El normalizador restaura el alias, completa raw y elimina solo ejemplos vacíos autogenerados; verifica que los 147 métodos, nombres, URL/query y scripts coincidan con la fuente. No transforma los fallos en aprobaciones: el resultado aprobado proviene de la repetición real del escenario.
