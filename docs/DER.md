# SmartConnect — DER v2 y decisiones

Diseño elaborado antes de implementar. Fuente: los cinco PDF originales en `docs/fuentes/`. Modelo físico completo del contexto; la API de esta entrega expone los cuatro maestros, asignaciones e intentos/historial. Las tablas de integración quedan preparadas, sin afirmar que exista lectura RFID o apertura real.

```mermaid
erDiagram
    CUENTA o|--o| PERSONA : identifica
    PERSONA ||--o{ TERRENO : administra
    TERRENO ||--o{ VIVIENDA : contiene
    PERSONA ||--o{ PARTICIPACION : participa
    VIVIENDA ||--o{ PARTICIPACION : vincula
    CUENTA o|--o{ PARTICIPACION : asignada_por
    PERSONA ||--o{ TRABAJO : trabaja
    TERRENO ||--o{ TRABAJO : emplea
    TERRENO ||--o{ PUNTO_ACCESO : dispone
    VIVIENDA o|--o{ PUNTO_ACCESO : acceso_privado
    PERSONA ||--o{ CREDENCIAL : titular
    PERSONA ||--o{ AUTORIZACION : recibe
    PUNTO_ACCESO ||--o{ AUTORIZACION : habilita
    PERSONA o|--o{ INTENTO : identificada
    CREDENCIAL o|--o{ INTENTO : utilizada
    PUNTO_ACCESO ||--o{ INTENTO : registra
    TERRENO ||--o{ INTENTO : conserva_ambito_original
    INTENTO ||--o{ CONFIRMACION : dispositivo_reporta
    CUENTA {
        bigint id PK
        string username UK
        string password_hash
        bool is_superuser
        bool is_staff
    }
    PERSONA {
        bigint id PK
        string identificador UK
        string nombre
        string email
        bigint usuario_id FK,UK
    }
    TERRENO {
        bigint id PK
        string nombre
        string direccion
        bigint administrador_id FK
    }
    VIVIENDA {
        bigint id PK
        bigint terreno_id FK
        string codigo
        enum tipo
    }
    PARTICIPACION {
        bigint id PK
        bigint persona_id FK
        bigint vivienda_id FK
        enum tipo
        bigint asignada_por_id FK
        datetime creada
    }
    TRABAJO {
        bigint id PK
        bigint persona_id FK
        bigint terreno_id FK
        string funcion
        bool activo
    }
    PUNTO_ACCESO {
        bigint id PK
        bigint terreno_id FK
        bigint vivienda_id FK
        string nombre
        bool activo
    }
    CREDENCIAL {
        bigint id PK
        string uid UK
        bigint persona_id FK
        bool activa
    }
    AUTORIZACION {
        bigint id PK
        bigint persona_id FK
        bigint punto_id FK
        bool activa
    }
    INTENTO {
        bigint id PK
        bigint persona_id FK
        bigint credencial_id FK
        bigint terreno_id FK
        bigint punto_id FK
        string identificador_recibido
        enum medio
        enum resultado
        string motivo
        datetime fecha
    }
    CONFIRMACION {
        bigint id PK
        bigint intento_id FK
        bool abierto
        datetime fecha
        string detalle
    }
```

## Supuestos propuestos para validar con el docente

