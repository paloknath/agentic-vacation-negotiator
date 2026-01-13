# Timeshare Exchange Negotiation System

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Python 3.11+](https://img.shields.io/badge/python-3.11+-blue.svg)](https://www.python.org/downloads/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.109+-009688.svg)](https://fastapi.tiangolo.com/)
[![LangGraph](https://img.shields.io/badge/LangGraph-latest-FF6B6B.svg)](https://github.com/langchain-ai/langgraph)

[![Code style: black](https://img.shields.io/badge/code%20style-black-000000.svg)](https://github.com/psf/black)
[![Ruff](https://img.shields.io/badge/linter-ruff-red.svg)](https://github.com/astral-sh/ruff)
[![Type Checker: mypy](https://img.shields.io/badge/type%20checker-mypy-blue.svg)](http://mypy-lang.org/)
[![OpenTelemetry](https://img.shields.io/badge/tracing-OpenTelemetry-orange.svg)](https://opentelemetry.io/)

[![Docker](https://img.shields.io/badge/docker-ready-2496ED.svg?logo=docker&logoColor=white)](https://www.docker.com/)
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL-13+-336791.svg?logo=postgresql&logoColor=white)](https://www.postgresql.org/)
[![OpenSearch](https://img.shields.io/badge/OpenSearch-2.x-005EB8.svg)](https://opensearch.org/)
[![Redis](https://img.shields.io/badge/Redis-7.x-DC382D.svg?logo=redis&logoColor=white)](https://redis.io/)

> An intelligent autonomous multi-agent system for timeshare exchange negotiations powered by LLMs, vector search, and distributed tracing.

## Overview

This system combines:
- **Timeshare Exchange APIs** for availability, pricing, points, and booking
- **Hybrid LLM Strategy** - Groq (Llama 3.3 70B) for reasoning, Gemini for embeddings
- **LangGraph** for intelligent agent orchestration with AI router
- **OpenSearch** for vector embeddings and semantic search
- **Distributed Tracing** with OpenTelemetry and Jaeger
- **PostgreSQL** for relational data and availability

## Architecture

The system operates in 7 layers:

1. **User Interaction Layer** - React frontend with conversational UI
2. **API Layer** - FastAPI with auto-instrumented endpoints
3. **Agent Negotiation Layer** - LangGraph orchestration with AI router
4. **LLM Service Layer** - Hybrid Groq/Gemini setup
5. **Integration Layer** - RCI API gateway with database integration
6. **Data Layer** - PostgreSQL, OpenSearch, Redis, MinIO
7. **Observability Layer** - OpenTelemetry + Jaeger distributed tracing

## Documentation

📚 **[Complete Documentation](docs/)** - See the `docs/` folder for comprehensive guides:
- [Architecture](docs/ARCHITECTURE.md) - System design and components
- [Setup Guide](docs/SETUP.md) - Complete installation instructions
- [Quick Start](docs/QUICKSTART.md) - Get started in 5 minutes
- [Quick Reference](docs/QUICKREF.md) - Common commands and tasks
- [Documentation Index](docs/DOCS_INDEX.md) - All documentation

See [ARCHITECTURE.md](docs/ARCHITECTURE.md) for detailed documentation.

## Key Features

- ✅ **AI-Powered Router** - Intelligent workflow decisions based on offer quality
- ✅ **Hybrid LLM Setup** - Groq for fast reasoning, Gemini for embeddings
- ✅ **Multi-round negotiation** with intelligent counter-offers
- ✅ **Semantic destination matching** using vector embeddings
- ✅ **7 Substitution Strategies** - dates, destinations, units, perks, fees, duration, payment mix
- ✅ **LLM-powered explanations** for offer recommendations
- ✅ **Distributed Tracing** - Full request visibility with Jaeger
- ✅ **Graceful degradation** - Works with or without LLM
- ✅ **Memory and learning** from past negotiations

## Quick Start

### Prerequisites

- Python 3.11+
- Docker & Docker Compose
- Poetry (Python package manager)

### 1. Clone and Setup

```bash
cd "c:\ALOK_LEARNING\RCI Agent Negotiation"
poetry install
```

### 2. Configure Environment

```bash
cp .env.example .env
# Edit .env and add your Gemini API key
```

### 3. Start Services

```bash
docker-compose up -d
```

This starts:
- PostgreSQL (port 5432)
- Redis (port 6379)
- OpenSearch (port 9200)
- OpenSearch Dashboards (port 5601)
- MinIO (port 9000, console 9001)
- Jaeger (UI port 16686)

### 4. Initialize Database

```bash
poetry run alembic upgrade head
poetry run python scripts/setup_opensearch.py
```

### 5. Run API Server

```bash
poetry run uvicorn src.api.main:app --reload
```

API will be available at http://localhost:8000

### 6. Run Frontend (Optional)

```bash
cd frontend
npm install
npm run dev
```

Frontend will be available at http://localhost:5173

## Project Structure

```
rci-agent-negotiation/
├── src/
│   ├── agents/              # Agent implementations
│   │   ├── base.py
│   │   ├── traveler_agent.py
│   │   ├── broker_agent.py
│   │   ├── resort_agent.py
│   │   ├── valuation_agent.py
│   │   └── reasoning_agent.py
│   ├── api/                 # FastAPI routes
│   │   ├── main.py
│   │   └── routes/
│   ├── core/                # Business logic
│   │   ├── negotiation_engine.py
│   │   ├── substitutions.py
│   │   └── valuation.py
│   ├── integrations/        # External APIs
│   │   └── rci/
│   ├── models/              # Data models
│   │   ├── messages.py
│   │   ├── state.py
│   │   └── database.py
│   ├── services/            # Services
│   │   ├── llm_service.py
│   │   ├── opensearch_service.py
│   │   ├── embedding_service.py
│   │   └── memory_service.py
│   ├── prompts/             # LLM prompts
│   └── utils/               # Utilities
├── tests/                   # Test suite
├── scripts/                 # Setup scripts
├── alembic/                 # Database migrations
├── frontend/                # React frontend
└── docs/                    # Documentation
    ├── ARCHITECTURE.md      # System architecture
    ├── SETUP.md             # Setup guide
    ├── QUICKSTART.md        # Quick start
    ├── QUICKREF.md          # Quick reference
    └── DOCS_INDEX.md        # Documentation index
```

## API Endpoints

### Negotiations

- `POST /api/v1/negotiations` - Start a new negotiation
- `GET /api/v1/negotiations/{id}` - Get negotiation status
- `POST /api/v1/negotiations/{id}/counter` - Submit counter-offer
- `POST /api/v1/negotiations/{id}/confirm` - Confirm selection
- `GET /api/v1/negotiations/{id}/explanation` - Get reasoning

### Resorts

- `GET /api/v1/resorts/search` - Semantic search
- `GET /api/v1/resorts/{id}` - Resort details

### Travelers

- `GET /api/v1/travelers/{id}/preferences` - Get preferences
- `POST /api/v1/travelers/{id}/feedback` - Submit feedback

## Configuration

Key environment variables:

**LLM Configuration**:
- `LLM_ENABLED` - Enable/disable LLM features (default: true)
- `GROQ_API_KEY` - Your Groq API key (for reasoning)
- `GROQ_MODEL` - Groq model (default: llama-3.3-70b-versatile)
- `GEMINI_API_KEY` - Your Gemini API key (for embeddings)
- `GEMINI_MODEL` - Gemini model (default: gemini-2.0-flash-exp)
- `LLM_TEMPERATURE` - Temperature setting (default: 0.7)
- `LLM_MAX_TOKENS` - Max tokens (default: 2048)

**Negotiation Settings**:
- `MAX_NEGOTIATION_ROUNDS` - Maximum rounds (default: 5)
- `MAX_REFINE_ROUNDS` - Maximum refinement attempts (default: 3)
- `CONVERGENCE_THRESHOLD` - When to stop negotiating (default: 0.05)

**Tracing (OpenTelemetry + Jaeger)**:
- `OTEL_ENABLED` - Enable distributed tracing (default: true)
- `OTEL_SERVICE_NAME` - Service name (default: timeshare-negotiation)
- `OTEL_EXPORTER_JAEGER_ENDPOINT` - Jaeger endpoint (default: http://localhost:14268/api/traces)

**View Traces**: http://localhost:16686 (Jaeger UI)

## Development

### Run Tests

```bash
poetry run pytest
```

### Code Formatting

```bash
poetry run black src tests
poetry run ruff check src tests
```

### Type Checking

```bash
poetry run mypy src
```

## Agents

### ExchangeBrokerAgent (Orchestrator)
- Coordinates entire negotiation workflow using LangGraph
- **AI Router** - Analyzes offer quality and decides next action:
  - Score < 70 → `refine` (try different strategies)
  - Score ≥ 70 → `finalize` (proceed to explanation)
  - Ambiguous request → `ask_user` (request clarification)
- Manages state transitions and round limits
- Provides directives to ResortAgent for strategy adjustment

### ResortAgent (Offer Generator)
- Generates offers with 7 substitution strategies:
  1. Date flexibility (±3/7 days)
  2. Similar destinations (vector search)
  3. Unit variations (upgrades/downgrades)
  4. Points/cash mix
  5. Perk bundles (dining credits, etc.)
  6. Fee waivers (guest certificate)
  7. Duration changes (5 vs 7 nights)
- LLM-powered strategy selection based on user intent
- Vector search integration for semantic matching

### ValuationAgent (Scorer)
- Scores offers on 0-100 scale
- Considers: location, dates, unit type, price, amenities
- Applies substitution penalties
- Ranks offers by utility

### ReasoningTraceAgent (Explainer)
- Generates human-readable explanations
- Describes why offers were selected
- Creates audit trails for decisions

### TravelerAgent (Parser)
- Parses natural language requests
- Extracts structured preferences
- Handles ambiguous inputs

## Contributing

We welcome contributions! Please see [CONTRIBUTING.md](CONTRIBUTING.md) for guidelines.

Quick start for contributors:
1. Fork the repository
2. Create a feature branch
3. Make your changes with tests
4. Submit a pull request

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## Support

For questions or issues, please open a GitHub issue.
