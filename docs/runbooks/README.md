# Runbooks

This directory contains operational runbooks for the Purple Merit system.

## Runbook Categories

### Incident Response
- [High Latency Incident](./incident-response/high-latency.md)
- [Triage Model Degradation](./incident-response/triage-degradation.md)
- [Memory TTL Issues](./incident-response/memory-ttl.md)
- [CTR Drop](./incident-response/ctr-drop.md)

### Maintenance
- [Database Maintenance](./maintenance/database-maintenance.md)
- [Model Updates](./maintenance/model-updates.md)
- [Performance Tuning](./maintenance/performance-tuning.md)
- [Security Updates](./maintenance/security-updates.md)

### Deployment
- [Production Deployment](./deployment/production-deployment.md)
- [Rollback Procedures](./deployment/rollback-procedures.md)
- [Feature Flag Management](./deployment/feature-flags.md)

### Monitoring
- [Alert Investigation](./monitoring/alert-investigation.md)
- [Performance Analysis](./monitoring/performance-analysis.md)
- [Capacity Planning](./monitoring/capacity-planning.md)

## Runbook Template

Each runbook should follow this structure:

```markdown
# [Runbook Title]

## Overview
Brief description of what this runbook covers.

## Prerequisites
- Required access levels
- Tools needed
- Team members to involve

## Triggers
What events should trigger this runbook?

## Steps

### Step 1: [Action]
- Detailed instructions
- Commands to run
- Expected outcomes

### Step 2: [Action]
- Continue with detailed steps

## Verification
How to verify the issue is resolved.

## Escalation
When and how to escalate.

## Post-Incident
- Documentation requirements
- Follow-up actions
- Lessons learned
```

## Quick Reference

### Performance Thresholds
- **Latency**: < 50ms for JSON-RPC endpoints
- **F1 Score**: > 0.95 for triage model
- **CTR Improvement**: 25% target
- **Memory Usage**: Monitor TTL semantics

### Emergency Contacts
- **On-Call Engineer**: [Contact Info]
- **System Owner**: [Contact Info]
- **Security Team**: [Contact Info]

### Useful Commands
```bash
# Check system health
curl https://api.purplemerit.com/v1/health

# Check performance metrics
curl https://api.purplemerit.com/v1/metrics

# Monitor Redis TTL
redis-cli info memory

# Check model performance
curl -X POST https://api.purplemerit.com/v1/triage \
  -H "Content-Type: application/json" \
  -d '{"data": {}, "model_version": "latest"}'
```
