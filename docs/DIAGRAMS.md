# System Architecture Diagrams

This document provides visual representations of the Timeshare Exchange Negotiation System architecture using Mermaid diagrams.

---

## Table of Contents

1. [High-Level System Architecture](#high-level-system-architecture)
2. [Agent Workflow](#agent-workflow)
3. [Data Flow](#data-flow)
4. [LLM Service Architecture](#llm-service-architecture)
5. [Database Schema](#database-schema)
6. [Distributed Tracing Flow](#distributed-tracing-flow)
7. [Deployment Architecture](#deployment-architecture)

---

## High-Level System Architecture

```mermaid
graph TB
    subgraph "User Layer"
        UI[React Frontend]
    end
    
    subgraph "API Layer"
        API[FastAPI Server]
        CORS[CORS Middleware]
        TRACE[Tracing Middleware]
    end
    
    subgraph "Agent Layer"
        BROKER[ExchangeBrokerAgent<br/>Orchestrator]
        TRAVELER[TravelerAgent<br/>Parser]
        RESORT[ResortAgent<br/>Generator]
        VALUATION[ValuationAgent<br/>Scorer]
        REASONING[ReasoningTraceAgent<br/>Explainer]
    end
    
    subgraph "LLM Layer"
        GROQ[Groq API<br/>Llama 3.3 70B<br/>Reasoning]
        GEMINI[Gemini API<br/>text-embedding-004<br/>Embeddings]
    end
    
    subgraph "Integration Layer"
        EXCHANGE[Exchange API Client]
        AVAIL[AvailabilityAPI]
        PRICE[PricingAPI]
        POINTS[PointsAPI]
        BOOK[BookingAPI]
    end
    
    subgraph "Data Layer"
        PG[(PostgreSQL<br/>Resorts & Availability)]
        OS[(OpenSearch<br/>Vector Search)]
        REDIS[(Redis<br/>Cache)]
        MINIO[(MinIO<br/>Storage)]
    end
    
    subgraph "Observability Layer"
        JAEGER[Jaeger<br/>Distributed Tracing]
        OTEL[OpenTelemetry<br/>Instrumentation]
    end
    
    UI --> API
    API --> CORS
    CORS --> TRACE
    TRACE --> BROKER
    
    BROKER --> TRAVELER
    BROKER --> RESORT
    BROKER --> VALUATION
    BROKER --> REASONING
    
    TRAVELER --> GROQ
    RESORT --> GROQ
    RESORT --> GEMINI
    VALUATION --> GROQ
    REASONING --> GROQ
    
    RESORT --> EXCHANGE
    EXCHANGE --> AVAIL
    EXCHANGE --> PRICE
    EXCHANGE --> POINTS
    EXCHANGE --> BOOK
    
    AVAIL --> PG
    PRICE --> PG
    RESORT --> OS
    API --> REDIS
    
    TRACE --> OTEL
    OTEL --> JAEGER
    
    style BROKER fill:#4CAF50
    style GROQ fill:#FF9800
    style GEMINI fill:#2196F3
    style JAEGER fill:#9C27B0
```

---

## Agent Workflow

### LangGraph State Machine

```mermaid
stateDiagram-v2
    [*] --> QueryRCI: Start Negotiation
    
    QueryRCI --> GenerateOffers: Query Complete
    GenerateOffers --> EvaluateOffers: Offers Generated
    EvaluateOffers --> Router: Offers Scored
    
    Router --> GenerateOffers: Refine (Score < 70)
    Router --> ExplainOffers: Finalize (Score ≥ 70)
    Router --> [*]: Ask User (Ambiguous)
    
    ExplainOffers --> CheckConvergence: Explanations Ready
    
    CheckConvergence --> GenerateOffers: Continue (Round < Max)
    CheckConvergence --> [*]: End (Converged/Max Rounds)
    
    note right of Router
        AI Router Decision Logic:
        - Score < 70: Refine strategy
        - Score ≥ 70: Finalize offers
        - Ambiguous: Ask user
    end note
    
    note right of GenerateOffers
        7 Substitution Strategies:
        1. Date flexibility
        2. Similar destinations
        3. Unit variations
        4. Points/cash mix
        5. Perk bundles
        6. Fee waivers
        7. Duration changes
    end note
```

### Detailed Agent Interaction

```mermaid
sequenceDiagram
    participant User
    participant API
    participant Broker as ExchangeBrokerAgent
    participant Traveler as TravelerAgent
    participant Resort as ResortAgent
    participant Valuation as ValuationAgent
    participant Router as AI Router
    participant Reasoning as ReasoningTraceAgent
    participant LLM as Groq/Gemini
    participant DB as Database
    
    User->>API: POST /negotiations/start
    API->>Broker: start_negotiation()
    
    Broker->>Traveler: parse_request()
    Traveler->>LLM: Extract preferences (Groq)
    LLM-->>Traveler: Structured preferences
    Traveler-->>Broker: TravelerPreferences
    
    loop Negotiation Rounds (max 5)
        Broker->>Resort: generate_offers()
        Resort->>DB: Query availability
        Resort->>LLM: Get embeddings (Gemini)
        Resort->>DB: Vector search
        Resort->>LLM: Select strategies (Groq)
        Resort-->>Broker: List[Offer]
        
        Broker->>Valuation: score_offers()
        Valuation->>LLM: Calculate utility (Groq)
        Valuation-->>Broker: Ranked offers
        
        Broker->>Router: evaluate_quality()
        Router->>LLM: Analyze scores (Groq)
        
        alt Score < 70
            Router-->>Broker: Refine with directive
            Note over Broker: Loop continues
        else Score ≥ 70
            Router-->>Broker: Finalize
            Broker->>Reasoning: generate_explanation()
            Reasoning->>LLM: Create reasoning (Groq)
            Reasoning-->>Broker: Explanations
            Note over Broker: Exit loop
        else Ambiguous
            Router-->>Broker: Ask user
            Note over Broker: Exit loop
        end
    end
    
    Broker-->>API: NegotiationResult
    API-->>User: Ranked offers + explanations
```

---

## Data Flow

### Request Processing Flow

```mermaid
flowchart TD
    START([User Request]) --> PARSE{Natural Language?}
    
    PARSE -->|Yes| NLP[TravelerAgent<br/>Parse NL Request]
    PARSE -->|No| STRUCT[Structured Input]
    
    NLP --> PREF[Extract Preferences]
    STRUCT --> PREF
    
    PREF --> QUERY[Query Exchange API]
    QUERY --> DB[(Database<br/>PostgreSQL)]
    DB --> BASE[Base Offers]
    
    BASE --> STRAT{LLM Enabled?}
    STRAT -->|Yes| SELECT[Select Strategies<br/>via LLM]
    STRAT -->|No| DEFAULT[Default Strategies]
    
    SELECT --> SUB[Generate Substitutions]
    DEFAULT --> SUB
    
    SUB --> VEC[Vector Search<br/>OpenSearch]
    VEC --> EMBED[Gemini Embeddings]
    EMBED --> SIMILAR[Similar Resorts]
    
    SIMILAR --> COMBINE[Combine Offers]
    BASE --> COMBINE
    
    COMBINE --> SCORE[Valuation Agent<br/>Score & Rank]
    SCORE --> ROUTER{AI Router<br/>Evaluate Quality}
    
    ROUTER -->|Score < 70| DIRECTIVE[Generate Directive]
    DIRECTIVE --> REFINE[Refine Strategy]
    REFINE --> QUERY
    
    ROUTER -->|Score ≥ 70| EXPLAIN[Generate Explanations]
    ROUTER -->|Ambiguous| ASK[Ask User]
    
    EXPLAIN --> RESULT[Return Results]
    ASK --> RESULT
    
    RESULT --> END([Response to User])
    
    style ROUTER fill:#FF9800
    style VEC fill:#2196F3
    style SCORE fill:#4CAF50
```

### Vector Search Flow

```mermaid
flowchart LR
    subgraph Input
        REQ[User Request:<br/>"Beach resort in Florida"]
    end
    
    subgraph "Semantic Processing"
        QUERY[Construct Query:<br/>"Resorts similar to Florida<br/>good for beach vacation"]
        EMBED[Gemini API<br/>Generate Embedding]
        VECTOR[384-dim Vector]
    end
    
    subgraph "OpenSearch"
        KNN[k-NN Search<br/>Cosine Similarity]
        INDEX[(resort_embeddings<br/>Index)]
        RESULTS[Top K Resort IDs]
    end
    
    subgraph "Availability Check"
        AVAIL[Query Availability<br/>for Resort IDs]
        PG[(PostgreSQL)]
        OFFERS[Available Offers]
    end
    
    subgraph Output
        SUB[Create Substitution<br/>DESTINATION_SIMILAR]
    end
    
    REQ --> QUERY
    QUERY --> EMBED
    EMBED --> VECTOR
    VECTOR --> KNN
    KNN --> INDEX
    INDEX --> RESULTS
    RESULTS --> AVAIL
    AVAIL --> PG
    PG --> OFFERS
    OFFERS --> SUB
    
    style EMBED fill:#2196F3
    style KNN fill:#4CAF50
```

---

## LLM Service Architecture

### Hybrid LLM Strategy

```mermaid
graph TB
    subgraph "LLM Service"
        SERVICE[get_llm_service]
        PROVIDER{Provider}
    end
    
    subgraph "Groq (Fast Reasoning)"
        GROQ_CLIENT[Groq Client]
        GROQ_MODEL[llama-3.3-70b-versatile]
        
        GROQ_GEN[generate<br/>Text Generation]
        GROQ_STRUCT[generate_structured<br/>JSON Output]
    end
    
    subgraph "Gemini (Embeddings)"
        GEMINI_CLIENT[Gemini Client]
        GEMINI_MODEL[text-embedding-004]
        
        GEMINI_EMBED[get_embedding<br/>Vector Generation]
    end
    
    subgraph "Use Cases"
        ROUTER[Router Decisions]
        STRAT[Strategy Selection]
        EXPLAIN[Explanations]
        PARSE[Request Parsing]
        VECTOR[Vector Search]
    end
    
    SERVICE --> PROVIDER
    PROVIDER -->|Groq| GROQ_CLIENT
    PROVIDER -->|Gemini| GEMINI_CLIENT
    
    GROQ_CLIENT --> GROQ_MODEL
    GROQ_MODEL --> GROQ_GEN
    GROQ_MODEL --> GROQ_STRUCT
    
    GEMINI_CLIENT --> GEMINI_MODEL
    GEMINI_MODEL --> GEMINI_EMBED
    
    GROQ_GEN --> ROUTER
    GROQ_GEN --> STRAT
    GROQ_GEN --> EXPLAIN
    GROQ_STRUCT --> PARSE
    
    GEMINI_EMBED --> VECTOR
    
    style GROQ_CLIENT fill:#FF9800
    style GEMINI_CLIENT fill:#2196F3
```

### LLM Call Tracing

```mermaid
sequenceDiagram
    participant Agent
    participant LLMService
    participant Tracer as OpenTelemetry
    participant Provider as Groq/Gemini
    participant Jaeger
    
    Agent->>LLMService: generate(prompt)
    LLMService->>Tracer: Start span "LLMService.generate"
    
    Tracer->>Tracer: Add attributes:<br/>- llm.provider<br/>- llm.model<br/>- llm.temperature<br/>- llm.prompt_length
    
    LLMService->>Provider: API call
    Provider-->>LLMService: Response
    
    LLMService->>Tracer: Add attributes:<br/>- llm.response_length<br/>- llm.latency
    
    Tracer->>Jaeger: Export span
    Tracer-->>LLMService: Span complete
    
    LLMService-->>Agent: Generated text
    
    Note over Jaeger: Span visible in UI<br/>with all attributes
```

---

## Database Schema

### PostgreSQL Tables

```mermaid
erDiagram
    RESORTS ||--o{ RESORT_AVAILABILITY : has
    RESORTS ||--o{ RESORT_PRICING : has
    RESORTS {
        uuid id PK
        string resort_id UK
        string name
        string location
        string country
        string city
        text description
        jsonb amenities
        jsonb unit_types
        string vacation_type
        float rating
        jsonb images
        timestamp created_at
        timestamp updated_at
    }
    
    RESORT_AVAILABILITY {
        uuid id PK
        uuid resort_id FK
        date check_in_date
        date check_out_date
        string unit_type
        int available_units
        timestamp created_at
    }
    
    RESORT_PRICING {
        uuid id PK
        uuid resort_id FK
        date check_in_date
        date check_out_date
        string unit_type
        int points_cost
        decimal cash_cost
        decimal exchange_fee
        decimal guest_cert_fee
        timestamp created_at
    }
    
    TRAVELER_PROFILES ||--o{ NEGOTIATION_HISTORY : creates
    TRAVELER_PROFILES {
        uuid id PK
        string traveler_id UK
        jsonb preferences
        jsonb past_selections
        jsonb feedback_history
        timestamp created_at
        timestamp updated_at
    }
    
    NEGOTIATION_HISTORY {
        uuid id PK
        string negotiation_id UK
        uuid traveler_id FK
        jsonb preferences
        jsonb offers
        string selected_offer_id
        int rounds
        float final_score
        string status
        timestamp created_at
        timestamp completed_at
    }
```

### OpenSearch Indices

```mermaid
graph TB
    subgraph "OpenSearch Cluster"
        subgraph "resort_embeddings Index"
            RE_DOC[Document]
            RE_FIELDS["Fields:<br/>- resort_id (keyword)<br/>- name (text)<br/>- location (text)<br/>- description (text)<br/>- amenities (keyword)<br/>- vacation_type (keyword)<br/>- embedding (knn_vector, 384-dim)"]
            RE_DOC --> RE_FIELDS
        end
        
        subgraph "traveler_profiles Index"
            TP_DOC[Document]
            TP_FIELDS["Fields:<br/>- traveler_id (keyword)<br/>- preferences (object)<br/>- past_selections (keyword)<br/>- feedback_summary (text)"]
            TP_DOC --> TP_FIELDS
        end
        
        subgraph "negotiation_memory Index"
            NM_DOC[Document]
            NM_FIELDS["Fields:<br/>- negotiation_id (keyword)<br/>- traveler_id (keyword)<br/>- preferences (object)<br/>- offers (object)<br/>- utility_improvement (float)"]
            NM_DOC --> NM_FIELDS
        end
        
        subgraph "reasoning_traces Index"
            RT_DOC[Document]
            RT_FIELDS["Fields:<br/>- trace_id (keyword)<br/>- negotiation_id (keyword)<br/>- agent_name (keyword)<br/>- decision_point (text)<br/>- reasoning (text)"]
            RT_DOC --> RT_FIELDS
        end
    end
    
    style RE_DOC fill:#4CAF50
    style TP_DOC fill:#2196F3
    style NM_DOC fill:#FF9800
    style RT_DOC fill:#9C27B0
```

---

## Distributed Tracing Flow

### Trace Hierarchy

```mermaid
graph TD
    ROOT["POST /api/v1/negotiations/start<br/>(Root Span)"]
    
    ROOT --> BROKER["ExchangeBrokerAgent.start_negotiation"]
    
    BROKER --> QUERY["ExchangeBrokerAgent.query_rci_node"]
    BROKER --> GEN["ExchangeBrokerAgent.generate_offers_node"]
    BROKER --> EVAL["ExchangeBrokerAgent.evaluate_offers_node"]
    BROKER --> ROUTE["ExchangeBrokerAgent.router_node"]
    BROKER --> EXPLAIN["ExchangeBrokerAgent.explain_offers_node"]
    
    GEN --> AVAIL["AvailabilityAPI.search_resorts"]
    AVAIL --> SQL1["SQLAlchemy: SELECT resorts"]
    AVAIL --> SQL2["SQLAlchemy: SELECT availability"]
    
    GEN --> EMBED["LLMService.get_embedding"]
    EMBED --> GEMINI["Gemini API Call"]
    
    GEN --> SEARCH["OpenSearch: k-NN Search"]
    
    ROUTE --> LLM1["LLMService.generate<br/>(Router Decision)"]
    LLM1 --> GROQ1["Groq API Call"]
    
    EXPLAIN --> LLM2["LLMService.generate<br/>(Explanation)"]
    LLM2 --> GROQ2["Groq API Call"]
    
    style ROOT fill:#9C27B0
    style BROKER fill:#4CAF50
    style EMBED fill:#2196F3
    style LLM1 fill:#FF9800
    style LLM2 fill:#FF9800
```

### Span Attributes Example

```mermaid
graph LR
    subgraph "Span: LLMService.generate"
        ATTR["Attributes:<br/>- llm.provider: groq<br/>- llm.model: llama-3.3-70b-versatile<br/>- llm.temperature: 0.7<br/>- llm.max_tokens: 2048<br/>- llm.prompt_length: 1234<br/>- llm.response_length: 567<br/>- llm.latency_ms: 850"]
    end
    
    subgraph "Span: ExchangeBrokerAgent.router_node"
        ROUTER_ATTR["Attributes:<br/>- negotiation.id: uuid<br/>- negotiation.round: 2<br/>- offers.count: 5<br/>- offers.best_score: 75<br/>- router.decision: finalize<br/>- router.directive: Proceed<br/>- router.method: llm"]
    end
    
    subgraph "Span: AvailabilityAPI.search_resorts"
        API_ATTR["Attributes:<br/>- rci.destination: Florida<br/>- rci.check_in: 2026-03-15<br/>- rci.check_out: 2026-03-22<br/>- rci.unit_type: 2BR<br/>- rci.results_count: 12"]
    end
    
    style ATTR fill:#FF9800
    style ROUTER_ATTR fill:#4CAF50
    style API_ATTR fill:#2196F3
```

---

## Deployment Architecture

### Docker Compose Services

```mermaid
graph TB
    subgraph "Application"
        API[FastAPI Server<br/>Port 8000]
        FRONTEND[React Frontend<br/>Port 5173]
    end
    
    subgraph "Data Services"
        PG[PostgreSQL<br/>Port 5432]
        REDIS[Redis<br/>Port 6379]
        OS[OpenSearch<br/>Port 9200]
        OSDASH[OpenSearch Dashboards<br/>Port 5601]
        MINIO[MinIO<br/>Port 9000/9001]
    end
    
    subgraph "Observability"
        JAEGER[Jaeger<br/>UI: 16686<br/>Collector: 14268]
    end
    
    subgraph "External Services"
        GROQ_EXT[Groq API<br/>api.groq.com]
        GEMINI_EXT[Gemini API<br/>generativelanguage.googleapis.com]
    end
    
    FRONTEND --> API
    API --> PG
    API --> REDIS
    API --> OS
    API --> MINIO
    API --> JAEGER
    API --> GROQ_EXT
    API --> GEMINI_EXT
    
    OS --> OSDASH
    
    style API fill:#4CAF50
    style FRONTEND fill:#2196F3
    style JAEGER fill:#9C27B0
```

### Production Deployment

```mermaid
graph TB
    subgraph "Load Balancer"
        LB[Nginx/ALB]
    end
    
    subgraph "Application Tier"
        API1[FastAPI Instance 1]
        API2[FastAPI Instance 2]
        API3[FastAPI Instance 3]
    end
    
    subgraph "Data Tier"
        PG_PRIMARY[(PostgreSQL Primary)]
        PG_REPLICA[(PostgreSQL Replica)]
        
        REDIS_CLUSTER[Redis Cluster]
        
        OS_NODE1[OpenSearch Node 1]
        OS_NODE2[OpenSearch Node 2]
        OS_NODE3[OpenSearch Node 3]
    end
    
    subgraph "Observability"
        JAEGER_COLLECTOR[Jaeger Collector]
        JAEGER_QUERY[Jaeger Query]
        JAEGER_STORAGE[(Jaeger Storage)]
    end
    
    LB --> API1
    LB --> API2
    LB --> API3
    
    API1 --> PG_PRIMARY
    API2 --> PG_PRIMARY
    API3 --> PG_PRIMARY
    
    PG_PRIMARY --> PG_REPLICA
    
    API1 --> REDIS_CLUSTER
    API2 --> REDIS_CLUSTER
    API3 --> REDIS_CLUSTER
    
    API1 --> OS_NODE1
    API2 --> OS_NODE2
    API3 --> OS_NODE3
    
    API1 --> JAEGER_COLLECTOR
    API2 --> JAEGER_COLLECTOR
    API3 --> JAEGER_COLLECTOR
    
    JAEGER_COLLECTOR --> JAEGER_STORAGE
    JAEGER_QUERY --> JAEGER_STORAGE
    
    style LB fill:#9C27B0
    style PG_PRIMARY fill:#4CAF50
    style JAEGER_COLLECTOR fill:#FF9800
```

---

## Component Interaction Matrix

| Component | PostgreSQL | OpenSearch | Redis | Groq | Gemini | Jaeger |
|-----------|-----------|------------|-------|------|--------|--------|
| **ExchangeBrokerAgent** | - | - | - | ✓ | - | ✓ |
| **TravelerAgent** | - | - | - | ✓ | - | ✓ |
| **ResortAgent** | ✓ | ✓ | - | ✓ | ✓ | ✓ |
| **ValuationAgent** | - | - | - | ✓ | - | ✓ |
| **ReasoningTraceAgent** | - | ✓ | - | ✓ | - | ✓ |
| **AvailabilityAPI** | ✓ | - | ✓ | - | - | ✓ |
| **PricingAPI** | ✓ | - | ✓ | - | - | ✓ |
| **LLMService** | - | - | - | ✓ | ✓ | ✓ |

---

## Performance Characteristics

```mermaid
gantt
    title Typical Negotiation Timeline
    dateFormat X
    axisFormat %L ms
    
    section API Layer
    Request validation    :0, 10
    
    section Parsing
    NL parsing (LLM)     :10, 800
    
    section Query
    Database query       :810, 50
    Vector search        :860, 100
    
    section Generation
    Strategy selection   :960, 500
    Offer generation     :1460, 200
    
    section Evaluation
    Scoring (LLM)        :1660, 600
    
    section Router
    Router decision      :2260, 400
    
    section Explanation
    Generate explanation :2660, 800
    
    section Response
    Format response      :3460, 40
```

---

## Security Architecture

```mermaid
flowchart TD
    USER[User] --> HTTPS{HTTPS/TLS}
    HTTPS --> CORS[CORS Validation]
    CORS --> AUTH[Authentication<br/>JWT Token]
    AUTH --> AUTHZ[Authorization<br/>Role Check]
    
    AUTHZ --> API[API Endpoints]
    
    API --> ENV[Environment Variables<br/>API Keys]
    ENV --> GROQ[Groq API]
    ENV --> GEMINI[Gemini API]
    
    API --> SQLALCHEMY[SQLAlchemy ORM<br/>SQL Injection Prevention]
    SQLALCHEMY --> PG[(PostgreSQL<br/>Encrypted at Rest)]
    
    API --> REDIS_CONN[Redis Connection<br/>Password Protected]
    REDIS_CONN --> REDIS[(Redis)]
    
    API --> OS_CONN[OpenSearch Connection<br/>HTTP Auth]
    OS_CONN --> OS[(OpenSearch)]
    
    style HTTPS fill:#4CAF50
    style AUTH fill:#FF9800
    style ENV fill:#9C27B0
```

---

## Monitoring & Alerting

```mermaid
graph TB
    subgraph "Application Metrics"
        API_METRICS[API Response Times<br/>Request Counts<br/>Error Rates]
        LLM_METRICS[LLM Call Latency<br/>Token Usage<br/>Provider Errors]
        DB_METRICS[Query Performance<br/>Connection Pool<br/>Slow Queries]
    end
    
    subgraph "Infrastructure Metrics"
        CPU[CPU Usage]
        MEM[Memory Usage]
        DISK[Disk I/O]
        NET[Network Traffic]
    end
    
    subgraph "Business Metrics"
        NEG_SUCCESS[Negotiation Success Rate]
        AVG_ROUNDS[Average Rounds]
        USER_SAT[User Satisfaction]
    end
    
    subgraph "Observability Stack"
        JAEGER_UI[Jaeger UI<br/>Distributed Traces]
        LOGS[Log Aggregation<br/>ELK/CloudWatch]
        METRICS_DB[(Metrics Database<br/>Prometheus)]
        DASHBOARD[Grafana Dashboards]
    end
    
    subgraph "Alerting"
        ALERTS[Alert Manager]
        SLACK[Slack Notifications]
        PAGER[PagerDuty]
    end
    
    API_METRICS --> JAEGER_UI
    LLM_METRICS --> JAEGER_UI
    DB_METRICS --> JAEGER_UI
    
    API_METRICS --> METRICS_DB
    CPU --> METRICS_DB
    MEM --> METRICS_DB
    DISK --> METRICS_DB
    NET --> METRICS_DB
    
    NEG_SUCCESS --> METRICS_DB
    AVG_ROUNDS --> METRICS_DB
    USER_SAT --> METRICS_DB
    
    METRICS_DB --> DASHBOARD
    JAEGER_UI --> DASHBOARD
    LOGS --> DASHBOARD
    
    METRICS_DB --> ALERTS
    ALERTS --> SLACK
    ALERTS --> PAGER
    
    style JAEGER_UI fill:#9C27B0
    style ALERTS fill:#FF5722
```

---

## Summary

This architecture provides:

- **Scalability**: Horizontal scaling of API servers, distributed data stores
- **Observability**: Full distributed tracing with OpenTelemetry + Jaeger
- **Performance**: Hybrid LLM strategy optimizes cost vs. quality
- **Flexibility**: Modular agent design allows easy extension
- **Reliability**: Graceful degradation, caching, connection pooling
- **Security**: Environment-based secrets, SQL injection prevention, CORS

For implementation details, see [ARCHITECTURE.md](ARCHITECTURE.md).
