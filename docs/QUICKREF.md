# Quick Reference Guide

## Starting a Negotiation

### Natural Language Request
```bash
curl -X POST http://localhost:8000/api/v1/negotiations/start/natural \
  -H "Content-Type: application/json" \
  -d '{
    "request": "I want a beach resort in Florida for 7 nights in March 2026, 2 bedroom unit"
  }'
```

### Structured Request
```bash
curl -X POST http://localhost:8000/api/v1/negotiations/start \
  -H "Content-Type: application/json" \
  -d '{
    "destination": "Florida",
    "vacation_type": "Beach",
    "check_in_date": "2026-03-15",
    "check_out_date": "2026-03-22",
    "unit_type": "2BR",
    "max_budget_points": 50000
  }'
```

---

## Environment Setup

### Minimal .env
```env
# LLM (Hybrid Setup)
LLM_ENABLED=true
GROQ_API_KEY=your_groq_key_here
GROQ_MODEL=llama-3.3-70b-versatile
GEMINI_API_KEY=your_gemini_key_here
GEMINI_MODEL=gemini-2.0-flash-exp

# Database
DATABASE_URL=postgresql+asyncpg://postgres:postgres@localhost:5432/rci_negotiation

# Tracing
OTEL_ENABLED=true
OTEL_EXPORTER_JAEGER_ENDPOINT=http://localhost:14268/api/traces
```

---

## Docker Services

### Start All Services
```powershell
docker-compose up -d
```

### Individual Services
```powershell
# PostgreSQL only
docker-compose up -d postgres

# OpenSearch only
docker-compose up -d opensearch

# Jaeger only
docker-compose up -d jaeger
```

### Service URLs
- **PostgreSQL**: localhost:5432
- **Redis**: localhost:6379
- **OpenSearch**: localhost:9200
- **OpenSearch Dashboards**: http://localhost:5601
- **MinIO Console**: http://localhost:9001
- **Jaeger UI**: http://localhost:16686

---

## Running the Application

### Backend (API Server)
```powershell
# Using venv
.\venv\Scripts\python.exe -m uvicorn src.api.main:app --reload --port 8000

# Using poetry
poetry run uvicorn src.api.main:app --reload
```

### Frontend
```powershell
cd frontend
npm install
npm run dev
```

Access at: http://localhost:5173

---

## Viewing Traces

1. Start Jaeger: `docker-compose up -d jaeger`
2. Open Jaeger UI: http://localhost:16686
3. Select service: `timeshare-negotiation`
4. Find operations:
   - `POST /api/v1/negotiations/start`
   - `ExchangeBrokerAgent.start_negotiation`
   - `LLMService.generate`
   - `AvailabilityAPI.search_resorts`

### Useful Trace Queries
- **All negotiations**: Service = `timeshare-negotiation`, Operation = `POST /api/v1/negotiations/start`
- **LLM calls only**: Operation = `LLMService.generate`
- **Router decisions**: Operation = `ExchangeBrokerAgent.router_node`
- **Slow requests**: Min Duration = 2s

---

## Database Operations

### Initialize Database
```powershell
# Run migrations
poetry run alembic upgrade head

# Setup OpenSearch indices
poetry run python scripts/setup_opensearch.py

# Seed data (if available)
poetry run python scripts/seed_data.py
```

### Connect to PostgreSQL
```powershell
docker exec -it timeshare-postgres psql -U postgres -d timeshare_negotiation
```

### Useful Queries
```sql
-- View all resorts
SELECT id, name, location, vacation_type FROM resorts LIMIT 10;

-- Check availability
SELECT * FROM resort_availability WHERE resort_id = 'resort_123';

-- View negotiations
SELECT * FROM negotiation_history ORDER BY created_at DESC LIMIT 5;
```

---

## Testing

### Run All Tests
```powershell
poetry run pytest
```

### Run Specific Test
```powershell
poetry run pytest tests/test_broker_agent.py -v
```

