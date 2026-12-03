> Antecedente de Clase 3. Para el avance actual de 20 puntos, consulta [CLASE4.md](CLASE4.md).

# Trazabilidad de la pauta y preparación de defensa

Fuente principal: Clase 3, páginas 3–5 y 12–15. Máximo 30 puntos: tres criterios de 10. No se declara una nota obtenida. El docente debe revisar funcionamiento y evidencia real desde Apidog.

| Criterio | Implementación | Comprobación realizada | Pendiente de evidencia del equipo |
|---|---|---|---|
| Cuatro CRUD integrados (10) | Personas, terrenos, viviendas y accesos; relaciones y borrado protegido | Prueba automatizada del ciclo completo por maestro y peticiones HTTP 05–42 | Repetir dentro de Apidog y guardar resultados |
| Operación del negocio (10) | Asignar persona a vivienda, autoridad por relación, control del rol y no duplicidad, autor/fecha | Pruebas de éxito, duplicado y rechazo con estado BD intacto; HTTP 43–54 | Explicar transacción y comparar participantes antes/después en Apidog |
| JWT y permisos (10) | Login, access, refresh, 401, 403, listados filtrados y control origen/destino | Tests de token inválido/vencido/tipo incorrecto y roles contextuales; HTTP 01–04 y 45–57 | Mostrar obtención/renovación y dos alcances con usuarios distintos |

## Otros requisitos de las entregas

- Clase 2, páginas 11–12: repositorio nuevo, DER v1, BD inicial, un CRUD por integrante, datos ficticios y colección. Se prepara una API integrada con cuatro maestros; no se asignan nombres de integrantes ni se afirma trabajo de dos personas.
- Clase 3, página 14: URL del repositorio y hash revisado, ER y colección versionados, instalación, migraciones, datos, ramas por tarea y PR. La incorporación a GitHub usa commits, rama y PR reales; el enlace de entrega identifica la versión revisada. La modalidad confirmada por el usuario es individual; no se declara un segundo integrante ni una revisión de pareja.
- Clase 1, páginas 11–12: laboratorio de equipos como base técnica. Este proyecto aplica su patrón router/ViewSet/serializer sin incluir otro proyecto de préstamos.
- Problemática, páginas 1–2: diseño completo de personas, propiedades, trabajadores, RFID, accesos e historial. El DER cubre el contexto; integración y reglas futuras están identificadas como tales.
- No aparece una fecha calendario exacta en los PDF; Clase 3 habla de trabajo semanal y revisión en segunda sesión. Confirmar con el docente.

## Guion sugerido de defensa

1. Explicar por qué persona–vivienda es N:M y por qué el rol está en Participacion: una persona puede tener distinto rol en viviendas distintas.
2. Mostrar que cada terreno tiene un administrador responsable y que Ana administra dos terrenos, pero arrendar en otro no le da autoridad allí.
3. Ejecutar el ciclo completo de cada maestro y volver a consultar lo modificado. Mostrar 409 al intentar borrar un registro relacionado.
4. Con Carla, asignar a Diego a la vivienda de demostración. Leer participantes y verificar autor, tipo y fecha.
5. Repetir con otro tipo: 409, conservando el rol previo. Intentar conceder autoridad y operar en vivienda externa: 403, sin modificar participantes.
6. Quitar JWT: 401. Obtener access, usarlo, renovar con refresh y usar el nuevo access.
7. Distinguir tablas preparadas de integración real: una decisión permitida no demuestra apertura física ni proximidad.

## Registro a completar por el equipo (sin evidencia ficticia)

Modalidad: individual, confirmada por el usuario. Cuenta responsable: Bogotor. Implementación inicial preparada con asistencia de Codex; explicación y defensa personal pendientes. URL autorizada: https://github.com/Bogotor/smartconnect-ti3041 (privado). Commit revisado y rama/PR: consultar enlaces reales de entrega e historial. Ejecución en Apidog y capturas/informe: pendiente. Observaciones del docente: pendiente. Supuestos del DER aceptados/corregidos: pendiente.
