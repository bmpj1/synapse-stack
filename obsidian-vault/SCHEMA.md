---
tipo: schema
---

# SCHEMA — Convenciones del vault

## Propósito
Este vault es la memoria de largo plazo del agente Hermes. No es una carpeta de notas
sueltas: es una capa de conocimiento estructurado que el agente lee y escribe a través
del MCP filesystem.

## Arquitectura de 3 capas

- **Daily/** — entradas crudas, sin procesar: resúmenes de sesión, capturas de
  conversación, hallazgos sin depurar. Nunca se trata como fuente de verdad final.
- **Brain/, Concepts/, People/, Decisions/, Projects/** — conocimiento estructurado,
  depurado y enlazado. Esto es lo que el agente debe consultar primero.
- **(carpeta de salidas, opcional)** — documentos generados para uso externo (reportes,
  artículos). Se deriva de la wiki, nunca al revés.

## Dominios permitidos

- `Brain/` — preferencias del usuario, hechos durables sobre el proyecto.
- `Projects/` — una nota por proyecto activo.
- `Decisions/` — decisiones tomadas y su razonamiento (ADR-style).
- `People/` — notas sobre personas relevantes al trabajo.
- `Concepts/` — conocimiento general, reutilizable entre proyectos.
- `Daily/` — notas diarias / resúmenes de sesión.

## Convención de nombres de archivo

- minúsculas, separadas por guiones, sin espacios: `decision-usar-nvidia-nim.md`

## Frontmatter requerido

```yaml
---
tipo: [brain|project|decision|person|concept|daily]
tags: []
confianza: [alta|media|baja]
creado: YYYY-MM-DD
---
```

## Reglas de enlace

- Cada nota debe enlazar al menos a 2 notas relacionadas usando `[[wikilinks]]`.
- Antes de crear una nota nueva, buscar si ya existe una similar (evitar duplicados).
- Toda acción significativa del agente se registra en `Daily/log.md`.

## Niveles de confianza

- **alta** — verificado o confirmado explícitamente por el usuario.
- **media** — inferido de contexto, no confirmado.
- **baja** — hipótesis o primera impresión, sujeta a revisión.
