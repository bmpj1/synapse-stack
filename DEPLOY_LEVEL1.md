# Synapse Intelligence — Level 1 Stack Deployment Guide

This guide walks through deploying the **Level 1 stack** for Synapse Intelligence:

- **Hermes Agent** (v2026.8.27) — orchestrator & skill executor
- **OpenBB MCP Server** (v1.4.1) — financial data provider via Model Context Protocol
- **OmniRoute** (v3.8.50) — model gateway/router
- **Obsidian Vault** — persistent knowledge store

## Quick Start

### Prerequisites

- Docker & Docker Compose (v2.0+)
- Free NVIDIA NIM API key (https://build.nvidia.com)
- ~8GB available RAM
- ~2GB disk space

### 1. Clone & Configure

```bash
# Clone the repo (you're already here)
cd synapse-stack

# Copy and edit environment variables
cp .env.example .env

# Edit .env with your actual values:
# - NVIDIA_API_KEY (required for LLM model)
# - DASHBOARD_USER / DASHBOARD_PASS (strong credentials)
# - OPENBB_API_KEY (optional; leave blank for public data only)
```

### 2. Launch the Stack

```bash
# Bring up all services
docker compose up -d

# Watch the logs (Ctrl+C to stop watching, services stay running)
docker logs -f hermes
```

Expected output:
```
hermes-agent v2026.8.27 starting...
Gateway running on 127.0.0.1:8642
Dashboard running on 127.0.0.1:9119
```

### 3. Verify Health

```bash
# Check all services are running
docker compose ps

# Health check individual services
curl -s http://127.0.0.1:8642/health | jq .
curl -s http://127.0.0.1:8001/tools | jq .
curl -s http://127.0.0.1:20128/health | jq .

# Full diagnostic
docker exec -it hermes hermes doctor
```

### 4. Test Connectivity: Hermes → OpenBB MCP

```bash
# Enter Hermes CLI
docker exec -it hermes hermes

# Try this command:
> Show me available financial tools

# Expected response: Hermes discovers OpenBB categories (equity, news, economy, etc.)
```

### 5. Test Full Workflow: Equity Research

```bash
docker exec -it hermes hermes

> Use your equity research skill to analyze Apple
```

Expected flow:
1. Hermes loads equity-research skill
2. Skill resolves "Apple" to ticker "AAPL"
3. Skill calls OpenBB MCP tools (price, fundamentals, news)
4. OpenBB MCP returns evidence-tracked responses
5. Skill builds ResearchOutput with Claims + Citations
6. Hermes returns formatted result with sources

Example response:
```
**Equity Research: AAPL**

**Current Valuation**: AAPL trading at $230.45 USD
(Source: OpenBB real-time quote | Confidence: 95%)

**Recent Developments** (3 articles):
- Apple announces new AI features
  (Source: Financial News | Date: 2026-08-27)
- ...

**Evidence Quality**: 8 verified claim(s) with full provenance
**Sources**: openbb, gdelt, sec_edgar
```

---

## Architecture Overview

```
┌─────────────────────────────────────────────────────────┐
│                    User (CLI or API)                     │
└──────────────────┬──────────────────────────────────────┘
                   │
                   ▼
      ┌────────────────────────────┐
      │     Hermes Agent Core       │
      │  - Skills executor          │
      │  - MCP client               │
      │  - Memory/Obsidian          │
      └──────────────┬──────────────┘
                     │
          ┌──────────┼──────────┬──────────┐
          │          │          │          │
          ▼          ▼          ▼          ▼
    ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌──────────┐
    │OmniRoute │  │OpenBB MCP│  │Obsidian  │  │Fallback  │
    │(20128)   │  │(8001)    │  │Vault     │  │NVIDIA    │
    │-router   │  │-equity   │  │(memory)  │  │NIM       │
    │-gateway  │  │-news     │  │          │  │          │
    │-fallback │  │-economy  │  │          │  │          │
    └─────┬────┘  └──────────┘  └──────────┘  └──────────┘
          │
     ┌────┴────────────┐
     │                 │
     ▼                 ▼
  Provider A      Provider B
  (via Omniroute)  (fallback)
```

**Key Feature**: OmniRoute es el model provider PRIMARIO. Si falla, Hermes cae a NVIDIA NIM.

**Ventajas**:
- Cambiar modelos sin reiniciar Hermes
- Distribución de carga entre proveedores
- Fallback automático
- Tracking de uso/costos


---

## Service Configuration Details

### Hermes Gateway (8642)

**Image**: `nousresearch/hermes-agent:v2026.8.27`

**Model Provider Stack** (IMPORTANTE):

1. **Primary**: OmniRoute (http://omniroute:20128/v1)
   - Gateway inteligente que enruta a múltiples proveedores
   - Fallback automático si uno falla
   - Tracking de uso/costos

2. **Fallback**: NVIDIA NIM
   - Used if OmniRoute is unavailable
   - Free tier available

**Key Environment Variables**:
- `HERMES_MODEL_PROVIDER=openai` — Protocol (OpenAI-compatible)
- `HERMES_MODEL_ENDPOINT=http://omniroute:20128/v1` — OmniRoute gateway
- `HERMES_MODEL_API_KEY=${OMNIROUTE_API_KEY}` — OmniRoute auth
- `HERMES_MODEL_TIMEOUT=60` — Request timeout
- `NVIDIA_API_KEY=${NVIDIA_API_KEY}` — Fallback provider

**Dashboard**:
- `HERMES_DASHBOARD=1` — Enable embedded dashboard (NOT separate container)
- `HERMES_DASHBOARD_HOST=127.0.0.1` — Dashboard localhost binding
- `HERMES_DASHBOARD_PORT=9119` — Dashboard port
- Dashboard access: http://127.0.0.1:9119 (requires basic auth)

**MCP Configuration**:
- `HERMES_MCP_SERVERS=openbb-mcp` — Registered MCP servers

**Access**:
- Gateway: http://127.0.0.1:8642 (API)
- Dashboard: http://127.0.0.1:9119 (Web UI)
- CLI: `docker exec -it hermes hermes`

**Health Check**:
```bash
curl http://127.0.0.1:8642/health
```

**Model Routing Flow**:
```
User request
  ↓
Hermes Agent
  ↓
OmniRoute Gateway (http://omniroute:20128/v1)
  ↓
Provider A / Provider B / Provider C (as configured in OmniRoute)
  ↓
If OmniRoute unavailable → Fallback to NVIDIA NIM
```

---

### OpenBB MCP Server (8001)

**Image**: `python:3.11-slim` (builds openbb-mcp-server at startup)

**Key Environment Variables**:
- `OPENBB_API_KEY` — Optional; for premium data
- `OPENBB_LOG_LEVEL` — Logging verbosity (INFO, DEBUG, WARNING)

**Tool Categories** (discoverable):
- `equity` — Stock quotes, fundamentals, options
- `news` — Financial news search
- `economy` — Macroeconomic data
- (Add/remove via `--default-categories` in docker-compose.yml)

**Access**:
- Tool discovery: http://127.0.0.1:8001/tools
- Tool execution: POST http://127.0.0.1:8001/execute/{tool_name}

**Health Check**:
```bash
curl http://127.0.0.1:8001/tools | jq .
```

**Important**: OpenBB Hub authentication is deprecated. Use:
- Environment variables: `OPENBB_API_KEY`
- Config file: `~/.openbb/config.json` (mounted or inside container)

---

### OmniRoute Model Gateway (20128)

**Image**: `diegosouzapw/omniroute:v3.8.50`

**Purpose**: Routes LLM requests to available providers (fallback, load balancing)

**Key Features**:
- Provider auto-detection
- Load balancing & fallback
- Cost tracking (USD drilldown)
- Quota management with TTL caching

**Configuration**: Via environment or `/app/data/config.json`

**Access**:
- Gateway API: http://127.0.0.1:20128 (for Hermes model routing)

**Health Check**:
```bash
curl http://127.0.0.1:20128/health
```

---

## Troubleshooting

### Hermes Dashboard Shows "Gateway: Stopped"

**Root Cause**: Dashboard sometimes reports incorrect status in separate-container setups.

**Solution** (already implemented):
- Dashboard is now merged into Hermes main service (`HERMES_DASHBOARD=1`)
- No separate container needed
- Restart Hermes if still seeing issue:

```bash
docker restart hermes
docker logs -f hermes  # Verify logs
```

### OpenBB MCP Not Responding

```bash
# Check OpenBB MCP logs
docker logs openbb-mcp

# Verify connectivity from Hermes
docker exec hermes curl -v http://openbb-mcp:8001/tools

# Restart if needed
docker restart openbb-mcp
```

### "No such module: openbb_mcp_server"

The OpenBB MCP pip install may be slow on first boot. Wait 60-90 seconds, then:

```bash
docker logs openbb-mcp  # Wait for pip install to complete
docker restart openbb-mcp  # If hanging, restart container
```

### Hermes Can't Access Obsidian Vault

```bash
# Verify mount
docker exec hermes ls -la /opt/data/vault

# Check permissions
ls -la ./obsidian-vault/

# Fix (if needed)
chmod -R 755 ./obsidian-vault/
docker restart hermes
```

---

## Evidence-First Architecture

Every response from the equity-research skill includes:

```json
{
  "claim": "NVDA revenue grew 65%",
  "source_type": "primary",
  "data_source": {
    "provider": "sec_edgar",
    "endpoint": "filing",
    "entity_id": "NVDA"
  },
  "document": {
    "document_type": "10-Q",
    "published_date": "2026-08-20",
    "url": "https://www.sec.gov/..."
  },
  "evidence_span": {
    "quote": "Revenue increased to $60.9 billion, up 65% YoY",
    "confidence": 0.99
  }
}
```

**Core Principle**: NO CLAIM WITHOUT SOURCE

---

## Next Steps (After Level 1 Verification)

Once Level 1 is stable:

1. **Level 2 Stack**: Add SEC EDGAR MCP + News MCP
2. **Level 3 Stack**: Add persistence (PostgreSQL, pgvector, DuckDB)
3. **Skills Expansion**:
   - filing-analysis
   - company-profile
   - news-intelligence
   - deep-research
   - due-diligence
   - contradiction-analysis
4. **Evidence Store**: Save claims for future reference & consistency checks

---

## Logs & Monitoring

```bash
# All services
docker compose logs

# Specific service (follow)
docker logs -f hermes
docker logs -f openbb-mcp
docker logs -f omniroute

# Last 50 lines
docker logs --tail 50 hermes

# Timestamp
docker logs --timestamps hermes
```

---

## Cleanup (if needed)

```bash
# Stop all services (data persists)
docker compose down

# Stop + remove volumes (DESTRUCTIVE!)
docker compose down -v

# Just the OpenBB MCP (rebuild next time)
docker compose stop openbb-mcp
docker compose rm openbb-mcp
```

---

## Production Considerations

- **API Keys**: Use strong Dashboard credentials; rotate regularly
- **Network**: Keep 127.0.0.1 bindings; expose via reverse proxy (nginx/caddy) if needed TLS
- **Monitoring**: Set up log aggregation (ELK, Loki)
- **Backup**: Persist `hermes-data/` and `obsidian-vault/` to backup storage
- **Updates**: Pin versions (done); test updates in staging before production

---

## Support & Issues

- Hermes Docs: https://docs.nousresearch.com/hermes
- OpenBB Docs: https://docs.openbb.co
- OpenBB MCP: https://github.com/OpenBB-finance/OpenBB/tree/develop/openbb_platform/extensions/mcp_server
- OmniRoute: https://github.com/diegosouzapw/omniroute

---

**Happy researching! 🚀**
