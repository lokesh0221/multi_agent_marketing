# [ADR-001] Technology Stack Selection

## Status
Accepted

## Context
Purple Merit requires a high-performance system capable of handling:
- JSON-RPC endpoints with < 50ms latency
- Complex triage model with F1 > 0.95
- High-throughput engagement tracking
- Memory-efficient TTL semantics

## Decision
We will use the following technology stack:

### Backend
- **Runtime**: Node.js with TypeScript
- **Framework**: Fastify (for high-performance HTTP server)
- **Database**: Redis (for caching and TTL semantics)
- **ML Framework**: TensorFlow.js (for triage model inference)
- **Testing**: Jest with supertest for API testing

### Frontend
- **Framework**: React with TypeScript
- **State Management**: Zustand (lightweight and performant)
- **UI Library**: Tailwind CSS with Headless UI
- **Testing**: React Testing Library + Jest

### Infrastructure
- **Containerization**: Docker
- **Orchestration**: Kubernetes
- **Monitoring**: Prometheus + Grafana
- **Logging**: Winston with structured logging

## Consequences

### Positive
- Fastify provides excellent performance for JSON-RPC endpoints
- Redis TTL semantics are well-understood and reliable
- TensorFlow.js enables client-side ML inference
- TypeScript provides type safety across the stack

### Negative
- Learning curve for TensorFlow.js integration
- Redis requires careful memory management
- Fastify ecosystem is smaller than Express

## References
- [Fastify Performance Benchmarks](https://www.fastify.io/benchmarks/)
- [Redis TTL Documentation](https://redis.io/commands/ttl)
- [TensorFlow.js Performance Guide](https://www.tensorflow.org/js/guide/performance)
