# Production Deployment Runbook

## Overview

This runbook provides step-by-step instructions for deploying the Marketing Multi-Agent System to production. It covers all aspects of the deployment process, from infrastructure setup to post-deployment verification.

## Prerequisites

### Infrastructure Requirements
- **Kubernetes Cluster**: v1.24+ with 8+ nodes
- **Load Balancer**: NGINX or AWS ALB
- **Database**: PostgreSQL 14+ with 100GB+ storage
- **Cache**: Redis 6+ cluster with 50GB+ memory
- **Monitoring**: Prometheus + Grafana stack
- **Logging**: ELK stack or similar

### Software Requirements
- **Docker**: 20.10+
- **kubectl**: v1.24+
- **Helm**: v3.8+
- **Terraform**: v1.3+ (for infrastructure)

### Team Requirements
- **DevOps Engineer**: Infrastructure setup and deployment
- **Backend Developer**: Application configuration
- **Security Engineer**: Security review and compliance
- **QA Engineer**: Testing and validation

## Pre-Deployment Checklist

### Infrastructure Setup
- [ ] Kubernetes cluster provisioned and configured
- [ ] Load balancer configured with SSL certificates
- [ ] Database cluster provisioned with backups
- [ ] Redis cluster configured with persistence
- [ ] Monitoring stack deployed and configured
- [ ] Logging infrastructure operational
- [ ] Network policies and security groups configured
- [ ] SSL certificates installed and validated

### Application Preparation
- [ ] Docker images built and pushed to registry
- [ ] Environment variables documented and validated
- [ ] Configuration files reviewed and approved
- [ ] Database migrations prepared and tested
- [ ] Security scan completed and issues resolved
- [ ] Performance testing completed
- [ ] Rollback procedures documented and tested

### Team Preparation
- [ ] Deployment team assembled and briefed
- [ ] Communication channels established
- [ ] Monitoring dashboards configured
- [ ] Alerting rules configured
- [ ] Emergency contacts documented
- [ ] Rollback procedures rehearsed

## Deployment Steps

### Phase 1: Infrastructure Deployment

#### Step 1: Deploy Database
```bash
# Deploy PostgreSQL cluster
kubectl apply -f k8s/database/postgresql.yaml

# Verify database deployment
kubectl get pods -n database
kubectl logs -n database postgresql-0

# Run database migrations
kubectl exec -n database postgresql-0 -- psql -U postgres -d marketing_db -f /migrations/001_initial_schema.sql
```

#### Step 2: Deploy Redis Cluster
```bash
# Deploy Redis cluster
kubectl apply -f k8s/cache/redis-cluster.yaml

# Verify Redis deployment
kubectl get pods -n cache
kubectl exec -n cache redis-cluster-0 -- redis-cli ping

# Test Redis cluster
kubectl exec -n cache redis-cluster-0 -- redis-cli cluster info
```

#### Step 3: Deploy Monitoring Stack
```bash
# Deploy Prometheus and Grafana
helm repo add prometheus-community https://prometheus-community.github.io/helm-charts
helm install monitoring prometheus-community/kube-prometheus-stack -n monitoring

# Configure custom dashboards
kubectl apply -f k8s/monitoring/dashboards/
```

### Phase 2: Application Deployment

#### Step 4: Deploy Core Services
```bash
# Create application namespace
kubectl create namespace marketing-agents

# Deploy configuration secrets
kubectl apply -f k8s/secrets/

# Deploy core application
kubectl apply -f k8s/app/deployment.yaml
kubectl apply -f k8s/app/service.yaml
kubectl apply -f k8s/app/ingress.yaml

# Verify deployment
kubectl get pods -n marketing-agents
kubectl logs -n marketing-agents deployment/marketing-agents-api
```

#### Step 5: Deploy Agent Pool
```bash
# Deploy agent orchestrator
kubectl apply -f k8s/agents/orchestrator.yaml

# Deploy lead triage agents
kubectl apply -f k8s/agents/lead-triage-agents.yaml

# Deploy engagement agents
kubectl apply -f k8s/agents/engagement-agents.yaml

# Deploy campaign optimizer agents
kubectl apply -f k8s/agents/optimizer-agents.yaml

# Verify all agents are running
kubectl get pods -n marketing-agents -l app=agent
```

