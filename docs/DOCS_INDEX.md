# Documentation Index

## Core Documentation

### [README.md](README.md)
**Quick overview and getting started guide**
- System overview with hybrid LLM setup
- Quick start instructions
- Project structure
- API endpoints
- Agent descriptions

### [ARCHITECTURE.md](ARCHITECTURE.md)
**Comprehensive system architecture**
- All 7 system layers in detail
- Data flow diagrams
- LLM service configuration (Groq + Gemini)
- Distributed tracing with Jaeger
- AI router workflow
- Vector search implementation
- Design decisions and rationale
- Performance characteristics
- Security considerations

### [QUICKREF.md](QUICKREF.md)
**Quick reference for common tasks**
- Starting negotiations (curl examples)
- Environment setup
- Docker service management
- Running the application
- Viewing traces in Jaeger
- Database operations
- Testing commands
- Debugging tips
- Common issues and solutions
- Performance tuning
- Production deployment checklist

### [QUICKSTART.md](QUICKSTART.md)
**Step-by-step setup guide**
- Detailed installation instructions
- Service configuration
- First negotiation walkthrough

---

## Feature-Specific Documentation

### [router_feedback_integration.md](router_feedback_integration.md)
**AI Router implementation details**
- Router decision logic
- Feedback loop mechanism
- Strategy selection

### [weight_optimization.md](weight_optimization.md)
**Valuation scoring system**
- Utility score calculation
- Component weights
- Optimization strategies

### [log_analysis.md](log_analysis.md)
**System logging and analysis**
- Log structure
- Analysis techniques
- Debugging workflows

---

## Tracing Documentation

### [walkthrough.md](file:///C:/Users/aloks/.gemini/antigravity/brain/9312a29a-fa5e-4040-aca0-aa7a23db85c5/walkthrough.md)
**Distributed tracing implementation walkthrough**
- Tracing infrastructure setup
- Instrumented components
- Span attributes
- Jaeger UI usage
- Troubleshooting

---

## Development Documentation

### [SETUP.md](SETUP.md)
**Development environment setup**
- Prerequisites
- Installation steps
- Configuration

### Frontend Documentation
- [frontend/README.md](frontend/README.md) - React app setup and structure

---

## Key Concepts

### Hybrid LLM Strategy
The system uses two LLM providers for optimal performance:
- **Groq (Llama 3.3 70B)** - Fast reasoning, router decisions, explanations
- **Gemini (text-embedding-004)** - Superior embeddings for vector search

### AI Router
Intelligent workflow orchestration that analyzes offer quality and decides:
- **Refine** (score < 70) - Try different substitution strategies
- **Finalize** (score ≥ 70) - Proceed to explanation
- **Ask User** - Request clarification for ambiguous requests

### 7 Substitution Strategies
1. **Date Flexibility** - ±3/7 days from requested dates
2. **Similar Destinations** - Vector search for semantic matches
3. **Unit Variations** - Upgrades/downgrades (Studio ↔ 1BR ↔ 2BR ↔ 3BR)
4. **Points/Cash Mix** - Hybrid payment options
5. **Perk Bundles** - Added value (dining credits, etc.)
6. **Fee Waivers** - Guest certificate fee removal
7. **Duration Changes** - 5-night vs 7-night stays

### Distributed Tracing
Full request visibility using OpenTelemetry and Jaeger:
- Trace every API request end-to-end
- Monitor LLM calls (provider, model, tokens)
- Track workflow decisions
- Identify performance bottlenecks
- Debug issues in production

---

## Quick Links

**Local Services**:
- API Server: http://localhost:8000
- API Docs: http://localhost:8000/docs
- Frontend: http://localhost:5173
- Jaeger UI: http://localhost:16686
- OpenSearch Dashboards: http://localhost:5601
- MinIO Console: http://localhost:9001

**Key Files**:
- Configuration: `src/config.py`
- Tracing: `src/tracing.py`
- Broker Agent: `src/agents/broker_agent.py`
- Resort Agent: `src/agents/resort_agent.py`
- LLM Service: `src/services/llm_service.py`

---

## Getting Help

1. Check [QUICKREF.md](QUICKREF.md) for common commands
2. Review [ARCHITECTURE.md](ARCHITECTURE.md) for system understanding
3. Check Jaeger traces for debugging: http://localhost:16686
4. Review logs for error messages
5. Consult API docs: http://localhost:8000/docs

---

## Recent Updates

### 2026-01-12
- ✅ Implemented distributed tracing with OpenTelemetry + Jaeger
- ✅ Added hybrid LLM setup (Groq for reasoning, Gemini for embeddings)
- ✅ Fixed AsyncOpenSearch import issues
- ✅ Updated all architecture documentation
- ✅ Created comprehensive quick reference guide
- ✅ Removed vendor-specific branding from documentation
