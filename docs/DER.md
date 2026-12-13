# SmartConnect — DER v3 y decisiones

Diseño elaborado antes de implementar. Fuente: los seis PDF originales en `docs/fuentes/`. Modelo físico completo del contexto; la API de esta entrega expone los cuatro maestros, asignaciones e intentos/historial. Las tablas de integración quedan preparadas, sin afirmar que exista lectura RFID o apertura real.

```mermaid
erDiagram
    Persona {
        BigAutoField id PK
        CharField identificador UK
        CharField nombre
        CharField email
        OneToOneField usuario_id UK,FK
    }
    Terreno {
        BigAutoField id PK
        CharField nombre
        CharField direccion
        PositiveIntegerField duracion_invitacion_minutos
        ForeignKey administrador_id FK
    }
    Vivienda {
        BigAutoField id PK
        ForeignKey terreno_id FK
        CharField codigo
        CharField tipo
    }
    Participacion {
        BigAutoField id PK
        ForeignKey persona_id FK
        ForeignKey vivienda_id FK
        CharField tipo
        ForeignKey asignada_por_id FK
        DateTimeField creada
    }
    Trabajo {
        BigAutoField id PK
        ForeignKey persona_id FK
        ForeignKey terreno_id FK
        CharField funcion
        BooleanField activo
    }
    PuntoAcceso {
        BigAutoField id PK
        ForeignKey terreno_id FK
        ForeignKey vivienda_id FK
        CharField nombre
        BooleanField activo
    }
    Credencial {
        BigAutoField id PK
        CharField uid UK
        ForeignKey persona_id FK
        BooleanField activa
    }
    Autorizacion {
        BigAutoField id PK
        ForeignKey persona_id FK
        ForeignKey punto_id FK
        BooleanField activa
    }
    Intento {
        BigAutoField id PK
        ForeignKey persona_id FK
        ForeignKey credencial_id FK
        ForeignKey punto_id FK
        ForeignKey terreno_id FK
        ForeignKey invitacion_id FK
        ForeignKey solicitante_id FK
        CharField nombre_invitado
        CharField identificador_recibido
        CharField medio
        CharField resultado
        CharField motivo
        DateTimeField fecha
    }
    Confirmacion {
        BigAutoField id PK
        ForeignKey intento_id FK
        BooleanField abierto
        DateTimeField fecha
        CharField detalle
    }
    Dispositivo {
        BigAutoField id PK
        CharField nombre
        ForeignKey punto_id FK
        CharField clave_hash
        BooleanField activo
    }
    Invitacion {
        BigAutoField id PK
        ForeignKey solicitante_id FK
        ForeignKey punto_id FK
        ForeignKey terreno_id FK
        CharField nombre_invitado
        CharField nonce UK
        DateTimeField emitida_en
        PositiveIntegerField duracion_minutos
        DateTimeField vence_en
        CharField estado
        DateTimeField utilizada_en
        DateTimeField revocada_en
        ForeignKey revocada_por_id FK
    }
    CambioDuracion {
        BigAutoField id PK
        ForeignKey terreno_id FK
        ForeignKey invitacion_id FK
        ForeignKey actor_id FK
        PositiveIntegerField anterior
        PositiveIntegerField nuevo
        DateTimeField fecha
    }
    User o|--o| Persona : usuario
    Persona ||--o{ Terreno : administrador
    Terreno ||--o{ Vivienda : terreno
    Persona ||--o{ Participacion : persona
    Vivienda ||--o{ Participacion : vivienda
    User o|--o{ Participacion : asignada_por
    Persona ||--o{ Trabajo : persona
    Terreno ||--o{ Trabajo : terreno
    Terreno ||--o{ PuntoAcceso : terreno
    Vivienda o|--o{ PuntoAcceso : vivienda
    Persona ||--o{ Credencial : persona
    Persona ||--o{ Autorizacion : persona
    PuntoAcceso ||--o{ Autorizacion : punto
    Persona o|--o{ Intento : persona
    Credencial o|--o{ Intento : credencial
    PuntoAcceso ||--o{ Intento : punto
    Terreno ||--o{ Intento : terreno
    Invitacion o|--o{ Intento : invitacion
    Persona o|--o{ Intento : solicitante
    Intento ||--o{ Confirmacion : intento
    PuntoAcceso ||--o{ Dispositivo : punto
    Persona ||--o{ Invitacion : solicitante
    PuntoAcceso ||--o{ Invitacion : punto
    Terreno ||--o{ Invitacion : terreno
    User o|--o{ Invitacion : revocada_por
    Terreno ||--o{ CambioDuracion : terreno
    Invitacion o|--o{ CambioDuracion : invitacion
    User o|--o{ CambioDuracion : actor
```

## Cómo leer las relaciones

