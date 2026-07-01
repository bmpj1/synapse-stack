# Synapse Stack — Hermes + Obsidian + Superpowers + Professor Synapse

Stack autoalojado, gratis, que combina:
- **Hermes Agent** (núcleo de ejecución, memoria, skills, cron, gateway)
- **Obsidian vault** (memoria persistente en Markdown, montada como MCP filesystem)
- **Superpowers Core** (metodología de disciplina: brainstorm → plan → ejecutar → verificar)
- **Professor Synapse** (tu capa de roles y personalidad, activada con `/professor`)
- **NVIDIA NIM** como proveedor de modelo (gratis, sin tarjeta, endpoint compatible con OpenAI)

## Requisitos previos

- Docker y Docker Compose instalados
- Una cuenta gratuita en https://build.nvidia.com (sin tarjeta de crédito)

## Instalación — paso a paso

### 1. Consigue tu API key de NVIDIA NIM

1. Ve a https://build.nvidia.com y regístrate gratis.
2. Abre cualquier modelo del catálogo → botón "Get API Key".
3. Copia la clave (empieza con `nvapi-...`).

### 2. Configura tus variables de entorno

```bash
cp .env.example .env
```
Edita `.env` y coloca tu `NVIDIA_API_KEY`, y cambia `DASHBOARD_USER` / `DASHBOARD_PASS`
por credenciales propias (no dejes los valores de ejemplo).

### 3. Levanta el stack

```bash
docker compose up -d
docker logs -f hermes
```
Espera a que el log confirme que el gateway está corriendo. Ctrl+C para dejar de seguir
los logs (el contenedor sigue corriendo en segundo plano).

### 4. Verifica la instalación

```bash
docker exec -it hermes hermes doctor
```

### 5. Elige tu modelo NIM

El `config.yaml` ya trae `meta/llama-3.3-70b-instruct` como modelo por defecto. Para
cambiarlo:
```bash
docker exec -it hermes hermes model
```
Requisito: el modelo debe soportar un contexto mínimo de 64.000 tokens.

### 6. Primera conversación

```bash
docker exec -it hermes hermes
```
Pruebas sugeridas:
```
Lee mi vault de Obsidian y dime qué carpetas ves.
/professor ayúdame a planear mi primer proyecto
```

### 7. Dashboard web (opcional)

Una vez levantado, el dashboard queda disponible en `http://localhost:8642` (o el host
donde corras Docker), protegido con las credenciales que pusiste en `.env`.

## Estructura del proyecto

```
synapse-stack/
├── docker-compose.yml       # Orquestación de Hermes + dashboard
├── .env.example              # Plantilla de variables de entorno (copiar a .env)
├── .gitignore                 # Evita subir secretos y datos persistentes
├── hermes-data/
│   ├── config.yaml            # Proveedor NIM + MCP del vault + terminal sandbox
│   └── skills/
│       ├── professor-synapse/SKILL.md   # Tu prompt de roles, en formato skill
│       └── superpowers-core/SKILL.md    # Metodología de disciplina
└── obsidian-vault/
    ├── SCHEMA.md               # Convenciones del vault (leer primero)
    ├── Brain/                  # Hechos durables sobre ti y tus proyectos
    ├── Projects/               # Una nota por proyecto activo
    ├── Decisions/              # Decisiones tomadas y su razonamiento
    ├── People/                 # Notas sobre personas relevantes
    ├── Concepts/               # Conocimiento reutilizable
    └── Daily/log.md            # Registro cronológico de acciones del agente
```

## Cómo abrir el vault en Obsidian (la app)

1. Descarga Obsidian gratis desde https://obsidian.md
2. "Open folder as vault" → selecciona la carpeta `obsidian-vault/` de este proyecto.
3. Verás en tiempo real lo que el agente va escribiendo ahí, con enlaces y grafo.

## Siguientes pasos opcionales (no incluidos, todos gratis)

- **Superpowers completo**: si vas a usar Claude Code, Cursor o Codex además de Hermes,
  instala el proyecto original con los 14 skills completos:
  `github.com/obra/superpowers`
- **Composio**: para conectar 1.000+ apps (Gmail, GitHub, Notion, etc.) vía un solo MCP
  endpoint, con tier gratuito: `composio.dev`
- **Canales de mensajería**: Hermes soporta Telegram, Discord, Slack, WhatsApp, Signal
  y más — configúralos con `docker exec -it hermes hermes gateway setup`

## Notas de seguridad

- El `.env` con tus claves reales NUNCA debe subirse a git (ya está en `.gitignore`).
- El dashboard requiere autenticación obligatoria — no lo expongas a internet sin TLS
  y sin cambiar las credenciales por defecto.
- El terminal backend está configurado en modo `docker` (sandbox) por defecto, incluso
  en uso local, para aislar los comandos que ejecute el agente.
