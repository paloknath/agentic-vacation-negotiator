# Timeshare Exchange Negotiation System - Complete Setup Guide

## Prerequisites

- Python 3.10+
- Node.js 16+ and npm
- Docker Desktop
- Git

## Quick Start

### 1. Clone and Setup

```bash
cd "c:\ALOK_LEARNING\RCI Agent Negotiation"
```

### 2. Install Python Dependencies

```bash
# Using pip
py -m pip install fastapi uvicorn pydantic pydantic-settings langgraph langchain langchain-google-genai google-generativeai httpx python-dotenv sqlalchemy alembic psycopg2-binary opensearch-py sentence-transformers redis opentelemetry-api opentelemetry-sdk

# Or using Poetry (if installed)
poetry install
```

### 3. Configure Environment

Copy `.env.example` to `.env` and update:

```bash
cp .env.example .env
```

**Required settings:**
```
GEMINI_API_KEY=your-gemini-api-key-here
GEMINI_MODEL=gemini-2.5-flash
```

### 4. Start Docker Services

```bash
docker-compose up -d
```

Wait for services to be healthy (~30 seconds):
- PostgreSQL: `localhost:5432`
- Redis: `localhost:6379`
- OpenSearch: `localhost:9200`
- OpenSearch Dashboards: `localhost:5601`
- MinIO: `localhost:9000`
- Jaeger: `localhost:16686`

### 5. Initialize Database

```bash
py scripts/init_database.py
```

### 6. Setup OpenSearch (Optional)

```bash
py scripts/setup_opensearch.py
```

This will:
- Create OpenSearch indices
- Load sample resort data
- Generate embeddings
- Test semantic search

### 7. Start Backend API

```bash
py run_server.py
```

API will be available at: http://localhost:8000
API Docs: http://localhost:8000/docs

### 8. Start Frontend (New Terminal)

```bash
cd frontend
npm install
npm start
```

Frontend will be available at: http://localhost:3000

---

## Testing

### Test Core System

```bash
py test_negotiation.py
```

### Test API Endpoints

Visit http://localhost:8000/docs and try:

1. **POST /api/v1/negotiations/natural**
   ```json
   {
     "traveler_id": "test-user-123",
     "request": "I want a beach resort in Bali for 7 nights"
   }
   ```

2. **GET /api/v1/negotiations/{negotiation_id}**

3. **GET /api/v1/negotiations/{negotiation_id}/explanation**

---

## Architecture Overview

### Backend Services

```
┌─────────────────┐
│  FastAPI API    │
└────────┬────────┘
         │
    ┌────┴────┐
    │ Agents  │
    └────┬────┘
         │
    ┌────┴────────────────┐
    │                     │
┌───┴───┐          ┌──────┴──────┐
│ LLM   │          │ Integrations│
│Service│          │             │
└───┬───┘          └──────┬──────┘
    │                     │
    │              ┌──────┴──────┐
    │              │             │
┌───┴────┐    ┌───┴───┐    ┌────┴────┐
│Gemini  │    │Exchange│   │OpenSearch│
│  API   │    │  API  │    │PostgreSQL│
└────────┘    └───────┘    └──────────┘
```

### Key Components

1. **ExchangeBrokerAgent** - Orchestrates negotiation workflow
2. **TravelerAgent** - Parses natural language requests
3. **ResortAgent** - Generates offers and substitutions
4. **ValuationAgent** - Scores and ranks offers
5. **ReasoningTraceAgent** - Generates explanations

### Data Flow

```
User Request
    ↓
Natural Language Parsing (TravelerAgent)
    ↓
Exchange API Query (ResortAgent)
    ↓
Offer Generation (ResortAgent)
    ↓
Scoring & Ranking (ValuationAgent)
    ↓
Explanation Generation (ReasoningTraceAgent)
    ↓
Results to User
```

---

## Available Scripts

### Backend

- `py run_server.py` - Start API server
- `py test_negotiation.py` - Test negotiation workflow
- `py list_models.py` - List available Gemini models
- `py scripts/init_database.py` - Initialize database
- `py scripts/setup_opensearch.py` - Setup OpenSearch indices

### Frontend

- `npm start` - Start development server
- `npm build` - Build for production
- `npm test` - Run tests

---

## Docker Services

### Check Status

```bash
docker-compose ps
```

### View Logs

```bash
docker-compose logs -f [service_name]
```

### Stop Services

```bash
docker-compose down
```

### Reset Everything

```bash
docker-compose down -v
docker-compose up -d
py scripts/init_database.py
py scripts/setup_opensearch.py
```

---

## Troubleshooting

### Docker Desktop Not Running

**Error:** `unable to get image 'minio/minio:latest'`

**Solution:** Start Docker Desktop

### Database Connection Failed

**Error:** `Database is not healthy`

**Solution:**
1. Ensure Docker services are running: `docker-compose ps`
2. Wait for PostgreSQL to be ready (~10 seconds)
3. Check logs: `docker-compose logs postgres`

### OpenSearch Connection Failed

**Error:** `OpenSearch is not healthy`

**Solution:**
1. Wait for OpenSearch to start (~30 seconds)
2. Check health: `curl http://localhost:9200/_cluster/health`
3. Check logs: `docker-compose logs opensearch`

### Gemini API Rate Limit

**Error:** `429 You exceeded your current quota`

**Solution:**
1. Use `gemini-2.5-flash` instead of experimental models
2. Wait for rate limit reset (usually 1 minute)
3. Upgrade to paid tier for higher limits

### Frontend Can't Connect to API

**Error:** `Network Error` or `CORS`

**Solution:**
1. Ensure backend is running on port 8000
2. Check `proxy` in `frontend/package.json` points to `http://localhost:8000`
3. Restart frontend: `npm start`

---

## Next Steps

1. **Add Real Exchange API Integration**
   - Replace stubbed clients in `src/integrations/rci/client.py`
   - Add Exchange API credentials to `.env`

2. **Implement Memory Service**
   - Store negotiation history in OpenSearch
   - Build traveler preference learning

3. **Add Authentication**
   - Implement user login/registration
   - Add JWT token authentication

4. **Deploy to Production**
   - Set up CI/CD pipeline
   - Configure production environment
   - Add monitoring and logging

---

## Support

For issues or questions:
1. Check the logs: `docker-compose logs`
2. Review API docs: http://localhost:8000/docs
3. Test with: `py test_negotiation.py`
