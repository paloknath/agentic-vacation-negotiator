# Timeshare Exchange Negotiation System - Architecture Documentation

## System Overview

The Timeshare Exchange Negotiation System is a sophisticated multi-agent platform that enables intelligent timeshare exchange negotiations using LLM-powered agents, vector search, and distributed tracing.

### Core Technologies

- **Backend**: FastAPI (Python 3.14)
- **Agent Orchestration**: LangGraph
- **LLMs**: Hybrid setup - Groq (Llama 3.3 70B) for reasoning, Gemini for embeddings
- **Vector Database**: OpenSearch with k-NN
- **Relational Database**: PostgreSQL with async SQLAlchemy
- **Caching**: Redis
- **Object Storage**: MinIO
- **Observability**: OpenTelemetry + Jaeger
- **Frontend**: React + TypeScript + Vite

---

## Architecture Layers

### 1. User Interaction Layer

**Components**:
- React SPA with conversational UI
- Real-time negotiation status updates
- Offer visualization and comparison

**Key Files**:
- `frontend/src/components/NegotiationChat.tsx`
- `frontend/src/services/api.ts`

---

### 2. API Layer

**FastAPI Application** (`src/api/main.py`)

**Lifespan Management**:
- Initializes distributed tracing on startup
- Configures CORS for frontend
- Auto-instruments HTTP requests

**Key Endpoints**:
```
POST   /api/v1/negotiations/start          # Start negotiation
POST   /api/v1/negotiations/start/natural  # Natural language start
GET    /api/v1/negotiations/{id}           # Get status
POST   /api/v1/negotiations/{id}/counter   # Submit counter-offer
POST   /api/v1/negotiations/{id}/confirm   # Confirm selection
GET    /api/v1/resorts/search              # Semantic search
```

**Routes** (`src/api/routes/negotiations.py`):
- Handles request validation
- Orchestrates broker agent
- Returns structured responses

---

### 3. Agent Negotiation Layer

#### 3.1 ExchangeBrokerAgent (Orchestrator)

**File**: `src/agents/broker_agent.py`

**Purpose**: Central coordinator using LangGraph workflow

**Workflow Nodes**:
```
query_rci → generate_offers → evaluate_offers → router → [refine/finalize/ask_user]
                                                            ↓
                                                      explain_offers → check_convergence
```

**AI Router** (`_router_node`):
- Analyzes offer quality (score threshold: 70/100)
- Decides next action: `refine`, `finalize`, or `ask_user`
- Uses LLM for intelligent routing decisions
- Provides directives to ResortAgent for strategy adjustment

**Key Methods**:
- `start_negotiation()` - Entry point with full tracing
- `_router_node()` - AI-powered decision making
- `_generate_offers_node()` - Delegates to ResortAgent
- `_evaluate_offers_node()` - Delegates to ValuationAgent
- `_explain_offers_node()` - Delegates to ReasoningTraceAgent

**Configuration**:
- `max_negotiation_rounds`: 5 (default)
- `max_refine_rounds`: 3 (default)
- `convergence_threshold`: 0.05

---

#### 3.2 ResortAgent (Offer Generator)

**File**: `src/agents/resort_agent.py`

**Purpose**: Generates offers with intelligent substitutions

**Substitution Strategies**:
1. **Date Flexibility** - ±3/7 days from requested dates
2. **Similar Destinations** - Vector search for semantic matches
3. **Unit Variations** - Upgrades/downgrades (Studio ↔ 1BR ↔ 2BR ↔ 3BR)
4. **Points/Cash Mix** - Hybrid payment options
5. **Perk Bundles** - Added value (dining credits, etc.)
6. **Fee Waivers** - Guest certificate fee removal
7. **Duration Changes** - 5-night vs 7-night stays

**LLM Strategy Selection** (`_select_strategies`):
- Analyzes user intent and router feedback
- Prioritizes strategies based on context:
  - Anniversary/Luxury → perks, upgrades
  - Budget/Deal → fee waivers, downgrades
  - Flexible → date/destination flexibility

**Vector Search Integration** (`_search_vector_db`):
- Uses Gemini embeddings (text-embedding-004)
- Searches OpenSearch k-NN index
- Returns semantically similar resorts

---

#### 3.3 ValuationAgent (Scorer)

**File**: `src/agents/valuation_agent.py`

**Purpose**: Scores and ranks offers based on utility

