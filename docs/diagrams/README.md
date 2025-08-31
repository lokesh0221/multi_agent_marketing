# System Diagrams

This directory contains system architecture and component diagrams for the Purple Merit project.

## Diagram Categories

### Architecture Diagrams
- [System Overview](./architecture/system-overview.md)
- [Component Architecture](./architecture/component-architecture.md)
- [Data Flow](./architecture/data-flow.md)
- [Deployment Architecture](./architecture/deployment-architecture.md)

### Performance Diagrams
- [Latency Analysis](./performance/latency-analysis.md)
- [Memory Management](./performance/memory-management.md)
- [TTL Semantics](./performance/ttl-semantics.md)
- [Load Balancing](./performance/load-balancing.md)

### ML Model Diagrams
- [Triage Model Pipeline](./ml/triage-pipeline.md)
- [Model Training Flow](./ml/training-flow.md)
- [Inference Architecture](./ml/inference-architecture.md)
- [F1 Score Monitoring](./ml/f1-monitoring.md)

### Engagement Tracking
- [User Journey](./engagement/user-journey.md)
- [CTR Measurement](./engagement/ctr-measurement.md)
- [Event Tracking](./engagement/event-tracking.md)
- [A/B Testing](./engagement/ab-testing.md)

## Diagram Standards

### Format
- Use Mermaid for all diagrams
- Include both source code and rendered images
- Version control all diagram changes

### Naming Convention
- Use kebab-case for filenames
- Include category prefix (e.g., `arch-`, `perf-`, `ml-`)
- Add version suffix for major changes

### Documentation
Each diagram should include:
- Purpose and scope
- Key components
- Performance considerations
- Related acceptance criteria

## Quick Reference

### Performance Targets
- **Latency**: < 50ms for JSON-RPC
- **F1 Score**: > 0.95 for triage model
- **CTR Improvement**: 25% target
- **Memory TTL**: Correct semantics

### Key Components
- Fastify API Server
- Redis Cache with TTL
- TensorFlow.js ML Engine
- Prometheus Monitoring
- Grafana Dashboards

## Tools
- **Mermaid**: Diagram creation
- **Draw.io**: Complex diagrams
- **PlantUML**: Sequence diagrams
- **D3.js**: Interactive visualizations

## Maintenance
- Update diagrams with code changes
- Review quarterly for accuracy
- Include in code review process
- Version control all changes
