# Entrega final y defensa

## Archivos vigentes

- Informe_Tecnico_SmartConnect.pdf: 13 apartados con modelo y pruebas AWS reales.
- DER.md y final/DER.mmd: DER completo, cardinalidades y supuestos.
- final/modelo-fisico.json y final/esquema-sqlite.sql: columnas, tipos, claves y restricciones de la BD migrada.
- API_FINAL.md: contratos de todas las rutas.
- ../apidog/SmartConnect.postman_collection.json: 147 peticiones, sin credenciales activas.
- final/: evidencia local y remota, sin contraseñas, JWT ni QR completos.

## Relación con los 100 puntos

| Criterio | Máximo | Implementación y evidencia |
|---|---:|---|
| Cuatro CRUD | 10 | Maestros y colección; relaciones y borrado protegido |
| Asignación | 10 | Autoridad, rol válido, unicidad y transacción; rechazo sin cambio |
| Token y permisos | 10 | Login/refresh, 401/403, ámbito en lista/detalle/escritura |
| Semillas | 5 | 100 por maestro en BD vacía; repetición sin duplicados |
| Intentos | 5 | Identidad servidor, autorización, fecha y resultado persistidos |
| Historial | 10 | Ámbito, filtros, páginas de diez y orden estable |
| Modelado | 5 | DER v3 y esquema físico del informe y archivos |
| Git/reproducción | 5 | Rama final, PR, migraciones, dependencias, README; aporte README de Harold integrado; revisión de PR final pendiente |
| Informe/pruebas | 10 | 47 tests, 147 HTTP dos veces, informe con AWS; Apidog real: 147 solicitudes y 231 aserciones aprobadas el 15/12 |
| Defensa | 10 | Guion preparado; demostración y explicación de ambos todavía deben realizarse |
| AWS | 10 | HTTPS, info, JWT, negocio, secretos externos y DEBUG=False verificados |
| QR | 10 | Código/imagen protegidos, canje público único, duración auditada y dos canjes simultáneos |

No es una nota otorgada ni una promesa de 100 puntos. Conserva los puntajes de avances sin sumarlos dos veces.

## Demostración en laboratorio

1. Iniciar Learner Lab y la instancia SmartConnectFinal existente. No crear otra. Si cambia la IP, ejecutar en CloudShell `python3 deploy/refresh_origin.py --execute` con su state.json privado.
2. Comprobar `https://smibs2jfk7.execute-api.us-east-1.amazonaws.com/api/info/`.
3. Usar el módulo SmartConnect FINAL corregido - 147 casos y el escenario EVA final - 147 casos AWS - 2026-12-15. En un equipo nuevo importar la colección y copiar el entorno remoto a Valores locales; seleccionar AWS SmartConnect. No publicar el entorno: contiene credenciales de prueba del servidor público.
4. Ejecutar en orden: JWT y renovación, cuatro CRUD, asignación válida/rechazos, seis ingresos, duración, historial, dos páginas y orden invertido.
5. Revisar persistencia con GET de detalle y el historial autorizado. Mostrar trabajador Fabián sin vivienda.
6. Abrir docs/final/cierre-2026-12-15/Apidog_informe_aprobado.html y la colección exportada real. La prueba ya se ejecutó; repetirla en vivo permite demostrar comprensión. Los cuerpos sensibles se omitieron del informe de Apidog.
7. Harold ya aceptó y aportó el README mediante PR #4; aún debe revisar la PR #3 final con su propia cuenta. Registrar observaciones y aportes reales. Ambos entregan URL y hash revisado.
8. Preparar explicación del serializer, políticas, transacción QR, unicidad, migraciones, permisos históricos y diferencia entre decisión permitida y apertura física.

El acceso del docente sigue sin enviarse por instrucción del usuario. Resolverlo cuando autorice su cuenta. No se ha presentado ni realizado la defensa en nombre de los estudiantes.

## Verificaciones reales

Código desplegado de base: 71a7ecb. Corrección del origen aplicada en AWS y registrada en 0e372c51e2883f06225f0bd532dc09f19e783ddc. Las demás modificaciones finales son documentación/evidencia y el actualizador del origen.

El 10/12/2026 se ejecutaron 147 peticiones con aserciones dos veces por HTTPS público desde EC2. Dos canjes concurrentes produjeron un permitido y un denegado, ambos persistidos. Desde el Mac se consultaron once intentos UID/móvil/QR para comprobar los registros. No se usó la interfaz Apidog para estos resultados.

`http-aws.txt`, `http-aws-repeticion.txt`, `evidencia-aws.json`, `intentos-aws-persistidos.json`, `concurrencia-aws.json` y `persistencia-aws.txt` permiten contrastar esas afirmaciones. Los logs de Clase 3/4 son históricos y conservan sus conteos de entonces.

## Cierre del 15/12/2026

47 tests automatizados; 147 peticiones locales dos veces; 147 peticiones AWS dos veces; concurrencia QR correcta; Apidog Desktop: 147/147 y 231 aserciones, cero fallos. El servicio de AWS se reinició y conservó 226 intentos y seis viviendas de negocio; se consultaron seis registros obligatorios por HTTPS después del reinicio. Evidencia y diagnóstico inicial conservados en [cierre-2026-12-15](final/cierre-2026-12-15/README.md).

[Guion breve para ambos integrantes](GUIA_DEFENSA.md). Pendientes humanos: revisión de Harold en PR #3, defensa presencial y entrega del informe/URL/hash al docente. El laboratorio debe estar iniciado durante la demostración.
