# OmniRoute Model Provider Configuration

## Overview

**OmniRoute** actúa como **gateway inteligente** entre Hermes y múltiples proveedores de LLM.

En lugar de que Hermes dependa directamente de un proveedor específico (NVIDIA, OpenAI, etc.), Hermes ahora dice:

> "OmniRoute, ¿cuál es el mejor modelo disponible ahora mismo?"

OmniRoute responde dinámicamente con fallback automático.

---

## Architecture

```
┌──────────────────┐
│  Hermes Agent    │
│  (8642)          │
└────────┬─────────┘
         │
         │ HTTP POST
         │ /v1/chat/completions
         ▼
┌──────────────────────────────────────┐
│     OmniRoute Gateway                │
│     (127.0.0.1:20128)                │
│                                      │
│  - Maintains provider list           │
│  - Routes based on:                  │
│    • Availability                    │
│    • Quota/rate limits               │
│    • Cost (USD tracking)             │
│    • Performance                     │
└──────┬──────────────────────┬────────┘
       │                      │
    ┌──┴──┐          ┌────────┴─────┐
    │     │          │              │
    ▼     ▼          ▼              ▼
  GPT-4 Claude  LLaMA 70B  Fallback
(OpenAI) (Anthropic) (Local/Other) (NVIDIA NIM)
```

---

## Configuration in Docker Compose

### Hermes Service Environment Variables

```yaml
environment:
  # Model Provider (OmniRoute)
  - HERMES_MODEL_PROVIDER=openai           # Protocol (OpenAI-compatible)
  - HERMES_MODEL_ENDPOINT=http://omniroute:20128/v1  # Gateway URL
  - HERMES_MODEL_API_KEY=${OMNIROUTE_API_KEY:-test-key}  # Auth token
  - HERMES_MODEL_TIMEOUT=60                # Request timeout (seconds)
  
  # Fallback provider (if OmniRoute unavailable)
  - NVIDIA_API_KEY=${NVIDIA_API_KEY}       # Fallback to NVIDIA NIM
```

### What Each Variable Does

| Variable | Purpose | Example |
|----------|---------|---------|
| `HERMES_MODEL_PROVIDER` | Protocol/type of model provider | `openai`, `anthropic`, etc. |
| `HERMES_MODEL_ENDPOINT` | Base URL of OmniRoute gateway | `http://omniroute:20128/v1` |
| `HERMES_MODEL_API_KEY` | Authentication token for OmniRoute | Any string (OmniRoute in docker accepts any) |
| `HERMES_MODEL_TIMEOUT` | Max seconds to wait for response | `60` (adjustable for slow networks) |
| `NVIDIA_API_KEY` | Fallback LLM (if OmniRoute fails) | Your NVIDIA NIM API key |

---

## OmniRoute Behavior

### On Startup

```
docker compose up -d

↓ OmniRoute starts

→ Reads provider configuration (from /app/data/config.json or defaults)
→ Initializes provider connections
→ Tests connectivity to each provider
→ Reports status: ✅ Provider A ready, ⚠️ Provider B quota exceeded, etc.
→ Listens on 127.0.0.1:20128
```

### On Hermes Request

```
User: "Analyze Apple stock"
  ↓
Hermes Agent → POST http://omniroute:20128/v1/chat/completions
  ↓
OmniRoute evaluates:
  • Which providers are currently available?
  • Which provider has lowest cost for this model size?
  • Which provider has the lowest latency now?
  ↓
OmniRoute routes to best provider (e.g., GPT-4)
  ↓
Provider returns response
  ↓
OmniRoute logs:
  - Cost (USD)
  - Tokens used
  - Latency
  - Provider name
  ↓
Response → Hermes Agent
```

### On Provider Failure

```
If selected provider fails (timeout, quota exceeded, etc.):
  ↓
OmniRoute marks provider as temporarily unavailable
  ↓
Retries with next available provider in queue
  ↓
If all providers fail:
  ↓
Hermes falls back to NVIDIA_API_KEY (direct NVIDIA NIM)
```

---

## Supported Providers (OmniRoute v3.8.50)

OmniRoute can route to 50+ providers. Common ones:

| Provider | Model Example | Cost | Notes |
|----------|---------------|------|-------|
| OpenAI | gpt-4, gpt-4o | $$$ | Most capable, highest cost |
| Anthropic | claude-3.5-sonnet | $$ | Good reasoning |
| Google | gemini-2.0-flash | $ | Fast, cheaper |
| Meta | llama-3.3-70b | $ | Open source via providers |
| Groq | mixtral-8x7b | $ | Very fast inference |
| NVIDIA NIM | meta/llama-3.3-70b | Free | Your fallback |
| Local (Ollama) | llama2, mistral | Free | Self-hosted option |

---

## Configuration File (Optional)

If you want to customize which providers OmniRoute uses, edit or create:

```bash
./omniroute-data/config.json
```

Example:

```json
{
  "providers": {
    "openai": {
      "enabled": true,
      "api_key": "${OPENAI_API_KEY}",
      "models": ["gpt-4", "gpt-4o"]
    },
    "anthropic": {
      "enabled": true,
      "api_key": "${ANTHROPIC_API_KEY}",
      "models": ["claude-3.5-sonnet"]
    },
    "nvidia": {
      "enabled": true,
      "api_key": "${NVIDIA_API_KEY}",
      "models": ["meta/llama-3.3-70b"]
    }
  },
  "routing_strategy": "cost-aware",  # or "latency", "load-balanced"
  "fallback_order": ["openai", "anthropic", "nvidia"],
  "cost_tracking": true,
  "quota_warnings": true
}
```

