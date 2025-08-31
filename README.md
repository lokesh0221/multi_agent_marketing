# Purple Merit

## Project Overview
Purple Merit is a high-performance system designed to deliver exceptional user engagement and system performance metrics.

## Repository Structure
- `main` - Production-ready code
- `dev` - Development integration branch
- `feature/*` - Feature development branches

## Acceptance Criteria

### Performance Metrics
- **Triage Model**: F1 Score > 0.95
- **Engagement Uplift**: CTR improvement of 25%
- **System Latency**: < 50ms for JSON-RPC endpoints
- **Memory Management**: TTL semantics correctly implemented

### Quality Gates
- All tests passing
- Code coverage > 90%
- Security scan clean
- Performance benchmarks met

## Quick Start
```bash
# Clone the repository
git clone <repository-url>

# Install dependencies
npm install

# Run tests
npm test

# Start development server
npm run dev
```

## Documentation
- [Architecture Decision Records](./docs/adrs/)
- [API Documentation](./docs/openapi/)
- [Runbooks](./docs/runbooks/)
- [System Diagrams](./docs/diagrams/)

## Contributing
1. Create feature branch from `dev`
2. Implement changes with tests
3. Submit PR to `dev` branch
4. Code review and approval required
5. Merge to `main` via release process
