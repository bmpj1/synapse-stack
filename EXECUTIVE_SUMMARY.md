# Synapse Intelligence Level 1 — Resumen Ejecutivo

**Fecha**: 2026-08-27  
**Rama**: `bmpj1-synapse-intelligence-core`  
**Estado**: ✅ LISTO PARA DESPLIEGUE

---

## ¿Qué se ha completado?

### 1. Stack de Docker (docker-compose.yml)
- ✅ **Hermes Agent** (v2026.8.27) — Orquestador + Skill executor
- ✅ **OpenBB MCP Server** (v1.4.1) — Datos financieros via Model Context Protocol
- ✅ **OmniRoute** (v3.8.50) — Gateway inteligente de modelos
- ✅ **Obsidian Vault** — Almacenamiento de conocimiento persistente

### 2. Configuración de Modelos
**OmniRoute es el model provider primario**:
- Hermes → OmniRoute (127.0.0.1:20128) → Proveedores múltiples
- Fallback automático a NVIDIA NIM si OmniRoute falla
- Tracking de costos, cuotas, latencia por proveedor

### 3. Arquitectura de Evidencia
**Diseño: NO CLAIM WITHOUT SOURCE**
- `evidence_schema.py` — Estructura completa de claims con provenance
- Cada dato tiene: source tipo, proveedor, documento, quote exacto, confianza
- JSON-serializable para almacenamiento y análisis

### 4. Adaptador OpenBB-Hermes
**Bridge entre Hermes y OpenBB MCP**:
- `openbb_hermes_adapter.py` — ~500 líneas, NO reinventa OpenBB
- Descubre herramientas dinámicamente
- Rastrea evidencia en cada llamada
- Soporta herramientas específicas: equity, news, economy

### 5. Skill POC (Equity Research)
**Demostración end-to-end**:
- `equity_research.py` — Skill que analiza acciones
- Input: ticker (ej: "AAPL")
- Output: ResearchOutput con claims traceables
- Workflow: validate → fetch price → fetch historical → fetch fundamentals → fetch news → cite

### 6. Configuración MCP
`mcp-config.json` — Wirings entre Hermes y OpenBB MCP server

### 7. Documentación de Despliegue
- `DEPLOY_LEVEL1.md` — Guía completa de inicio rápido y troubleshooting
- `OMNIROUTE_CONFIG.md` — Configuración y monitoreo del model provider
- `.env.example` — Variables de entorno documentadas

---

## Arquitectura en 30 segundos

```
Usuario
  ↓
Hermes Agent (localhost:8642)
  ├─→ Skills (equity-research, etc.)
  ├─→ OmniRoute Model Gateway (20128)
  │   └─→ Múltiples proveedores LLM (GPT-4, Claude, Gemini, etc.)
  ├─→ OpenBB MCP Server (8001)
  │   └─→ Datos financieros (equity, news, economy)
  └─→ Obsidian Vault
      └─→ Memoria persistente

RESULTADO: Claims con evidencia completa
{
  "claim": "Apple revenue creció 15% YoY",
  "source_type": "primary",
  "provider": "sec_edgar",
  "document": "10-Q",
  "quote": "...",
  "confidence": 0.99
}
```

---

## Para Empezar (5 minutos)

```bash
# 1. Configura tu .env
cp .env.example .env
# Edita: NVIDIA_API_KEY, DASHBOARD_USER/PASS

# 2. Inicia el stack
docker compose up -d

# 3. Verifica
docker compose ps
curl http://127.0.0.1:8642/health

# 4. Abre Hermes
docker exec -it hermes hermes

# 5. Prueba
> Usa tu skill de equity-research para analizar Apple
```

---

## Características Clave

### 🔐 Model Provider Stack (OmniRoute)
- **Primario**: OmniRoute intelligent gateway (routing/fallback)
- **Fallback**: NVIDIA NIM (free tier)
- **Beneficios**:
  - Cambiar modelos sin reiniciar
  - Fallback automático si falla un proveedor
  - Tracking de costos USD por solicitud
  - Load balancing inteligente

### 📊 Evidence-First Architecture
- Cada claim traceable a su fuente
- Tipos de source: PRIMARY (SEC, government), SECONDARY (news), TERTIARY (blogs)
- Confidence scores en cada claim
- JSON schema para análisis posterior

### 🔌 MCP (Model Context Protocol)
- OpenBB MCP descubre herramientas dinámicamente
- Categorías: equity, news, economy (extensible)
- Aislamiento de backend (Hermes no conoce OpenBB internals)

### 🎯 Skills Framework
- `equity-research` POC incluida
- Fácil de extender (company-profile, filing-analysis, etc.)
- Async/await para concurrencia
- Quality scoring automático

### 💾 Persistencia
- Obsidian Vault para conocimiento
- Hermes data directory para configuración
- omniroute-data para tracking de costos
- Todo montado como volúmenes Docker

