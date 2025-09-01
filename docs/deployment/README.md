# Deployment Documentation

This directory contains comprehensive deployment documentation for the Marketing Multi-Agent System.

## Overview

The Marketing Multi-Agent System is designed for production deployment with high availability, scalability, and security. This documentation covers all aspects of deployment, from development to production environments.

## Documentation Structure

### Runbooks
- [Production Deployment](./production-deployment.md) - Complete production deployment guide
- [Development Setup](./development-setup.md) - Local development environment setup
- [Staging Deployment](./staging-deployment.md) - Staging environment deployment
- [Monitoring Setup](./monitoring-setup.md) - Monitoring and alerting configuration
- [Backup and Recovery](./backup-recovery.md) - Data backup and disaster recovery
- [Scaling Guide](./scaling-guide.md) - Horizontal and vertical scaling strategies

### Infrastructure
- [Docker Configuration](./docker/) - Containerization setup
- [Kubernetes Manifests](./kubernetes/) - K8s deployment configurations
- [Terraform Scripts](./terraform/) - Infrastructure as Code
- [CI/CD Pipelines](./cicd/) - Continuous integration and deployment

### Operations
- [Incident Response](./incident-response/) - Incident management procedures
- [Maintenance Procedures](./maintenance/) - Regular maintenance tasks
- [Security Hardening](./security/) - Security configuration and hardening
- [Performance Tuning](./performance/) - Performance optimization guide

## Quick Start

### Development Environment
```bash
# Clone the repository
git clone <repository-url>
cd marketing-multi-agent-system

# Install dependencies
pip install -r requirements.txt

# Start the development server
python main.py
```

### Production Deployment
```bash
# Build Docker image
docker build -t marketing-agents .

# Run with Docker Compose
docker-compose up -d

# Or deploy to Kubernetes
kubectl apply -f k8s/
```

## Environment Configuration

### Required Environment Variables
```bash
# Database Configuration
DATABASE_URL=postgresql://user:password@localhost/marketing_db
REDIS_URL=redis://localhost:6379

# Agent Configuration
LEAD_TRIAGE_AGENTS=10
ENGAGEMENT_AGENTS=20
OPTIMIZER_AGENTS=7

# Security
SECRET_KEY=your-secret-key-here
JWT_SECRET=your-jwt-secret

# Monitoring
LOG_LEVEL=INFO
METRICS_ENABLED=true
```

### Configuration Files
- [Docker Compose](./docker/docker-compose.yml) - Local and staging deployment
- [Kubernetes Configs](./kubernetes/) - Production K8s deployment
- [Environment Templates](./env-templates/) - Environment-specific configurations

## Deployment Checklist

### Pre-Deployment
- [ ] Environment variables configured
- [ ] Database migrations completed
- [ ] Security certificates installed
- [ ] Monitoring tools configured
- [ ] Backup procedures tested

### Deployment
- [ ] Health checks passing
- [ ] All agents initialized
- [ ] Memory system operational
- [ ] API endpoints responding
- [ ] WebSocket connections working

### Post-Deployment
- [ ] Load testing completed
- [ ] Monitoring alerts configured
- [ ] Documentation updated
- [ ] Team training completed
- [ ] Rollback procedures tested

## Architecture Overview

### Production Architecture
```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   Load Balancer │    │   API Gateway   │    │   WebSocket     │
│   (NGINX/ALB)   │    │   (FastAPI)     │    │   (FastAPI)     │
└─────────────────┘    └─────────────────┘    └─────────────────┘
         │                       │                       │
         └───────────────────────┼───────────────────────┘
                                 │
         ┌───────────────────────┼───────────────────────┐
         │                       │                       │
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   Agent Pool    │    │   Memory        │    │   Monitoring    │
│   (37 Agents)   │    │   System        │    │   (Prometheus)  │
│                 │    │   (Redis)       │    │                 │
└─────────────────┘    └─────────────────┘    └─────────────────┘
         │                       │                       │
         └───────────────────────┼───────────────────────┘
                                 │
                    ┌─────────────────┐
                    │   Database      │
                    │   (PostgreSQL)  │
                    └─────────────────┘
```

### Scaling Strategy
- **Horizontal Scaling**: Add more agent instances
- **Vertical Scaling**: Increase CPU/memory for agents
- **Database Scaling**: Read replicas and connection pooling
- **Cache Scaling**: Redis cluster for high availability

## Security Considerations

### Network Security
- HTTPS/TLS encryption for all communications
- VPC isolation and security groups
- API rate limiting and DDoS protection
- WebSocket connection security

### Data Security
- Encryption at rest and in transit
- GDPR compliance for data handling
- Regular security audits and penetration testing
- Access control and authentication

### Application Security
- Input validation and sanitization
- SQL injection prevention
- XSS and CSRF protection
- Secure session management

## Monitoring and Alerting

### Key Metrics
- **System Health**: CPU, memory, disk usage
- **Agent Performance**: Response times, success rates
- **API Performance**: Request latency, throughput
- **Memory System**: Redis performance, cache hit rates
- **Business Metrics**: Lead processing, conversion rates

### Alerting Rules
- High CPU/memory usage (>80%)
- Agent failure rate (>5%)
- API response time (>500ms)
- Database connection issues
- Memory system failures

## Support and Maintenance

### Regular Maintenance
- **Daily**: Health checks and monitoring review
- **Weekly**: Performance analysis and optimization
- **Monthly**: Security updates and patches
- **Quarterly**: Capacity planning and scaling review

### Emergency Procedures
- **Incident Response**: 24/7 on-call rotation
- **Escalation Matrix**: Clear escalation procedures
- **Communication Plan**: Stakeholder notification procedures
- **Post-Incident Review**: Root cause analysis and improvements

## Contact Information

- **DevOps Team**: devops@marketing-agents.com
- **Security Team**: security@marketing-agents.com
- **On-Call**: +1-555-0123 (24/7)
- **Documentation**: docs.marketing-agents.com
