# Guion breve de defensa

Proyecto: API SmartConnect para administrar personas, terrenos, viviendas y puertas, autorizar ingresos y conservar su historial. La demostración registra una decisión; no abre un portón físico.

## Antes de presentar

1. Iniciar Learner Lab existente. Comprobar la URL HTTPS `/api/info/`; si hay 503 tras reiniciar, actualizar el origen con `deploy/refresh_origin.py --execute` y el state.json privado, desde una sesión AWS autorizada. No crear otra instancia.
2. Abrir Apidog Desktop, proyecto SmartConnect TI3041 - Entrega final, módulo **SmartConnect FINAL corregido - 147 casos**, entorno AWS SmartConnect, ejecución Local. Los valores privados ya están guardados localmente en este Mac.
3. Tener abiertos informe PDF, informe HTML aprobado y PR #3. El ZIP incluye código y evidencias sin entorno privado ni base de datos; una instalación nueva requiere migrar y sembrar.

## Recorrido de 7-10 minutos

| Qué demostrar | Cómo mostrarlo | Qué explicar |
|---|---|---|
| Sistema desplegado | GET `/api/info/` por HTTPS | Django/DRF en EC2; API Gateway entrega HTTPS; SQLite persiste en EBS; DEBUG=False y secretos externos. |
| JWT y permisos | Casos 01-04; 50, 57-58 y 72 | Login y refresh 200; sin JWT 401; fuera de autoridad 403. Los roles se consultan en BD por terreno/vivienda. |
| Cuatro CRUD | Casos 05-40; recorrer uno en vivo | POST 201, GET/PUT/PATCH 200, DELETE 204 y GET posterior 404. Relaciones protegen borrados. |
| Asignación | Casos 43-57 | Carla puede asignar Diego en su vivienda. Duplicado 409, escalamiento y vivienda ajena 403; comparar participantes antes/después. |
| Semillas y trabajador | Caso 06, páginas 110-117; Fabián en 64-65 | 100 por maestro en BD vacía, semilla repetible; un trabajador puede tener autorización sin vivienda. |
| Seis ingresos obligatorios | 118 UID permitido, 119 UID bloqueado; 122 móvil permitido, 123 móvil denegado; 135 QR permitido y 136 segundo canje denegado | UID requiere lector autenticado; móvil obtiene persona del JWT; QR público consume una sola vez. Una decisión negativa válida también devuelve 201 y queda registrada. |
| QR y duración | 124-140, imagen 126, auditoría 144 | Código firmado, SVG protegido, ajuste conserva código/emisión y se audita; una puerta incorrecta no consume; vencido/revocado/usado no permite acceso. |
| Historial y persistencia | 94-100 y 143; informe de reinicio | Filtros dentro del ámbito, páginas 1/2 sin repetidos, orden estable. Los seis registros se consultaron tras reiniciar el servicio. |
| QA y Git | HTML aprobado, logs, PR3 y PR4 | 47 tests; Apidog 147 solicitudes y 231 aserciones, cero fallos; concurrencia permite una sola vez. Harold aportó README/SVG con commit real. |
| Diagramas | Páginas de arquitectura/DER del PDF | Flechas de flujo indican dirección. Cardinalidad junto a una entidad dice cuántas de esa entidad se vinculan a una del otro extremo. Un terreno puede tener 0..N viviendas; cada vivienda pertenece a 1 terreno. |

Ejecutar primero el escenario completo conserva las variables e IDs necesarios para repetir casos dependientes. Para repetir el segundo canje, emitir antes una invitación nueva y consumirla; el código usado no vuelve a habilitarse. No exponer JWT, contraseña, secreto del lector o QR vigente en capturas compartidas.

## Qué debe poder explicar cada integrante

- Serializer valida entradas; políticas verifican ámbito y autoridad; servicio decide y persiste en transacción; modelos y restricciones refuerzan integridad.
- Persona-vivienda es muchos a muchos mediante Participación, con tipo y unicidad por pareja. Terreno tiene un administrador; una persona puede administrar varios o ninguno.
- El canje QR y el intento se confirman juntos: si guardar falla, no se consume; dos solicitudes concurrentes producen solo un permitido.
- Persistencia, validación de entrada y permisos son pruebas diferentes. Un 403 de gestión no equivale al resultado de ingreso denegado con HTTP 201.
- RFID físico, GPS/proximidad real, app móvil y apertura física son integración futura. El laboratorio no ofrece SLA ni operación de producción.

## Actos pendientes de los estudiantes

Harold debe revisar la PR final con su cuenta; ambos deben preparar su explicación, presentar y entregar URL, PDF y hash exacto revisado. No se declara realizada esa defensa. El docente sigue sin invitación hasta que Claudio lo autorice.
