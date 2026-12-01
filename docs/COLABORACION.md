# Modalidad individual y entrega académica

## Procedencia del proyecto

El usuario confirmó que trabaja solo. La cuenta responsable es `Bogotor`; no hay un segundo integrante ni se presenta una revisión de pareja.

La implementación inicial se preparó con asistencia de Codex y se incorpora a GitHub mediante autorización del titular de `Bogotor`. Los commits de incorporación se realizan ahora; no reconstruyen ni simulan un historial de trabajo anterior. La identidad Git configurada es Claudio, con correo noreply de Bogotor.

Las pruebas automáticas y la revisión técnica del código no sustituyen la explicación personal ni la defensa académica. No se registran aprobaciones de otras personas ni una defensa que no haya ocurrido.

## Flujo de trabajo individual

1. Crear una rama por tarea, por ejemplo `feat/filtro-viviendas` o `docs/defensa`.
2. Hacer un cambio real, ejecutar las pruebas y crear un commit con descripción concreta.
3. Subir la rama y abrir un pull request hacia `main` para mantener el cambio y sus comprobaciones revisables.
4. Revisar los resultados de GitHub Actions y el código antes de integrar. Una integración propia no se presenta como revisión de un compañero.
5. Preparar una explicación personal de las decisiones y de las operaciones demostradas, reconociendo la asistencia utilizada.

## Evidencias y acceso pendientes

- Ejecutar dentro de Apidog y guardar informe/capturas reales; los registros HTTP incluidos no se presentan como capturas de Apidog.
- Preparar la defensa individual y registrar observaciones del docente.
- El usuario indicó expresamente que todavía no se agregue al docente al repositorio privado. No se enviaron invitaciones. El acceso se resolverá cuando lo indique y proporcione la cuenta correspondiente.

Repositorio: https://github.com/Bogotor/smartconnect-ti3041 (privado).
Pull request de incorporación: https://github.com/Bogotor/smartconnect-ti3041/pull/1.
La versión revisada y los resultados se identifican mediante sus enlaces reales de GitHub.

Para obtener el hash exacto de la versión local después de actualizarla:

```bash
git switch main
git pull --ff-only
git rev-parse HEAD
```

El hash de un commit no puede escribirse dentro de ese mismo commit sin cambiarlo. El hash de entrega se comunica mediante su enlace permanente de GitHub.