### With Coverage
```powershell
poetry run pytest --cov=src --cov-report=html
```

---

## Debugging

### Enable Debug Logging
```env
LOG_LEVEL=DEBUG
DEBUG=true
```

### Check LLM Service
```powershell
.\venv\Scripts\python.exe -c "from src.services.llm_service import get_llm_service; print(get_llm_service().provider)"
```

### Test OpenSearch Connection
```powershell
curl http://localhost:9200/_cluster/health
```

### Test Jaeger Connection
```powershell
curl http://localhost:14268/api/traces
```

---

## Common Issues

### Issue: `AsyncOpenSearch is not defined`
**Solution**: The opensearchpy library only has synchronous client. Code has been updated to use `OpenSearch` instead.

### Issue: `groq_model` attribute error
**Solution**: Add to `.env`:
```env
GROQ_MODEL=llama-3.3-70b-versatile
```

### Issue: Tracing not working
**Solution**: 
1. Check Jaeger is running: `docker ps | grep jaeger`
2. Verify `OTEL_ENABLED=true` in `.env`
3. Check logs for "OpenTelemetry tracing initialized successfully"

### Issue: No offers returned
**Solution**: 
1. Check database has resort data
2. Verify OpenSearch index exists
3. Check date range is in future
4. Review logs for Exchange API errors

---

## Performance Tuning

### Database Connection Pool
```env
DB_POOL_SIZE=20
DB_MAX_OVERFLOW=10
```

### LLM Settings
```env
# Faster responses, less creative
LLM_TEMPERATURE=0.2
LLM_MAX_TOKENS=1024

# More creative, slower
LLM_TEMPERATURE=0.9
LLM_MAX_TOKENS=4096
```

### Negotiation Limits
```env
# Faster negotiations
MAX_NEGOTIATION_ROUNDS=3
MAX_REFINE_ROUNDS=2

# More thorough
MAX_NEGOTIATION_ROUNDS=7
MAX_REFINE_ROUNDS=5
```

---

## Monitoring

### Check API Health
```bash
curl http://localhost:8000/health
```

### View OpenAPI Docs
http://localhost:8000/docs

### Check Service Logs
```powershell
# API logs (if running in terminal)
# Check console output

# Docker service logs
docker-compose logs -f postgres
docker-compose logs -f opensearch
docker-compose logs -f jaeger
```

---

## Development Workflow

1. **Start services**: `docker-compose up -d`
2. **Run migrations**: `poetry run alembic upgrade head`
3. **Start API**: `.\venv\Scripts\python.exe -m uvicorn src.api.main:app --reload`
4. **Start frontend**: `cd frontend && npm run dev`
5. **View traces**: http://localhost:16686
6. **Test API**: http://localhost:8000/docs

---

## Production Deployment

### Pre-deployment Checklist
- [ ] Set `APP_ENV=production`
- [ ] Update database credentials
- [ ] Configure SSL/TLS
- [ ] Set up rate limiting
- [ ] Configure log aggregation
- [ ] Set up monitoring alerts
- [ ] Test backup/restore procedures
- [ ] Review security settings

### Environment Variables for Production
```env
APP_ENV=production
DEBUG=false
LOG_LEVEL=INFO
DATABASE_URL=postgresql+asyncpg://user:pass@prod-db:5432/timeshare
REDIS_URL=redis://prod-redis:6379/0
OTEL_ENABLED=true
OTEL_EXPORTER_JAEGER_ENDPOINT=https://jaeger.prod.example.com/api/traces
```

---

## Useful Commands

### Clear Redis Cache
```powershell
docker exec -it timeshare-redis redis-cli FLUSHALL
```

### Restart All Services
```powershell
docker-compose restart
```

### View Resource Usage
```powershell
docker stats
```

### Backup Database
```powershell
docker exec timeshare-postgres pg_dump -U postgres timeshare_negotiation > backup.sql
```

### Restore Database
```powershell
docker exec -i timeshare-postgres psql -U postgres timeshare_negotiation < backup.sql
```