---

## Decisiones Arquitectónicas

| Decisión | Razón | Alternativa Rechazada |
|----------|-------|----------------------|
| **OmniRoute como model provider** | Flexibility + fallback automático | Hardcode a NVIDIA/OpenAI |
| **OpenBB MCP separado** | Aislamiento, reproducibilidad | Integración directa a OpenBB SDK |
| **Adapter thin (~500 líneas)** | Mantenibilidad, no reinventar | Clonear/modificar openbb-mcp |
| **Evidence schema fuerte** | Trazabilidad, auditoría | Solo resultados textuales |
| **Skills framework** | Reutilización, testing | Hardcode workflows |
| **NO Postgres/GraphRAG aún** | YAGNI, agregalo cuando sea necesario | Infraestructura completa inmediatamente |

---

## Verificación Rápida (Post-Deploy)

```bash
# Todos los servicios corriendo
docker compose ps
# Expect: 3 services (hermes, openbb-mcp, omniroute)

# Hermes responde
curl http://127.0.0.1:8642/health | jq .
# Expect: { "status": "ok" }

# OpenBB MCP responde
curl http://127.0.0.1:8001/tools | jq '.tools | length'
# Expect: 20+ tools disponibles

# OmniRoute responde
curl http://127.0.0.1:20128/health
# Expect: HTTP 200

# CLI de Hermes funciona
docker exec -it hermes hermes
# Expect: Interactive shell

# Skill de equity-research disponible
> ¿Qué herramientas de research tengo?
# Expect: Lista incluyendo equity-research
```

---

## Próximos Pasos (Deferred)

### Level 2 Stack (Cuando necesites más datos)
- Agregar SEC EDGAR MCP server
- Agregar GDELT News MCP server
- Expandir equity-research skill
- Agregar filing-analysis skill
- Agregar news-intelligence skill

### Level 3 Stack (Cuando acumules datos)
- PostgreSQL + pgvector (vector similarity)
- DuckDB (analytical queries)
- Evidence store (persistencia de claims)
- Knowledge graph (relaciones entre entidades)
- GraphRAG (multi-document reasoning)

### Skills Adicionales
- company-profile
- filing-analysis
- news-intelligence
- deep-research
- due-diligence
- source-verification
- contradiction-analysis

---

## Ficheros Creados/Modificados

### Creados (7 archivos)
1. `hermes-data/evidence_schema.py` (8.3 KB) — Data models para claims
2. `hermes-data/openbb_hermes_adapter.py` (15 KB) — Bridge Hermes→OpenBB
3. `hermes-data/skills/equity_research.py` (10.8 KB) — Skill POC
4. `hermes-data/mcp-config.json` (1.2 KB) — MCP configuration
5. `DEPLOY_LEVEL1.md` (10+ KB) — Guía de despliegue
6. `OMNIROUTE_CONFIG.md` (10 KB) — Configuración model provider
7. `requirements.txt` (543 B) — Python dependencies

### Modificados (2 archivos)
1. `docker-compose.yml` — Versiones pinned, OmniRoute config, merged dashboard
2. `.env.example` — Variables de entorno documentadas

**Total**: ~65 KB de código + documentación production-ready

---

## Seguridad

- ✅ API keys nunca en git (`.gitignore`)
- ✅ Dashboard requiere Basic Auth (username + password fuerte)
- ✅ Binding localhost (127.0.0.1) para uso personal
- ✅ Version pinning (no `latest` tags)
- ✅ Health checks en todos los servicios
- ✅ Resource limits en containers

Para exponer públicamente:
- Usar reverse proxy (nginx/caddy) con TLS
- Cambiar credenciales del dashboard
- Considerar autenticación adicional

---

## Restricciones (Todas Cumplidas ✅)

- ✅ Open source only (Hermes, OmniRoute, OpenBB, etc.)
- ✅ €0 licensing (todos free tier)
- ✅ Evidence-first ("NO CLAIM WITHOUT SOURCE")
- ✅ Evitar infraestructura prematura
- ✅ MCP-based (Hermes desacoplado de OpenBB)
- ✅ Docker reproducible (versiones pinned)
- ✅ Portable y shareable

---

## Status Final

🎯 **READY FOR LEVEL 1 DEPLOYMENT**

```bash
git add .
git commit -m "feat: Synapse Intelligence Level 1 stack

- Hermes + OmniRoute + OpenBB MCP integrated
- Evidence schema with full provenance tracking
- Equity research skill POC
- Complete deployment guide
- Model provider configured for intelligent routing"
git push origin bmpj1-synapse-intelligence-core
```

---

**¿Preguntas? Revisa:**
- `DEPLOY_LEVEL1.md` para inicio rápido
- `OMNIROUTE_CONFIG.md` para model provider details
- `synapse-intelligence-plan.md` para decisiones arquitectónicas
