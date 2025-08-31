# System Overview Architecture

## Purpose
High-level system architecture showing the main components and their interactions for the Purple Merit platform.

## Performance Considerations
- JSON-RPC endpoints must respond in < 50ms
- Triage model inference with F1 > 0.95
- Redis TTL semantics for memory management
- CTR improvement tracking for 25% target

## System Architecture

```mermaid
graph TB
    subgraph "Client Layer"
        Web[Web Client]
        Mobile[Mobile App]
        API[API Client]
    end

    subgraph "Load Balancer"
        LB[NGINX Load Balancer]
    end

    subgraph "API Gateway"
        Gateway[Fastify API Gateway]
        Auth[Authentication]
        RateLimit[Rate Limiting]
    end

    subgraph "Application Layer"
        TriageAPI[Triage API]
        EngagementAPI[Engagement API]
        MetricsAPI[Metrics API]
        HealthAPI[Health API]
    end

    subgraph "ML Engine"
        Model[Triage Model<br/>F1 > 0.95]
        Inference[TensorFlow.js<br/>Inference Engine]
        Cache[Model Cache]
    end

    subgraph "Data Layer"
        Redis[(Redis Cache<br/>TTL Semantics)]
        MetricsDB[(Metrics DB)]
        EventStore[(Event Store)]
    end

    subgraph "Monitoring"
        Prometheus[Prometheus]
        Grafana[Grafana]
        Alerts[Alert Manager]
    end

    subgraph "Performance Targets"
        Latency[Latency < 50ms]
        F1Score[F1 Score > 0.95]
        CTR[CTR +25%]
        Memory[TTL Correct]
    end

    Web --> LB
    Mobile --> LB
    API --> LB
    
    LB --> Gateway
    Gateway --> Auth
    Gateway --> RateLimit
    
    Gateway --> TriageAPI
    Gateway --> EngagementAPI
    Gateway --> MetricsAPI
    Gateway --> HealthAPI
    
    TriageAPI --> Model
    Model --> Inference
    Inference --> Cache
    
    TriageAPI --> Redis
    EngagementAPI --> Redis
    MetricsAPI --> MetricsDB
    EngagementAPI --> EventStore
    
    TriageAPI --> Prometheus
    EngagementAPI --> Prometheus
    MetricsAPI --> Prometheus
    
    Prometheus --> Grafana
    Prometheus --> Alerts
    
    Alerts --> Latency
    Alerts --> F1Score
    Alerts --> CTR
    Alerts --> Memory

    classDef api fill:#e1f5fe
    classDef ml fill:#f3e5f5
    classDef data fill:#e8f5e8
    classDef monitor fill:#fff3e0
    classDef target fill:#ffebee

    class TriageAPI,EngagementAPI,MetricsAPI,HealthAPI api
    class Model,Inference,Cache ml
    class Redis,MetricsDB,EventStore data
    class Prometheus,Grafana,Alerts monitor
    class Latency,F1Score,CTR,Memory target
```

## Key Components

### API Layer
- **Fastify Gateway**: High-performance HTTP server
- **Authentication**: JWT-based auth with API keys
- **Rate Limiting**: Prevents abuse and ensures performance

### ML Engine
- **Triage Model**: TensorFlow.js model with F1 > 0.95 requirement
- **Inference Engine**: Optimized for < 50ms response time
- **Model Cache**: Reduces inference latency

### Data Layer
- **Redis Cache**: TTL semantics for memory management
- **Metrics DB**: Stores performance metrics
- **Event Store**: Engagement tracking events

### Monitoring
- **Prometheus**: Metrics collection and alerting
- **Grafana**: Visualization and dashboards
- **Alert Manager**: Performance threshold monitoring

## Data Flow

1. **Request Processing**: Client → Load Balancer → API Gateway
2. **Authentication**: JWT validation and rate limiting
3. **Routing**: Request routed to appropriate API service
4. **ML Inference**: Triage model processes requests
5. **Data Storage**: Results cached in Redis with TTL
6. **Metrics**: Performance data sent to monitoring stack
7. **Response**: Optimized response returned to client

## Performance Monitoring

### Latency Tracking
- End-to-end request timing
- Component-level latency breakdown
- P50, P95, P99 percentile tracking

### ML Model Performance
- F1 score monitoring
- Inference time tracking
- Model accuracy metrics

### Engagement Metrics
- CTR calculation and tracking
- Improvement percentage monitoring
- A/B test performance

### Memory Management
- Redis TTL entry monitoring
- Memory usage tracking
- Cache hit rate analysis
