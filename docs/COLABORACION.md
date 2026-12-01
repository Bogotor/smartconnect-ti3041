# Colaboración y entrega académica

## Procedencia del proyecto

La implementación inicial se preparó con asistencia de Codex y se incorpora a GitHub mediante la cuenta autorizada `Bogotor`. Los commits de incorporación se realizan ahora; no reconstruyen ni simulan un historial de trabajo anterior, ni contribuciones de un segundo integrante. La identidad Git configurada es Claudio, con correo noreply de Bogotor.

Una revisión técnica automatizada no equivale a la revisión del compañero. No se registran aprobaciones de otra persona ni una defensa que no haya ocurrido.

## Flujo para tareas siguientes

1. Cada integrante trabaja desde su propia cuenta y con su identidad Git real.
2. Crear una rama por tarea, por ejemplo `feat/filtro-viviendas` o `docs/defensa`.
3. Hacer un cambio real, ejecutar las pruebas y crear su commit con una descripción concreta.
4. Subir la rama y abrir un pull request hacia `main`.
5. El otro integrante revisa los cambios y deja observaciones reales. Corregir lo necesario y volver a comprobar las pruebas antes de integrar.
6. Cada integrante prepara una explicación de su aporte, una regla del dominio y una operación demostrada.

## Evidencias pendientes que requieren al equipo

- Integrantes reales y cuenta GitHub del compañero.
- Acceso del docente al repositorio privado: confirmar su usuario y agregarlo desde Settings > Collaborators. No se enviaron invitaciones a personas no identificadas.
- Revisión real del compañero: nombre, fecha, PR y observaciones.
- Ejecución dentro de Apidog con informe/capturas reales; los registros HTTP incluidos no se presentan como capturas de Apidog.
- Defensa oral y observaciones del docente.

La URL, los commits y el PR reales se entregan por sus enlaces de GitHub. Para identificar exactamente la versión local después de actualizarla:

```bash
git switch main
git pull --ff-only
git rev-parse HEAD
```

El hash de un commit no puede escribirse dentro de ese mismo commit sin cambiarlo. El hash de la versión final se comunica con el enlace permanente de GitHub y el registro de entrega posterior.