En los DER del informe, cada cardinalidad se coloca junto al extremo de la entidad correspondiente: `1` significa exactamente uno, `0..1` ninguno o uno y `0..N` cero o muchos. Por ejemplo, la relación Terreno-Vivienda tiene `1` junto a Terreno y `0..N` junto a Vivienda: cada vivienda pertenece a un terreno y cada terreno puede contener cero o muchas viviendas.

Las relaciones ER son líneas sin dirección. El diagrama de arquitectura sí usa flechas para indicar el recorrido Rutas → Vistas → Serializers → Políticas → Servicios → Modelos/BD. Los rótulos están fuera de las líneas para mantener visibles las conexiones.

## Supuestos propuestos para validar con el docente

1. Una cuenta identifica como máximo una persona; una persona puede existir sin cuenta. Los roles residen en relaciones del dominio, nunca en un rol global del JWT. Superusuario es solo soporte académico.
2. Cada terreno tiene exactamente un administrador responsable; una persona puede administrar cero o varios. El administrador de terreno tiene autoridad sobre viviendas y puntos de su terreno. `is_staff` por sí solo no da autoridad API.
3. Cada vivienda pertenece a un terreno. Código único por terreno. Tipo casa o departamento. Varias personas y varias viviendas se relacionan mediante Participacion; único `(persona, vivienda)`, con un solo tipo actual: propietario_administrador, propietario, arrendatario o conviviente. Si alguien acumula roles, prevalece propietario_administrador. No se modela historial de cambios de participación en este avance.
4. Conviviente representa explícitamente a quien vive allí sin ser propietario ni arrendatario. Puede haber varios propietarios administradores por vivienda. Solo superusuario o administrador del terreno otorgan ese rol; el propietario administrador incorpora los otros tres tipos solo a su vivienda. No se permite autoescalamiento ni asignación duplicada; duplicado devuelve 409, sin alterar tipo o autor original.
5. Personas es un directorio sensible: solo superusuario crea/modifica/elimina registros. Los demás ven su ficha y, si administran un terreno o vivienda, las personas vinculadas a ese ámbito. El administrador puede ver trabajadores. Para asignar personas nuevas el soporte debe registrarlas primero. Una persona no se vuelve visible por compartir terreno sin autoridad.
6. Los listados se filtran por ámbito; un ID existente fuera de ámbito responde 403, un ID inexistente 404. Esta distinción revela existencia de ID y se acepta para demostrar la pauta académica; revisar en producción. La asignación exige que la persona destino sea visible para el actor: soporte puede prepararla vinculándola al ámbito o el actor puede asignarse a sí mismo. No se ofrece búsqueda global de personas.
7. Solo superusuario crea/elimina terrenos o cambia su administrador; el administrador responsable puede editar nombre/dirección. Solo administrador de terreno/superusuario crea/edita/elimina viviendas y accesos. Cambiar de terreno exige autoridad en origen y destino. El propietario administrador gestiona participantes, no infraestructura.
8. Un trabajador tiene vínculo único persona/terreno y no necesita vivienda. Una autorización es explícita por persona/punto, única por pareja: vivir o trabajar allí NO concede automáticamente todos los accesos. La API valida vínculos al emitir autorizaciones y consulta la autoridad vigente al invitar y canjear.
9. Punto pertenece siempre a terreno y opcionalmente a una vivienda del mismo terreno; nulo significa compartido. No se puede mover una vivienda dejando puntos en otro terreno. UID único global, credencial no se reasigna: desactivar y emitir otra para mantener trazabilidad.
10. Intento permite persona/credencial nulas para UID desconocido, conserva identificador recibido, medio, motivo, fecha y decisión. Una autorización de apertura no prueba apertura física; Confirmacion es otro evento. Borrados de maestros referenciados se protegen (409); no se borra historia por cascada. Cuenta eliminada deja persona/autor sin cuenta. Índices por punto/fecha, persona/fecha, terreno histórico/fecha y orden fecha/ID. Desde Clase 4 el terreno se conserva en el intento, además del punto, para impedir que un traslado reescriba el alcance histórico.
11. SQLite es elección local para la evaluación, no requisito del profesor. Unicidad en BD y transacción protegen asignaciones repetidas; el canje QR se serializa mediante una escritura inicial dentro de la transacción y reintentos limitados en SQLite. Se comprobó un solo éxito con dos solicitudes simultáneas; para carga sostenida se recomienda evaluar PostgreSQL.

## Decisiones de Clase 4 (3 de diciembre de 2026)