---

## How to Monitor OmniRoute

### Check Status

```bash
# Is OmniRoute running?
docker ps | grep omniroute

# Check health
curl http://127.0.0.1:20128/health

# View logs
docker logs omniroute
```

### View Cost Tracking

```bash
# Look in OmniRoute data directory
cat ./omniroute-data/usage.json

# Example output:
{
  "total_cost_usd": 2.47,
  "by_provider": {
    "openai": 1.92,
    "anthropic": 0.55
  },
  "by_date": {
    "2026-08-27": 2.47
  }
}
```

### View Active Providers

```bash
# OmniRoute dashboard (if enabled)
# Usually on port 20128 with web UI

# Or check logs
docker logs omniroute | grep "provider"
```

---

## Troubleshooting

### Problem: "Cannot connect to OmniRoute"

```bash
# Check if OmniRoute is running
docker ps | grep omniroute

# If not running, start it
docker compose up -d omniroute

# Check logs
docker logs omniroute

# Test connectivity from Hermes
docker exec hermes curl -v http://omniroute:20128/health
```

### Problem: "OmniRoute returns 401 Unauthorized"

```bash
# Check HERMES_MODEL_API_KEY in docker-compose.yml
# In a Docker network, any key works by default
# For production, set a real key in .env

# Update .env and restart
echo "OMNIROUTE_API_KEY=your-secure-key" >> .env
docker compose restart hermes
```

### Problem: "All providers unavailable, no fallback"

```bash
# Ensure NVIDIA_API_KEY is set in .env
grep NVIDIA_API_KEY .env

# If empty, get a free key from https://build.nvidia.com

# Restart Hermes to pick up new key
docker compose restart hermes
```

### Problem: "Slow responses from OmniRoute"

**Causes**:
- Provider is overwhelmed
- Network latency
- OmniRoute routing overhead (~100-200ms)

**Solutions**:
1. Increase `HERMES_MODEL_TIMEOUT=120` (more patient)
2. Check which provider is being used (see logs)
3. Explicitly specify a model in OmniRoute config
4. Switch to a different routing strategy (`latency` instead of `cost-aware`)

---

## Cost Tracking

OmniRoute tracks all LLM usage in USD.

### View Summary

```bash
docker exec omniroute cat /app/data/usage.json | jq .

# Example:
{
  "total_requests": 247,
  "total_tokens": 895_000,
  "total_cost_usd": 4.23,
  "by_provider": {
    "openai_gpt4": 2.50,
    "anthropic_claude": 1.50,
    "nvidia_nim": 0.23
  },
  "by_date": {
    "2026-08-26": 1.80,
    "2026-08-27": 2.43
  }
}
```

### Cost Optimization

1. **Use cheaper models for simple tasks**
   - Gemini 2.0 Flash (~$0.01/M input tokens)
   - Llama 3.3 70B (~$0.05/M input tokens)
   - Save GPT-4 ($0.30/M) for complex reasoning

2. **Configure OmniRoute to prefer cheaper providers**
   - Edit `omniroute-data/config.json`
   - Set `routing_strategy: "cost-aware"`

3. **Monitor costs regularly**
   ```bash
   docker logs omniroute | grep "cost\|usage"
   ```

---

## Production Tips

1. **Set Strong API Key**
   ```bash
   # Generate a secure key
   openssl rand -base64 32
   
   # Add to .env
   OMNIROUTE_API_KEY=your-generated-key
   
   # Restart
   docker compose restart hermes
   ```

2. **Monitor Provider Quota**
   - OmniRoute automatically detects quota limits
   - Switches providers if one hits quota
   - Logs warnings in docker logs

3. **Set Cost Alerts**
   - Monitor `omniroute-data/usage.json` daily
   - Alert if daily cost exceeds threshold
   - Adjust routing strategy if needed

4. **Backup Provider Configuration**
   ```bash
   cp omniroute-data/config.json omniroute-data/config.json.backup
   ```

---

## When to Use OmniRoute vs Direct Provider

| Use Case | Recommendation |
|----------|---|
| Development / testing | OmniRoute (automatic fallback) |
| Cost-sensitive production | OmniRoute (routes to cheapest) |
| Real-time sensitive | OmniRoute (routes to lowest latency) |
| Single provider locked-in | Direct provider (skip OmniRoute) |
| Multi-region deployment | OmniRoute (load balancing) |

---

## FAQ

**Q: Does OmniRoute add latency?**
A: ~100-200ms overhead for routing decision. For most use cases, unnoticeable. For sub-second requirements, consider direct provider.

**Q: Can I run OmniRoute on a different machine?**
A: Yes. Update `HERMES_MODEL_ENDPOINT=http://omniroute-host:20128/v1` and ensure network connectivity.

**Q: What if I want to use only one provider?**
A: Configure OmniRoute to use only one. Or skip OmniRoute entirely and point Hermes directly to provider.

**Q: How often does OmniRoute re-evaluate providers?**
A: Typically per request (fast decision). Can be configured per-session or per-minute.

**Q: Can OmniRoute cache responses?**
A: Yes, if enabled. Check `omniroute-data/config.json` for caching options.

---

**Learn More**:
- OmniRoute Docs: https://github.com/diegosouzapw/omniroute
- Configuration Options: https://github.com/diegosouzapw/omniroute/tree/main/docs
