# Repetir la demostración en Apidog

1. Prepara una BD demo con `migrate` y `seed_demo --environment apidog/demo.environment.json`, desde la raíz del proyecto. No supongas IDs: el comando genera los de tu BD.
2. Inicia el servidor local en `http://127.0.0.1:8000`.
3. En Apidog importa `SmartConnect.postman_collection.json` como colección Postman v2.1. Importa también el entorno `demo.environment.json` y selecciónalo. Revisa la vista previa y conserva las peticiones/casos diferenciados: hay varias peticiones al mismo endpoint con cuerpos y tokens distintos.
4. Comprueba `base_url`, la ruta y las variables. Si Apidog separa la URL base de la ruta, evita duplicar `/api/`. Verifica que los scripts de pre/postprocesamiento se conservaron.
5. Ejecuta las 57 peticiones en orden, comenzando por **Login soporte**. Puedes crear un escenario de prueba con las peticiones ordenadas; no usa `pm.nextRequest`. La primera petición genera `run_id`. Los postprocesadores guardan access/refresh e IDs, y comprueban estados y resultados.
6. Los CRUD recorren POST, GET lista/detalle, PUT, GET de persistencia, PATCH, GET de persistencia, DELETE y GET 404. Se usa soporte para mostrar el ciclo completo sin mezclar restricciones del dominio.
7. El flujo de negocio crea una vivienda nueva, asigna Carla como propietaria administradora y permite que Carla incorpore a Diego. Guarda la lista de participantes antes de rechazos y la compara después. Prueba duplicado 409, intento de conceder administración 403 y vivienda externa 403.
8. Elena demuestra que ser arrendataria no permite asignar participantes. Ana demuestra que administrar Norte y arrendar en Externo tiene alcances distintos. El caso sin token y el de token inválido prueban 401. El refresh se usa en peticiones posteriores.
9. Guarda el informe real del escenario o capturas de método, ruta, estado, respuesta y aserciones. No compartas access/refresh en capturas públicas. Anota fecha, commit real revisado, participantes y observaciones.

El entorno entregado contiene solo IDs y contraseña ficticia local, nunca tokens. Los IDs se regeneran mediante semilla. La colección crea identificadores temporales con `run_id`, por lo que puede repetirse en la misma BD. Conserva **una vivienda NEG-… y dos participaciones por ejecución** como evidencia; los cuatro CRUD temporales se borran. La semilla no limpia esas evidencias. Para comenzar de cero usa una nueva ruta `SMARTCONNECT_DB`, no borres una BD con trabajo tuyo.

La colección se verificó mediante el ejecutor HTTP incluido, no desde la interfaz de Apidog. La importación y ejecución visual permanecen pendientes; no hay capturas inventadas. En caso de que tu versión de Apidog agrupe peticiones de una misma ruta, impórtalas como casos y reconstruye el escenario siguiendo sus nombres numerados. El ejecutor incluido mantiene exactamente ese orden.

Documentación oficial: [importación desde Postman](https://docs.apidog.com/import-from-postman-635043m0), [scripts compatibles y escenarios](https://docs.apidog.com/overview-593582m0), [referencia pm](https://docs.apidog.com/postman-scripts-reference-593586m0).