12. `POST /api/intentos-acceso/` acepta exclusivamente `acceso`. Persona viene del JWT; fecha, medio `movil` (antes `app`), resultado y motivo se calculan en el servidor. Campos extra se rechazan con 400. Una cuenta sin persona vinculada responde 403; un acceso inexistente, 404. Esas solicitudes inválidas no crean registros sin relación válida.
13. Un punto deshabilitado o la ausencia de autorización activa producen un intento **denegado** persistido y HTTP 201. Una autorización activa para un punto activo produce **permitido**. No hay permiso implícito por vivir, trabajar o administrar un terreno, ni bypass de superusuario para abrir: se exige la autorización explícita. Su vigencia se representa con `activa`; no hay ventanas horarias en esta etapa.
14. Historial inmutable por API para todas las cuentas. Usuario común y propietario administrador ven solo sus propios intentos. Administrador de terreno ve los propios más los del terreno que administra; soporte ve todos. Primero se limita el ámbito; después se intersectan los filtros. Pedir otro ID existente sin permiso responde 403; un filtro ajeno simplemente no devuelve filas ajenas.
15. `Intento.terreno` conserva el terreno original al registrar la decisión. La migración 0002 completa los intentos previos desde el terreno actual del punto antes de exigir el campo; los traslados previos a esa instantánea no se pueden reconstruir. Mover posteriormente el punto no traslada la visibilidad de su historial a otro terreno. La autoridad de administración se consulta sobre el terreno conservado.
16. Filtros: persona, acceso, terreno (adicional), resultado, fecha_desde y fecha_hasta. Fechas ISO 8601 con hora o YYYY-MM-DD; fecha final sin hora abarca todo el día local. Rango invertido/valor inválido: 400. Orden fijo `-fecha, -id`; paginación de diez filas en todas las colecciones de la integración final; ordering configurable con desempate ID.
17. Semilla base reproducible: 100 personas, 100 terrenos, 100 viviendas y 100 puntos en una BD vacía. Identificadores/nombres/códigos estables; no borra registros ni restablece contraseñas. La BD con trabajo previo puede tener más. No se insertan intentos fingidos: las dos páginas de demostración se generan enviando peticiones reales con la colección.

## Decisiones de integración final (10 de diciembre de 2026)

18. Credencial UID es única global y activa/bloqueada. El lector simulado se autentica mediante secreto con hash y está vinculado a un punto; un JWT de residente no suplanta un lector. No se modela MAC: no hay equipo físico ni MAC en esta entrega.
19. Invitacion identifica por separado solicitante e invitado sin cuenta. Conserva terreno y acceso originales. Nonce aleatorio único más firma Django forman el código; mantener el secreto del servidor estable. Estado vencida se calcula al consultar el reloj, no requiere tarea programada. No hay consulta pública de metadatos por ID.
20. Propietario administrador invita solo a puertas de sus viviendas o compartidas de ese terreno y requiere autorización activa. Administrador del terreno gestiona su ámbito. Residente normal, trabajador y Operador no invitan. Se vuelve a comprobar autoridad del emisor al canjear.
21. Duración predeterminada 30 minutos por terreno, rango 1-1440. Modificación del predeterminado solo para nuevas invitaciones. Ajuste individual conserva emisión/código; nunca reactiva vencidas, utilizadas o revocadas. CambioDuracion conserva actor, fecha, terreno, invitación opcional y valores anterior/nuevo.
22. Uso único: bloquear por escritura la invitación, comprobar y consumir junto con Intento en una transacción. Puerta incorrecta y descarga de imagen no consumen. Reintentos limitados para bloqueos SQLite. Se prueban también rollback si falla guardar el intento y dos solicitudes concurrentes.
23. Intento QR guarda invitación, solicitante y nombre invitado como instantánea; el identificador recibido guarda SHA-256 y nunca el QR completo. Desconocido deja persona nula. El rechazo público entrega solo ID del intento, resultado y motivo. Historial autorizado incluye invitaciones propias sin conceder el terreno completo.
24. Dispositivo sin MAC tiene nombre, punto, clave_hash y activo. Confirmacion queda para integración física futura y no tiene endpoint de escritura. Operador usa Group de Django más Trabajo de ámbito; no es un rol global de administrador.
25. Migración 0003 transforma medios históricos app a movil y rfid a uid, conservando las filas. El esquema físico se genera de los modelos y de SQLite en docs/final. Los validadores de nombres y duración son de aplicación; no se presentan como restricciones SQL adicionales.

## Alcance actual y futuro

Actual: CRUD, asignaciones, JWT, UID por lector simulado, móvil con cercanía simulada, QR temporal de uso único, duración/auditoría, autorizaciones, dispositivos, historial y paginación global. Se implementa despliegue de demostración AWS con secretos externos.

Futuro: lector RFID real, geolocalización verificada, confirmación física, aplicación móvil, carga sostenida y operación de producción. Una decisión permitida nunca prueba apertura ni cercanía física.
