# Cierre real del 15 de diciembre de 2026

- Código API sin cambios desde la integración final; actualización del formato de URL de la colección para Apidog.
- 47 pruebas Django correctas con DEBUG=False; configuración y migraciones sin cambios pendientes.
- Semilla idempotente; 147 peticiones HTTP locales dos veces, concurrencia y persistencia con servidor detenido.
- 147 peticiones HTTP por AWS dos veces, más concurrencia: un permitido, un denegado y dos registros.
- Apidog Desktop 2.8.56, entorno AWS SmartConnect, ejecución local del escenario 2027084: 147 solicitudes, 231 aserciones, cero fallos, 30,31 s. Informe exportado desde la aplicación, sin cuerpos/credenciales.
- Tras reiniciar el servicio smartconnect: seis viviendas NEG y 226 intentos; integridad SQLite y FK correctas. Se consultaron por HTTPS los seis registros obligatorios de UID/móvil/QR conservados.

`Apidog_diagnostico_importacion.html` conserva el primer recorrido: 137 aprobadas y diez fallos. Cinco fallos eran del contrato JSON autogenerado aplicado a 204/SVG; cinco eran aserciones de filtros/página cuyos query params se perdieron al importar URLs como cadenas. No se ocultó ese resultado. Se corrigió el generador a URL Postman estructurada, se reimportó como módulo independiente y se sustituyeron los pasos del escenario; la repetición está en `Apidog_informe_aprobado.html`.

Los contratos automáticos genéricos 200/JSON se desactivaron para esta colección importada. Se conservaron y ejecutaron todas las aserciones específicas pm.test de estado y negocio. Esto no desactiva JWT ni permisos de la API. El módulo vigente se llama **SmartConnect FINAL corregido - 147 casos**; el anterior conserva el diagnóstico. No ejecutar ambos módulos juntos.

`Apidog_exportacion_original.postman.json` es el archivo exportado sin modificaciones, sin entorno. La copia normalizada en `apidog/SmartConnect.exportado_Apidog.postman_collection.json` restaura el nombre base_url, completa raw con query y retira ejemplos vacíos autogenerados. No contiene respuestas capturadas inventadas. El normalizador verifica que nombres, métodos, consultas y scripts de las 147 solicitudes coincidan con la colección fuente.

La IP 32.197.182.149 corresponde a esta sesión; puede cambiar al reiniciar Learner Lab. La URL HTTPS permanece. Los archivos directamente en docs/final corresponden a las verificaciones históricas del 10/12, no a los conteos acumulados de hoy. No se afirma que los estudiantes ya hayan defendido el proyecto ni que Harold haya aprobado la PR final.