1. Una cuenta identifica como máximo una persona; una persona puede existir sin cuenta. Los roles residen en relaciones del dominio, nunca en un rol global del JWT. Superusuario es solo soporte académico.
2. Cada terreno tiene exactamente un administrador responsable; una persona puede administrar cero o varios. El administrador de terreno tiene autoridad sobre viviendas y puntos de su terreno. `is_staff` por sí solo no da autoridad API.
3. Cada vivienda pertenece a un terreno. Código único por terreno. Tipo casa o departamento. Varias personas y varias viviendas se relacionan mediante Participacion; único `(persona, vivienda)`, con un solo tipo actual: propietario_administrador, propietario, arrendatario o conviviente. Si alguien acumula roles, prevalece propietario_administrador. No se modela historial de cambios de participación en este avance.
4. Conviviente representa explícitamente a quien vive allí sin ser propietario ni arrendatario. Puede haber varios propietarios administradores por vivienda. Solo superusuario o administrador del terreno otorgan ese rol; el propietario administrador incorpora los otros tres tipos solo a su vivienda. No se permite autoescalamiento ni asignación duplicada; duplicado devuelve 409, sin alterar tipo o autor original.
5. Personas es un directorio sensible: solo superusuario crea/modifica/elimina registros. Los demás ven su ficha y, si administran un terreno o vivienda, las personas vinculadas a ese ámbito. El administrador puede ver trabajadores. Para asignar personas nuevas el soporte debe registrarlas primero. Una persona no se vuelve visible por compartir terreno sin autoridad.
6. Los listados se filtran por ámbito; un ID existente fuera de ámbito responde 403, un ID inexistente 404. Esta distinción revela existencia de ID y se acepta para demostrar la pauta académica; revisar en producción. La asignación exige que la persona destino sea visible para el actor: soporte puede prepararla vinculándola al ámbito o el actor puede asignarse a sí mismo. No se ofrece búsqueda global de personas.
7. Solo superusuario crea/elimina terrenos o cambia su administrador; el administrador responsable puede editar nombre/dirección. Solo administrador de terreno/superusuario crea/edita/elimina viviendas y accesos. Cambiar de terreno exige autoridad en origen y destino. El propietario administrador gestiona participantes, no infraestructura.
8. Un trabajador tiene vínculo único persona/terreno y no necesita vivienda. Una autorización es explícita por persona/punto, única por pareja: vivir o trabajar allí NO concede automáticamente todos los accesos. En futura emisión se validará vínculo activo con el terreno y se revocarán autorizaciones al terminarlo.
9. Punto pertenece siempre a terreno y opcionalmente a una vivienda del mismo terreno; nulo significa compartido. No se puede mover una vivienda dejando puntos en otro terreno. UID único global, credencial no se reasigna: desactivar y emitir otra para mantener trazabilidad.
10. Intento permite persona/credencial nulas para UID desconocido, conserva identificador recibido, medio, motivo, fecha y decisión. Una autorización de apertura no prueba apertura física; Confirmacion es otro evento. Borrados de maestros referenciados se protegen (409); no se borra historia por cascada. Cuenta eliminada deja persona/autor sin cuenta. Índices por punto/fecha, persona/fecha, terreno histórico/fecha y orden fecha/ID. Desde Clase 4 el terreno se conserva en el intento, además del punto, para impedir que un traslado reescriba el alcance histórico.
11. SQLite es elección local para la evaluación, no requisito del profesor. Unicidad en BD y transacción protegen asignaciones repetidas; despliegue y concurrencia de dispositivos requieren PostgreSQL y pruebas adicionales.

## Decisiones de Clase 4 (3 de diciembre de 2026)

12. `POST /api/intentos-acceso/` acepta exclusivamente `acceso`. Persona viene del JWT; fecha, medio `app`, resultado y motivo se calculan en el servidor. Campos extra se rechazan con 400. Una cuenta sin persona vinculada responde 403; un acceso inexistente, 404. Esas solicitudes inválidas no crean registros sin relación válida.
13. Un punto deshabilitado o la ausencia de autorización activa producen un intento **denegado** persistido y HTTP 201. Una autorización activa para un punto activo produce **permitido**. No hay permiso implícito por vivir, trabajar o administrar un terreno, ni bypass de superusuario para abrir: se exige la autorización explícita. Su vigencia se representa con `activa`; no hay ventanas horarias en esta etapa.
14. Historial inmutable por API para todas las cuentas. Usuario común y propietario administrador ven solo sus propios intentos. Administrador de terreno ve los propios más los del terreno que administra; soporte ve todos. Primero se limita el ámbito; después se intersectan los filtros. Pedir otro ID existente sin permiso responde 403; un filtro ajeno simplemente no devuelve filas ajenas.
15. `Intento.terreno` conserva el terreno original al registrar la decisión. La migración 0002 completa los intentos previos desde el terreno actual del punto antes de exigir el campo; los traslados previos a esa instantánea no se pueden reconstruir. Mover posteriormente el punto no traslada la visibilidad de su historial a otro terreno. La autoridad de administración se consulta sobre el terreno conservado.
16. Filtros: persona, acceso, terreno (adicional), resultado, fecha_desde y fecha_hasta. Fechas ISO 8601 con hora o YYYY-MM-DD; fecha final sin hora abarca todo el día local. Rango invertido/valor inválido: 400. Orden fijo `-fecha, -id`; paginación de diez filas solo para historial para conservar los contratos de los maestros anteriores.
17. Semilla base reproducible: 100 personas, 100 terrenos, 100 viviendas y 100 puntos en una BD vacía. Identificadores/nombres/códigos estables; no borra registros ni restablece contraseñas. La BD con trabajo previo puede tener más. No se insertan intentos fingidos: las dos páginas de demostración se generan enviando peticiones reales con la colección.

## Alcance actual y futuro

Actual: cuatro CRUD, asignación transaccional, JWT, semillas de volumen, decisión de intento desde cuenta autenticada, historial con permisos, filtros y paginación, migración del terreno histórico, colección y pruebas automatizadas. Se conserva el contexto RFID en el modelo sin exponerlo como integración ejecutada.

Futuro: ingestión RFID y UID desconocido, proximidad simulada o real, emisión/revocación de autorizaciones por API, idempotencia del dispositivo, confirmación física, carga y despliegue. Esta decisión de software no implica que un portón se abrió ni que la persona está cerca.
