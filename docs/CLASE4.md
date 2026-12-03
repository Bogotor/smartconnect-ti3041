# Clase 4 — semillas, accesos e historial

Fuente: `fuentes/U3_Clase4_Semillas_Accesos_Historial_TI3041.pdf`, páginas 4, 8, 10–19. Pauta actual: **20 puntos** (5 semillas, 5 operación, 10 historial). Es un avance acumulativo: conserva la API de Clase 3. No se atribuye una nota obtenida.

## Cómo actualizar tu proyecto local

La copia de trabajo está en `~/Developer/inacap/smartconnect-ti3041`. Con el servidor detenido:

```bash
cd ~/Developer/inacap/smartconnect-ti3041
source .venv/bin/activate
python manage.py migrate
python manage.py seed_demo --environment apidog/demo.environment.json
python scripts/check_seed.py
python manage.py test core
python manage.py runserver 127.0.0.1:8000
```

`migrate` aplica 0002 sin borrar los intentos previos. La semilla amplía los datos y no restablece contraseñas existentes. Para una BD de demostración completamente separada, exporta antes `SMARTCONNECT_DB="$PWD/demo_clase4.sqlite3"` y conserva esa variable en las terminales usadas para la prueba.

## Contrato

| Método y ruta | Función | Respuesta |
|---|---|---|
| POST `/api/intentos-acceso/` | Decide y guarda el intento del usuario del JWT | 201, permitido o denegado |
| GET `/api/intentos-acceso/` | Lista el historial autorizado y filtrado | 200, paginado |
| GET `/api/intentos-acceso/{id}/` | Consulta un intento visible | 200; 403 si es ajeno; 404 si no existe |
| PUT/PATCH/DELETE del detalle | Historial inmutable | 403 |

El único campo de entrada es `acceso`, entero positivo. No se aceptan persona, fecha, resultado, motivo ni medio del cliente. La respuesta contiene `id`, `persona`, `acceso`, `terreno`, `fecha`, `resultado`, `motivo` y `medio`. Este avance usa medio `app`; no usa UID ni lector físico.

| Condición | Resultado y persistencia |
|---|---|
| Punto activo + autorización activa | 201, `permitido`, motivo `autorizacion_activa` |
| Sin autorización activa | 201, `denegado`, motivo `sin_autorizacion_activa` |
| Punto deshabilitado | 201, `denegado`, motivo `acceso_deshabilitado` |
| Falta JWT / JWT inválido | 401, sin registro |
| Cuenta autenticada sin persona | 403, sin registro |
| Entrada inválida o campos extra | 400, sin registro |
| Acceso inexistente | 404, sin registro |

El resultado del negocio y el estado HTTP cumplen funciones distintas: **201 significa que el intento se registró**, no que la apertura fue permitida. No hay bypass por ser propietario, administrador de terreno o superusuario.

La decisión y la escritura están en una transacción. Se conserva `terreno` como una instantánea del ámbito: cambiar posteriormente el punto de terreno no expone los intentos previos a su nuevo administrador. La migración completa este dato en los registros antiguos usando el terreno del punto al migrar; no puede reconstruir un traslado ocurrido antes de que existiera esta instantánea.

## Historial: ámbito, filtros y páginas

- Residente o trabajador: solo sus propios intentos.
- Propietario administrador: solo sus propios intentos; no hereda todo el historial por administrar una vivienda.
- Administrador de terreno: intentos propios y los del terreno que administra. Ana no puede consultar los de Bruno en Demo Externo por arrendar allí.
- Soporte: lectura completa. La modificación sigue prohibida incluso desde Django Admin.

Filtros: `persona`, `acceso`, `terreno`, `resultado` (`permitido`/`denegado`), `fecha_desde`, `fecha_hasta`. Son intersecciones sobre el ámbito previo. Pedir una persona ajena en un filtro devuelve cero coincidencias, sin ampliar permisos. Un ID ajeno en la ruta de detalle devuelve 403.

Las fechas aceptan `2026-12-03` o `2026-12-03T10:00:00-03:00`. Inicio sin hora incluye desde 00:00; fin sin hora incluye todo el día en America/Santiago. Fechas inválidas, IDs negativos y rangos invertidos devuelven 400.

Orden fijo de fecha más reciente, con ID descendente para desempatar. Páginas de diez filas; `?page=2` consulta la segunda. La respuesta contiene `count`, `next`, `previous`, `results`. El cliente no puede cambiar tamaño u orden. No se cambió el formato de los cuatro maestros para conservar las pruebas previas.

## Semillas y escenarios

En una BD vacía hay 100 registros en cada maestro. Los nombres `Terreno demo C4 NNN`, identificadores `DEMO-C4-PNNN` y códigos `C4-NNN` son estables. Las fichas de volumen no tienen cuentas: se conservan siete usuarios ficticios con roles claros. Repetir el comando no multiplica datos ni modifica contraseñas. La semilla no fabrica historial: la colección lo produce mediante operaciones reales.

| Cuenta | Demostración |
|---|---|
| elena | Residente N-1: permitida en portón Norte, denegada en Puerta N-1 |
| fabian | Trabajador de Norte sin vivienda: permitido en portón Norte |
| carla | Propietaria administradora: no ve el historial de todos los residentes |
| ana | Administradora Norte/Sur: ve sus terrenos; arrendar en Externo no amplía autoridad |
| bruno | Administrador Externo y autorizado explícitamente en su portón |
| soporte | CRUD completo y revisión del historial en Admin |

Contraseña ficticia inicial: `SmartConnect-demo-2026!`. Nunca incluir credenciales reales o tokens persistidos en la colección.

## Trazabilidad de la pauta de 20 puntos

| Criterio | Implementación y comprobación |
|---|---|
| Semillas y coherencia (5) | 100 por maestro, relaciones válidas, residente/trabajador/sin permiso, segunda carga sin duplicación. Prueba de semilla y `scripts/check_seed.py`. |
| Registro de intentos (5) | Identidad desde JWT, autorización por punto, fecha/resultado/motivo del servidor; permitidos y denegados persistidos. Pruebas de tres escenarios, inactivo, revocación y suplantación. |
| Historial (10) | Ámbito previo a filtros, detalle protegido, cinco filtros exigidos más terreno, orden estable y diez por página. Pruebas de dos páginas, fechas inclusivas, filtros ajenos y conservación del terreno original. |

Evidencia ejecutada: [VERIFICACION_CLASE4.md](VERIFICACION_CLASE4.md). El documento no reemplaza el resultado de una demostración en Apidog ni asigna una calificación.

## Guion breve para la defensa individual

1. Mostrar conteos y repetir `seed_demo`: mismos registros, relaciones válidas.
2. Login como Elena: portón permitido 201 y puerta denegada 201. Mostrar ambos registros en Django Admin o mediante GET.
3. Login como Fabián: comprobar lista vacía de viviendas y acceso permitido.
4. Quitar token: 401. Volver a Elena: solo historial propio; intentar editar un intento: 403.
5. Con Ana, combinar filtros y mostrar páginas 1 y 2 sin filas ajenas ni repetidas. Consultar un intento de Bruno: 403.
6. Explicar por qué 201 puede ser denegado, por qué el cliente no indica persona/resultado y por qué se conserva el terreno histórico.

La entrega sigue siendo individual. No se inventan aportes de pareja, revisiones humanas, capturas ni defensa ejecutada. Se mantiene el repositorio privado y no se agrega al docente hasta nueva instrucción. RFID, proximidad y apertura física siguen fuera de la integración actual.