#### Step 6: Deploy Memory System
```bash
# Deploy memory system
kubectl apply -f k8s/memory/memory-system.yaml

# Verify memory system
kubectl get pods -n marketing-agents -l app=memory-system
kubectl logs -n marketing-agents deployment/memory-system
```

### Phase 3: Configuration and Testing

#### Step 7: Configure Load Balancer
```bash
# Configure NGINX ingress
kubectl apply -f k8s/ingress/nginx-ingress.yaml

# Update DNS records
# Point api.marketing-agents.com to load balancer IP

# Test external access
curl -H "Host: api.marketing-agents.com" https://api.marketing-agents.com/health
```

#### Step 8: Run Health Checks
```bash
# Test API endpoints
curl https://api.marketing-agents.com/health
curl https://api.marketing-agents.com/status
curl https://api.marketing-agents.com/agents/status

# Test WebSocket connections
wscat -c wss://api.marketing-agents.com/ws/test-client

# Test MCP endpoints
curl -X POST https://api.marketing-agents.com/mcp/jsonrpc \
  -H "Content-Type: application/json" \
  -d '{"jsonrpc": "2.0", "method": "ping", "params": {}, "id": "test"}'
```

#### Step 9: Load Testing
```bash
# Run load tests
kubectl apply -f k8s/testing/load-test.yaml

# Monitor performance metrics
kubectl port-forward -n monitoring svc/monitoring-grafana 3000:80

# Check Grafana dashboard for:
# - API response times
# - Agent performance
# - Memory system metrics
# - Database performance
```

### Phase 4: Final Verification

#### Step 10: End-to-End Testing
```bash
# Test lead processing workflow
curl -X POST https://api.marketing-agents.com/leads/process \
  -H "Content-Type: application/json" \
  -d '{
    "lead_id": "PROD-TEST-001",
    "company_size": "Enterprise",
    "industry": "Technology",
    "persona": "Decision Maker",
    "region": "North America",
    "preferred_channel": "email",
    "email": "test@example.com"
  }'

# Test campaign optimization
curl -X POST https://api.marketing-agents.com/campaigns/optimize \
  -H "Content-Type: application/json" \
  -d '{
    "campaign_id": "CAMP-PROD-001",
    "name": "Production Test Campaign",
    "budget": 10000,
    "target_audience": {
      "industry": "Technology",
      "size": "Enterprise"
    }
  }'

# Test memory operations
curl -X POST https://api.marketing-agents.com/memory/short-term \
  -H "Content-Type: application/json" \
  -d '{
    "conversation_id": "CONV-PROD-001",
    "lead_id": "PROD-TEST-001",
    "last_utterance_summary": "Test conversation",
    "active_intent": "test",
    "slots_json": {"test": "value"}
  }'
```

#### Step 11: Monitoring Verification
```bash
# Verify all monitoring is working
kubectl get pods -n monitoring

# Check alerting rules
kubectl get prometheusrules -n monitoring

# Verify log collection
kubectl logs -n logging elasticsearch-0

# Test alert notifications
# Send test alert to verify notification channels
```

## Post-Deployment Tasks

### Immediate Tasks (0-1 hours)
- [ ] Verify all services are healthy
- [ ] Confirm monitoring is collecting data
- [ ] Test alert notifications
- [ ] Update status page to "Operational"
- [ ] Send deployment notification to stakeholders

### Short-term Tasks (1-24 hours)
- [ ] Monitor system performance for 24 hours
- [ ] Review error logs and resolve any issues
- [ ] Update documentation with any changes
- [ ] Conduct post-deployment review meeting
- [ ] Update runbooks based on lessons learned

### Long-term Tasks (1-7 days)
- [ ] Complete performance baseline analysis
- [ ] Optimize resource allocation based on usage
- [ ] Update capacity planning documents
- [ ] Schedule regular maintenance windows
- [ ] Plan next deployment cycle