**Scoring Components**:
- Location match
- Date alignment
- Unit type preference
- Price/points value
- Amenities match
- Substitution penalties

**Output**: Ranked list with utility scores (0-100)

---

#### 3.4 ReasoningTraceAgent (Explainer)

**File**: `src/agents/reasoning_agent.py`

**Purpose**: Generates human-readable explanations

**Capabilities**:
- Explains why offers were selected
- Describes substitutions made
- Provides reasoning traces for audit

---

#### 3.5 TravelerAgent (Parser)

**File**: `src/agents/traveler_agent.py`

**Purpose**: Parses natural language requests

**Extraction**:
- Destination
- Dates
- Unit type
- Budget constraints
- Special requests

---

### 4. LLM Service Layer

#### Hybrid LLM Setup

**File**: `src/services/llm_service.py`

**Configuration**:
```python
# Groq for general LLM calls
provider="groq"
model="llama-3.3-70b-versatile"

# Gemini for embeddings only
provider="gemini" 
model="text-embedding-004"
```

**Key Methods**:
- `generate()` - Text generation (Groq)
- `generate_structured()` - JSON output (Groq)
- `get_embedding()` - Always uses Gemini

**Why Hybrid?**:
- **Groq**: Fast inference, cost-effective for reasoning
- **Gemini**: Superior embeddings, better semantic understanding

---

### 5. Integration Layer

#### Exchange API Client

**File**: `src/integrations/rci/client.py`

**APIs**:
- `AvailabilityAPI` - Resort search with database integration
- `PricingAPI` - Points and cash pricing
- `PointsAPI` - Member points balance (stubbed)
- `BookingAPI` - Reservation creation (stubbed)

**Database Integration**:
- Direct PostgreSQL queries for availability
- Supports vector search via resort_ids filter
- Handles date range availability checks

---

### 6. Data Layer

#### PostgreSQL Schema

**Models** (`src/models/database.py`):
- `Resort` - Resort information
- `ResortAvailability` - Date-based availability
- `ResortPricing` - Points and cash pricing
- `TravelerProfile` - User preferences
- `NegotiationHistory` - Past negotiations

#### OpenSearch Indices

**Service**: `src/services/opensearch_service.py`

**Indices**:
1. `resort_embeddings` - Vector search (384-dim)
2. `traveler_profiles` - User preferences
3. `negotiation_memory` - Learning from past negotiations
4. `reasoning_traces` - Audit trails

**Vector Configuration**:
- Algorithm: HNSW
- Space: Cosine similarity
- Dimension: 384 (Gemini embeddings)

---

### 7. Observability Layer

#### Distributed Tracing

**File**: `src/tracing.py`

**Implementation**:
- OpenTelemetry SDK
- Jaeger exporter
- Auto-instrumentation for FastAPI, SQLAlchemy, httpx

**Instrumented Components**:
- All API endpoints
- LLM service calls (provider, model, tokens)
- Broker agent workflow nodes
- RCI API calls
- Database queries

**Span Attributes**:
```python
# LLM spans
llm.provider, llm.model, llm.temperature
llm.prompt_length, llm.response_length

# Negotiation spans
negotiation.id, negotiation.round
offers.count, offers.best_score

# Router spans
router.decision, router.directive, router.method
```

**Jaeger UI**: http://localhost:16686

---

## Data Flow

### Negotiation Request Flow

```
1. User submits request (natural language or structured)
   ↓
2. TravelerAgent parses preferences
   ↓
3. ExchangeBrokerAgent starts workflow
   ↓
4. ResortAgent queries Exchange API + generates offers
   ↓
5. ValuationAgent scores and ranks offers
   ↓
6. AI Router evaluates quality
   ├─ Score < 70 → refine (back to step 4 with directive)
   ├─ Score ≥ 70 → finalize
   └─ Ambiguous → ask_user
   ↓
7. ReasoningTraceAgent generates explanations
   ↓
8. Return ranked offers to user
```

### Vector Search Flow

```
1. User request: "Beach resort in Florida"
   ↓
2. ResortAgent constructs semantic query
   ↓
3. LLMService (Gemini) generates embedding
   ↓
4. OpenSearch k-NN search
   ↓
5. Returns similar resort IDs
   ↓
6. Exchange API fetches availability for those resorts
   ↓
7. Creates offers with DESTINATION_SIMILAR substitution
```

---

## Configuration

### Environment Variables

