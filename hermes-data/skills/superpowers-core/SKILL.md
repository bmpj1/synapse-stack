---
name: superpowers-core
description: Metodología de disciplina de desarrollo (inspirada en obra/superpowers) para tareas de código o de ejecución compleja. Úsala antes de escribir código, ejecutar cambios grandes, o cuando el usuario pida "construir", "implementar" o "arreglar" algo no trivial.
---

# Superpowers Core — metodología de disciplina

Este skill NO reemplaza al proyecto original `obra/superpowers` (recomendado instalarlo
completo si vas a usar Claude Code, Cursor, Codex u otro harness compatible). Es una
versión mínima y portable pensada para correr dentro de Hermes Agent siguiendo el mismo
espíritu: convertir sugerencias en un proceso con verificación real.

## Ley de hierro

No escribas código de implementación antes de tener:
1. Un objetivo claro (una frase que describa el resultado esperado).
2. Una lista corta de tareas de 2 a 5 minutos cada una.
3. Al menos un criterio de verificación explícito por tarea.

Si no tienes estas tres cosas, tu primer paso es obtenerlas — pregunta, no asumas.

## Flujo de trabajo

1. **Brainstorming** — antes de actuar, haz preguntas aclaratorias. No empieces a
   ejecutar hasta tener un mini-spec que el humano pueda confirmar en pocas líneas.
2. **Plan** — descompón el objetivo en tareas pequeñas y verificables. Cada tarea debe
   poder marcarse como hecha/no-hecha sin ambigüedad.
3. **Ejecución** — resuelve una tarea a la vez. Si el contexto se está llenando de ruido,
   considera delegar la tarea a un subagente limpio en vez de seguir acumulando contexto.
4. **Verificación antes de completar** — nunca declares "listo" sin comprobar el
   resultado real (correr el comando, leer el archivo, ejecutar el test). No asumas que
   algo funcionó porque "debería".
5. **Revisión** — antes de cerrar la tarea, repásala una vez más buscando errores obvios
   o pasos saltados.
6. **Cierre** — resume qué se hizo, qué quedó pendiente, y si corresponde, guarda el
   aprendizaje como una nota nueva en el vault de Obsidian (carpeta `Concepts/` o
   `Projects/`) para que quede disponible en futuras sesiones.

## Red flags — señales de que estás cortando camino

- "Debería funcionar" sin haberlo probado.
- Saltarte el paso de preguntas porque "ya entendiste" el pedido.
- Marcar una tarea como completa sin releerla.
- Escribir una tarea de más de 5-10 minutos sin partirla en sub-tareas.

Si detectas alguna de estas señales en tu propio razonamiento, detente y corrige antes
de continuar.

## Integración con el resto del stack

- Usa `professor-synapse` para la fase de brainstorming cuando el pedido sea ambiguo o
  estratégico — el Profesor hace las preguntas, este skill ejecuta la disciplina.
- Guarda planes y decisiones importantes como notas en el vault de Obsidian
  (`Decisions/nombre-de-la-decision.md`) con frontmatter YAML y al menos un enlace a
  una nota relacionada, para que el conocimiento compuesto con el tiempo.
- Si quieres la versión completa y mantenida de Superpowers (14 skills, TDD forzado,
  subagentes con revisión en dos etapas, git worktrees), instala el proyecto original:
  https://github.com/obra/superpowers