## Rollback Procedures

### Quick Rollback (5 minutes)
```bash
# Rollback to previous deployment
kubectl rollout undo deployment/marketing-agents-api -n marketing-agents
kubectl rollout undo deployment/agent-orchestrator -n marketing-agents

# Verify rollback
kubectl get pods -n marketing-agents
kubectl logs -n marketing-agents deployment/marketing-agents-api
```

### Full Rollback (15 minutes)
```bash
# Rollback all components
kubectl rollout undo deployment/marketing-agents-api -n marketing-agents
kubectl rollout undo deployment/agent-orchestrator -n marketing-agents
kubectl rollout undo deployment/memory-system -n marketing-agents

# Rollback database if needed
kubectl exec -n database postgresql-0 -- pg_restore -U postgres -d marketing_db /backups/pre-deployment.dump

# Verify complete rollback
kubectl get pods -n marketing-agents
curl https://api.marketing-agents.com/health
```

## Troubleshooting

### Common Issues

#### Agent Initialization Failures
```bash
# Check agent logs
kubectl logs -n marketing-agents -l app=agent

# Check agent configuration
kubectl describe configmap agent-config -n marketing-agents

# Restart failed agents
kubectl delete pod -n marketing-agents -l app=agent,status=failed
```

#### Memory System Issues
```bash
# Check Redis connectivity
kubectl exec -n cache redis-cluster-0 -- redis-cli ping

# Check memory system logs
kubectl logs -n marketing-agents deployment/memory-system

# Verify memory system configuration
kubectl describe configmap memory-config -n marketing-agents
```

#### API Performance Issues
```bash
# Check API logs
kubectl logs -n marketing-agents deployment/marketing-agents-api

# Check resource usage
kubectl top pods -n marketing-agents

# Scale up if needed
kubectl scale deployment marketing-agents-api --replicas=3 -n marketing-agents
```

### Emergency Procedures

#### System Outage
1. **Immediate Response** (0-5 minutes)
   - Check system status page
   - Verify infrastructure health
   - Initiate incident response

2. **Investigation** (5-15 minutes)
   - Review monitoring dashboards
   - Check error logs
   - Identify root cause

3. **Resolution** (15-60 minutes)
   - Implement fix or rollback
   - Verify system recovery
   - Update stakeholders

#### Data Loss
1. **Assessment** (0-10 minutes)
   - Identify affected data
   - Check backup status
   - Assess impact

2. **Recovery** (10-60 minutes)
   - Restore from backup
   - Verify data integrity
   - Test system functionality

3. **Post-Recovery** (1-24 hours)
   - Investigate root cause
   - Implement preventive measures
   - Update procedures

## Success Criteria

### Technical Metrics
- **Uptime**: >99.9% availability
- **Response Time**: <200ms average API response time
- **Throughput**: >1000 requests/second
- **Error Rate**: <0.1% error rate
- **Agent Performance**: >95% agent success rate

### Business Metrics
- **Lead Processing**: >1000 leads/day
- **Campaign Optimization**: >50 campaigns optimized/day
- **Memory Operations**: >10000 memory operations/day
- **User Satisfaction**: >95% satisfaction score

### Operational Metrics
- **Deployment Time**: <2 hours total deployment time
- **Rollback Time**: <15 minutes emergency rollback
- **Incident Response**: <5 minutes initial response
- **Documentation**: 100% procedures documented

## Contact Information

### Emergency Contacts
- **DevOps Lead**: +1-555-0101 (24/7)
- **System Administrator**: +1-555-0102 (24/7)
- **Security Officer**: +1-555-0103 (24/7)

### Escalation Matrix
1. **Level 1**: DevOps Engineer (0-15 minutes)
2. **Level 2**: DevOps Lead (15-30 minutes)
3. **Level 3**: Engineering Manager (30-60 minutes)
4. **Level 4**: CTO (60+ minutes)

### Communication Channels
- **Slack**: #devops-alerts (24/7)
- **Email**: devops@marketing-agents.com
- **PagerDuty**: DevOps team rotation
- **Status Page**: status.marketing-agents.com