**LLM Configuration**:
```env
LLM_ENABLED=true
GROQ_API_KEY=your_groq_key
GROQ_MODEL=llama-3.3-70b-versatile
GEMINI_API_KEY=your_gemini_key
GEMINI_MODEL=gemini-2.0-flash-exp
LLM_TEMPERATURE=0.7
LLM_MAX_TOKENS=2048
```

**Tracing**:
```env
OTEL_ENABLED=true
OTEL_SERVICE_NAME=rci-agent-negotiation
OTEL_EXPORTER_JAEGER_ENDPOINT=http://localhost:14268/api/traces
```

**Database**:
```env
DATABASE_URL=postgresql+asyncpg://postgres:postgres@localhost:5432/timeshare_negotiation
```

**OpenSearch**:
```env
OPENSEARCH_HOST=localhost
OPENSEARCH_PORT=9200
OPENSEARCH_USER=admin
OPENSEARCH_PASSWORD=admin
```

---

## Key Design Decisions

### 1. Hybrid LLM Strategy
- **Groq** for fast, cost-effective reasoning
- **Gemini** for superior embeddings
- Allows optimization of cost vs. quality

### 2. AI Router Pattern
- Dynamic workflow based on offer quality
- LLM-driven decision making
- Provides feedback loop for continuous improvement

### 3. Vector Search for Substitutions
- Semantic matching beyond keyword search
- Enables "similar destination" recommendations
- Improves user satisfaction with alternatives

### 4. Distributed Tracing
- End-to-end request visibility
- LLM call monitoring
- Performance optimization insights

### 5. LangGraph Orchestration
- Declarative workflow definition
- Built-in state management
- Easy to extend and modify

---

## Performance Characteristics

**Typical Negotiation**:
- Initial offers: 2-3 seconds
- Refinement round: 1-2 seconds
- LLM calls: 500-1500ms (Groq)
- Vector search: 50-100ms
- Database queries: 10-50ms

**Scalability**:
- Async/await throughout
- Connection pooling (DB: 20, max overflow: 10)
- Redis caching for repeated queries
- Horizontal scaling via multiple workers

---

## Security Considerations

1. **API Keys**: Stored in environment variables
2. **CORS**: Configured for specific frontend origin
3. **Input Validation**: Pydantic models
4. **SQL Injection**: Prevented via SQLAlchemy ORM
5. **Rate Limiting**: TODO (recommended: 100 req/min per user)

---

## Future Enhancements

1. **Multi-tenancy**: Support for multiple RCI accounts
2. **Advanced Learning**: Reinforcement learning from user feedback
3. **Real-time Updates**: WebSocket for live negotiation status
4. **Mobile App**: React Native frontend
5. **A/B Testing**: Router strategy experimentation
6. **Cost Optimization**: Dynamic LLM provider selection

---

## Deployment

### Docker Compose Services

```yaml
services:
  postgres:       # Port 5432
  redis:          # Port 6379
  opensearch:     # Port 9200
  opensearch-dashboards: # Port 5601
  minio:          # Port 9000, Console 9001
  jaeger:         # UI Port 16686
```

### Production Checklist

- [ ] Set `APP_ENV=production`
- [ ] Configure proper database credentials
- [ ] Set up SSL/TLS for all services
- [ ] Enable rate limiting
- [ ] Configure log aggregation
- [ ] Set up monitoring alerts
- [ ] Backup strategy for PostgreSQL
- [ ] CDN for frontend assets

---

## Monitoring & Debugging

**Jaeger Traces**:
- View complete request flow
- Identify slow operations
- Debug LLM behavior

**Logs**:
- Structured logging via Python logging
- DEBUG level for development
- INFO/WARNING for production

**Metrics** (TODO):
- Negotiation success rate
- Average rounds to completion
- LLM token usage
- API response times

---

## Testing Strategy

**Unit Tests**:
- Agent logic
- Substitution strategies
- Scoring algorithms

**Integration Tests**:
- End-to-end negotiation flow
- Database operations
- LLM service mocking

**Manual Testing**:
- Frontend UI flows
- Edge cases (no availability, ambiguous requests)
- Performance under load

---

## Glossary

- **Substitution**: Alternative offer parameter (date, destination, unit)
- **Utility Score**: Numerical ranking of offer quality (0-100)
- **Router**: AI component that decides workflow direction
- **Convergence**: Point where offer quality stops improving
- **Span**: Distributed tracing unit representing an operation
- **k-NN**: k-Nearest Neighbors vector search algorithm
