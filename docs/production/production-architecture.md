# Production Architecture Design

## Overview

This document outlines the production-level architecture for the Marketing Multi-Agent System, designed to handle enterprise-scale workloads with high availability, security, and performance requirements.

## Production Architecture Goals

- **High Availability**: 99.9%+ uptime with automatic failover
- **Scalability**: Handle 10x load increase with linear scaling
- **Security**: Enterprise-grade security with compliance (GDPR, SOC2, ISO27001)
- **Performance**: Sub-200ms API response times under load
- **Reliability**: Zero data loss with comprehensive backup strategies
- **Monitoring**: Real-time observability with proactive alerting

## High-Level Architecture

```
┌─────────────────────────────────────────────────────────────────────────────────┐
│                                Production Environment                           │
├─────────────────────────────────────────────────────────────────────────────────┤
│                                                                                 │
│  ┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐            │
│  │   CDN/Edge      │    │   Load Balancer │    │   API Gateway   │            │
│  │   (CloudFlare)  │    │   (NGINX/ALB)   │    │   (Kong)        │            │
│  └─────────────────┘    └─────────────────┘    └─────────────────┘            │
│           │                       │                       │                    │
│           └───────────────────────┼───────────────────────┘                    │
│                                   │                                            │
│  ┌─────────────────────────────────┼─────────────────────────────────────────┐ │
│  │                         Application Layer                                │ │
│  │                                                                         │ │
│  │  ┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐      │ │
│  │  │   API Service   │    │   WebSocket     │    │   MCP Service    │      │ │
│  │  │   (FastAPI)     │    │   (FastAPI)     │    │   (FastAPI)     │      │ │
│  │  │   [3 replicas]  │    │   [3 replicas]  │    │   [2 replicas]  │      │ │
│  │  └─────────────────┘    └─────────────────┘    └─────────────────┘      │ │
│  │                                                                         │ │
│  │  ┌─────────────────────────────────────────────────────────────────────┐ │ │
│  │  │                    Agent Orchestration Layer                        │ │ │
│  │  │                                                                     │ │ │
│  │  │  ┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐ │ │ │
│  │  │  │ Lead Triage     │    │ Engagement      │    │ Campaign        │ │ │ │
│  │  │  │ Agents Pool     │    │ Agents Pool     │    │ Optimizer       │ │ │ │
│  │  │  │ [10-50 agents]  │    │ [20-100 agents] │    │ Agents Pool     │ │ │ │
│  │  │  │                 │    │                 │    │ [7-35 agents]   │ │ │ │
│  │  │  └─────────────────┘    └─────────────────┘    └─────────────────┘ │ │ │
│  │  └─────────────────────────────────────────────────────────────────────┘ │ │
│  └─────────────────────────────────────────────────────────────────────────┘ │
│                                                                                 │
│  ┌─────────────────────────────────────────────────────────────────────────────┤
│  │                           Data Layer                                       │
│  │                                                                             │
│  │  ┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐        │
│  │  │   Primary DB    │    │   Read Replicas │    │   Cache Layer   │        │
│  │  │ (PostgreSQL 15) │    │ (PostgreSQL 15) │    │   (Redis 7)     │        │
│  │  │   [3 replicas]  │    │   [5 replicas]  │    │   [Cluster]     │        │
│  │  └─────────────────┘    └─────────────────┘    └─────────────────┘        │
│  │                                                                             │
│  │  ┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐        │
│  │  │   Message Queue │    │   Object Store  │    │   Search Engine │        │
│  │  │   (RabbitMQ)    │    │   (S3/MinIO)    │    │   (Elasticsearch)│        │
│  │  │   [Cluster]     │    │   [Multi-region]│    │   [Cluster]     │        │
│  │  └─────────────────┘    └─────────────────┘    └─────────────────┘        │
│  └─────────────────────────────────────────────────────────────────────────────┤
│                                                                                 │
│  ┌─────────────────────────────────────────────────────────────────────────────┤
│  │                        Infrastructure Layer                                │
│  │                                                                             │
│  │  ┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐        │
│  │  │   Kubernetes    │    │   Monitoring    │    │   Logging       │        │
│  │  │   (EKS/GKE)     │    │   (Prometheus)  │    │   (ELK Stack)   │        │
│  │  │   [Multi-AZ]    │    │   + Grafana     │    │   [Centralized] │        │
│  │  └─────────────────┘    └─────────────────┘    └─────────────────┘        │
│  │                                                                             │
│  │  ┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐        │
│  │  │   CI/CD         │    │   Security      │    │   Backup        │        │
│  │  │   (GitLab CI)   │    │   (Vault)       │    │   (Automated)   │        │
│  │  │   [Automated]   │    │   [Secrets Mgmt]│    │   [Multi-region]│        │
│  │  └─────────────────┘    └─────────────────┘    └─────────────────┘        │
│  └─────────────────────────────────────────────────────────────────────────────┘
└─────────────────────────────────────────────────────────────────────────────────┘
```

## Infrastructure Specifications

### Kubernetes Cluster

#### Production Cluster Configuration
```yaml
# EKS/GKE Production Cluster
apiVersion: eksctl.io/v1alpha5
kind: ClusterConfig

metadata:
  name: marketing-agents-prod
  region: us-west-2
  version: "1.28"

vpc:
  cidr: "10.0.0.0/16"
  nat:
    gateway: Single

nodeGroups:
  - name: system-nodes
    instanceType: m6i.large
    desiredCapacity: 3
    minSize: 3
    maxSize: 5
    volumeSize: 100
    labels:
      role: system
      environment: production
    
  - name: app-nodes
    instanceType: c6i.2xlarge
    desiredCapacity: 8
    minSize: 8
    maxSize: 20
    volumeSize: 200
    labels:
      role: application
      environment: production
      
  - name: agent-nodes
    instanceType: c6i.4xlarge
    desiredCapacity: 12
    minSize: 12
    maxSize: 50
    volumeSize: 500
    labels:
      role: agent
      environment: production
      
  - name: data-nodes
    instanceType: r6i.4xlarge
    desiredCapacity: 6
    minSize: 6
    maxSize: 15
    volumeSize: 1000
    labels:
      role: data
      environment: production
```

#### Node Pool Scaling
```yaml
# Horizontal Pod Autoscaler
apiVersion: autoscaling/v2
kind: HorizontalPodAutoscaler
metadata:
  name: marketing-agents-api-hpa
  namespace: marketing-agents
spec:
  scaleTargetRef:
    apiVersion: apps/v1
    kind: Deployment
    name: marketing-agents-api
  minReplicas: 3
  maxReplicas: 20
  metrics:
  - type: Resource
    resource:
      name: cpu
      target:
        type: Utilization
        averageUtilization: 70
  - type: Resource
    resource:
      name: memory
      target:
        type: Utilization
        averageUtilization: 80
  behavior:
    scaleDown:
      stabilizationWindowSeconds: 300
      policies:
      - type: Percent
        value: 10
        periodSeconds: 60
```

### Database Architecture

#### PostgreSQL Cluster Configuration
```yaml
# PostgreSQL StatefulSet with High Availability
apiVersion: apps/v1
kind: StatefulSet
metadata:
  name: postgresql-cluster
  namespace: database
spec:
  serviceName: postgresql
  replicas: 3
  selector:
    matchLabels:
      app: postgresql
  template:
    metadata:
      labels:
        app: postgresql
    spec:
      containers:
      - name: postgresql
        image: postgres:15
        ports:
        - containerPort: 5432
        env:
        - name: POSTGRES_DB
          value: marketing_db
        - name: POSTGRES_USER
          valueFrom:
            secretKeyRef:
              name: postgresql-secret
              key: username
        - name: POSTGRES_PASSWORD
          valueFrom:
            secretKeyRef:
              name: postgresql-secret
              key: password
        - name: PGDATA
          value: /var/lib/postgresql/data/pgdata
        volumeMounts:
        - name: postgresql-data
          mountPath: /var/lib/postgresql/data
        - name: postgresql-config
          mountPath: /etc/postgresql/postgresql.conf
          subPath: postgresql.conf
        resources:
          requests:
            memory: "4Gi"
            cpu: "2"
          limits:
            memory: "8Gi"
            cpu: "4"
        livenessProbe:
          exec:
            command:
            - pg_isready
            - -U
            - postgres
          initialDelaySeconds: 30
          periodSeconds: 10
        readinessProbe:
          exec:
            command:
            - pg_isready
            - -U
            - postgres
          initialDelaySeconds: 5
          periodSeconds: 5
  volumeClaimTemplates:
  - metadata:
      name: postgresql-data
    spec:
      accessModes: [ "ReadWriteOnce" ]
      storageClassName: "gp3-ssd"
      resources:
        requests:
          storage: 1Ti
```

#### Database Connection Pooling
```yaml
# PgBouncer for Connection Pooling
apiVersion: apps/v1
kind: Deployment
metadata:
  name: pgbouncer
  namespace: database
spec:
  replicas: 3
  selector:
    matchLabels:
      app: pgbouncer
  template:
    metadata:
      labels:
        app: pgbouncer
    spec:
      containers:
      - name: pgbouncer
        image: edoburu/pgbouncer:1.18.0
        ports:
        - containerPort: 6432
        env:
        - name: DB_HOST
          value: postgresql-cluster-0.postgresql.database.svc.cluster.local
        - name: DB_USER
          valueFrom:
            secretKeyRef:
              name: postgresql-secret
              key: username
        - name: DB_PASSWORD
          valueFrom:
            secretKeyRef:
              name: postgresql-secret
              key: password
        - name: DB_NAME
          value: marketing_db
        - name: POOL_MODE
          value: transaction
        - name: MAX_CLIENT_CONN
          value: "1000"
        - name: DEFAULT_POOL_SIZE
          value: "20"
        resources:
          requests:
            memory: "512Mi"
            cpu: "250m"
          limits:
            memory: "1Gi"
            cpu: "500m"
```

### Redis Cluster Configuration

#### Redis Cluster with Persistence
```yaml
# Redis Cluster StatefulSet
apiVersion: apps/v1
kind: StatefulSet
metadata:
  name: redis-cluster
  namespace: cache
spec:
  serviceName: redis-cluster
  replicas: 6
  selector:
    matchLabels:
      app: redis-cluster
  template:
    metadata:
      labels:
        app: redis-cluster
    spec:
      containers:
      - name: redis
        image: redis:7-alpine
        command:
        - redis-server
        - /etc/redis/redis.conf
        ports:
        - containerPort: 6379
        - containerPort: 16379
        volumeMounts:
        - name: redis-data
          mountPath: /data
        - name: redis-config
          mountPath: /etc/redis
        resources:
          requests:
            memory: "2Gi"
            cpu: "1"
          limits:
            memory: "4Gi"
            cpu: "2"
        livenessProbe:
          exec:
            command:
            - redis-cli
            - ping
          initialDelaySeconds: 30
          periodSeconds: 10
        readinessProbe:
          exec:
            command:
            - redis-cli
            - ping
          initialDelaySeconds: 5
          periodSeconds: 5
  volumeClaimTemplates:
  - metadata:
      name: redis-data
    spec:
      accessModes: [ "ReadWriteOnce" ]
      storageClassName: "gp3-ssd"
      resources:
        requests:
          storage: 100Gi
```

### Application Deployment

#### API Service Deployment
```yaml
# FastAPI Service Deployment
apiVersion: apps/v1
kind: Deployment
metadata:
  name: marketing-agents-api
  namespace: marketing-agents
spec:
  replicas: 3
  selector:
    matchLabels:
      app: marketing-agents-api
  template:
    metadata:
      labels:
        app: marketing-agents-api
    spec:
      containers:
      - name: api
        image: marketing-agents/api:latest
        ports:
        - containerPort: 8000
        env:
        - name: DATABASE_URL
          valueFrom:
            secretKeyRef:
              name: database-secret
              key: url
        - name: REDIS_URL
          valueFrom:
            secretKeyRef:
              name: redis-secret
              key: url
        - name: SECRET_KEY
          valueFrom:
            secretKeyRef:
              name: api-secret
              key: secret-key
        - name: JWT_SECRET
          valueFrom:
            secretKeyRef:
              name: api-secret
              key: jwt-secret
        - name: ENVIRONMENT
          value: "production"
        - name: LOG_LEVEL
          value: "INFO"
        resources:
          requests:
            memory: "1Gi"
            cpu: "500m"
          limits:
            memory: "2Gi"
            cpu: "1000m"
        livenessProbe:
          httpGet:
            path: /health
            port: 8000
          initialDelaySeconds: 30
          periodSeconds: 10
        readinessProbe:
          httpGet:
            path: /health
            port: 8000
          initialDelaySeconds: 5
          periodSeconds: 5
        volumeMounts:
        - name: api-config
          mountPath: /app/config
      volumes:
      - name: api-config
        configMap:
          name: api-config
```

#### Agent Pool Deployment
```yaml
# Agent Pool Deployment with Auto-scaling
apiVersion: apps/v1
kind: Deployment
metadata:
  name: agent-pool
  namespace: marketing-agents
spec:
  replicas: 37
  selector:
    matchLabels:
      app: agent
  template:
    metadata:
      labels:
        app: agent
    spec:
      affinity:
        nodeAffinity:
          requiredDuringSchedulingIgnoredDuringExecution:
            nodeSelectorTerms:
            - matchExpressions:
              - key: role
                operator: In
                values:
                - agent
      containers:
      - name: agent
        image: marketing-agents/agent:latest
        env:
        - name: AGENT_TYPE
          value: "auto"
        - name: ORCHESTRATOR_URL
          value: "http://agent-orchestrator.marketing-agents.svc.cluster.local"
        - name: MEMORY_SYSTEM_URL
          value: "http://memory-system.marketing-agents.svc.cluster.local"
        resources:
          requests:
            memory: "2Gi"
            cpu: "1"
          limits:
            memory: "4Gi"
            cpu: "2"
        livenessProbe:
          httpGet:
            path: /health
            port: 8000
          initialDelaySeconds: 30
          periodSeconds: 10
        readinessProbe:
          httpGet:
            path: /health
            port: 8000
          initialDelaySeconds: 5
          periodSeconds: 5
```

## Security Architecture

### Network Security

#### Network Policies
```yaml
# Network Policy for Marketing Agents
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: marketing-agents-network-policy
  namespace: marketing-agents
spec:
  podSelector:
    matchLabels:
      app: marketing-agents-api
  policyTypes:
  - Ingress
  - Egress
  ingress:
  - from:
    - namespaceSelector:
        matchLabels:
          name: ingress-nginx
    ports:
    - protocol: TCP
      port: 8000
  - from:
    - podSelector:
        matchLabels:
          app: agent
    ports:
    - protocol: TCP
      port: 8000
  egress:
  - to:
    - namespaceSelector:
        matchLabels:
          name: database
    ports:
    - protocol: TCP
      port: 5432
  - to:
    - namespaceSelector:
        matchLabels:
          name: cache
    ports:
    - protocol: TCP
      port: 6379
  - to:
    - podSelector:
        matchLabels:
          app: agent-orchestrator
    ports:
    - protocol: TCP
      port: 8000
```

#### Ingress Configuration with SSL
```yaml
# NGINX Ingress with SSL Termination
apiVersion: networking.k8s.io/v1
kind: Ingress
metadata:
  name: marketing-agents-ingress
  namespace: marketing-agents
  annotations:
    kubernetes.io/ingress.class: "nginx"
    cert-manager.io/cluster-issuer: "letsencrypt-prod"
    nginx.ingress.kubernetes.io/ssl-redirect: "true"
    nginx.ingress.kubernetes.io/force-ssl-redirect: "true"
    nginx.ingress.kubernetes.io/rate-limit: "100"
    nginx.ingress.kubernetes.io/rate-limit-window: "1m"
spec:
  tls:
  - hosts:
    - api.marketing-agents.com
    secretName: marketing-agents-tls
  rules:
  - host: api.marketing-agents.com
    http:
      paths:
      - path: /
        pathType: Prefix
        backend:
          service:
            name: marketing-agents-api
            port:
              number: 8000
      - path: /ws
        pathType: Prefix
        backend:
          service:
            name: marketing-agents-websocket
            port:
              number: 8000
```

### Secrets Management

#### HashiCorp Vault Integration
```yaml
# Vault Secret Store
apiVersion: secrets-store.csi.x-k8s.io/v1
kind: SecretProviderClass
metadata:
  name: marketing-agents-secrets
  namespace: marketing-agents
spec:
  provider: vault
  parameters:
    vaultAddress: "https://vault.marketing-agents.com"
    objects: |
      - objectName: "database-url"
        secretPath: "secret/data/marketing-agents/database"
        secretKey: "url"
      - objectName: "redis-url"
        secretPath: "secret/data/marketing-agents/redis"
        secretKey: "url"
      - objectName: "api-secret-key"
        secretPath: "secret/data/marketing-agents/api"
        secretKey: "secret-key"
      - objectName: "jwt-secret"
        secretPath: "secret/data/marketing-agents/api"
        secretKey: "jwt-secret"
  secretObjects:
  - secretName: marketing-agents-secrets
    type: Opaque
    data:
    - objectName: database-url
      key: DATABASE_URL
    - objectName: redis-url
      key: REDIS_URL
    - objectName: api-secret-key
      key: SECRET_KEY
    - objectName: jwt-secret
      key: JWT_SECRET
```

## Monitoring and Observability

### Prometheus Configuration

#### Prometheus Server
```yaml
# Prometheus Server Configuration
apiVersion: v1
kind: ConfigMap
metadata:
  name: prometheus-config
  namespace: monitoring
data:
  prometheus.yml: |
    global:
      scrape_interval: 15s
      evaluation_interval: 15s
    
    rule_files:
      - "alert_rules.yml"
    
    scrape_configs:
      - job_name: 'kubernetes-pods'
        kubernetes_sd_configs:
          - role: pod
        relabel_configs:
          - source_labels: [__meta_kubernetes_pod_annotation_prometheus_io_scrape]
            action: keep
            regex: true
          - source_labels: [__meta_kubernetes_pod_annotation_prometheus_io_path]
            action: replace
            target_label: __metrics_path__
            regex: (.+)
          - source_labels: [__address__, __meta_kubernetes_pod_annotation_prometheus_io_port]
            action: replace
            regex: ([^:]+)(?::\d+)?;(\d+)
            replacement: $1:$2
            target_label: __address__
          - action: labelmap
            regex: __meta_kubernetes_pod_label_(.+)
          - source_labels: [__meta_kubernetes_namespace]
            action: replace
            target_label: kubernetes_namespace
          - source_labels: [__meta_kubernetes_pod_name]
            action: replace
            target_label: kubernetes_pod_name
      
      - job_name: 'marketing-agents-api'
        static_configs:
          - targets: ['marketing-agents-api.marketing-agents.svc.cluster.local:8000']
        metrics_path: /metrics
        scrape_interval: 10s
      
      - job_name: 'agent-pool'
        static_configs:
          - targets: ['agent-pool.marketing-agents.svc.cluster.local:8000']
        metrics_path: /metrics
        scrape_interval: 10s
      
      - job_name: 'postgresql'
        static_configs:
          - targets: ['postgresql-cluster-0.postgresql.database.svc.cluster.local:5432']
        metrics_path: /metrics
        scrape_interval: 30s
      
      - job_name: 'redis'
        static_configs:
          - targets: ['redis-cluster-0.redis-cluster.cache.svc.cluster.local:6379']
        metrics_path: /metrics
        scrape_interval: 30s
```

#### Alerting Rules
```yaml
# Prometheus Alert Rules
apiVersion: v1
kind: ConfigMap
metadata:
  name: prometheus-alerts
  namespace: monitoring
data:
  alert_rules.yml: |
    groups:
    - name: marketing-agents
      rules:
      - alert: HighCPUUsage
        expr: container_cpu_usage_seconds_total{container="api"} > 0.8
        for: 5m
        labels:
          severity: warning
        annotations:
          summary: "High CPU usage detected"
          description: "Container {{ $labels.container }} has high CPU usage"
      
      - alert: HighMemoryUsage
        expr: container_memory_usage_bytes{container="api"} > 1.5e9
        for: 5m
        labels:
          severity: warning
        annotations:
          summary: "High memory usage detected"
          description: "Container {{ $labels.container }} has high memory usage"
      
      - alert: APILatencyHigh
        expr: http_request_duration_seconds{job="marketing-agents-api"} > 0.5
        for: 2m
        labels:
          severity: critical
        annotations:
          summary: "High API latency detected"
          description: "API requests are taking longer than 500ms"
      
      - alert: AgentFailure
        expr: up{job="agent-pool"} == 0
        for: 1m
        labels:
          severity: critical
        annotations:
          summary: "Agent failure detected"
          description: "Agent {{ $labels.instance }} is down"
      
      - alert: DatabaseConnectionError
        expr: pg_up == 0
        for: 30s
        labels:
          severity: critical
        annotations:
          summary: "Database connection error"
          description: "Cannot connect to PostgreSQL database"
      
      - alert: RedisConnectionError
        expr: redis_up == 0
        for: 30s
        labels:
          severity: critical
        annotations:
          summary: "Redis connection error"
          description: "Cannot connect to Redis cluster"
```

### Grafana Dashboards

#### System Overview Dashboard
```json
{
  "dashboard": {
    "title": "Marketing Agents - System Overview",
    "panels": [
      {
        "title": "System Health",
        "type": "stat",
        "targets": [
          {
            "expr": "up{job=\"marketing-agents-api\"}",
            "legendFormat": "API Service"
          },
          {
            "expr": "up{job=\"agent-pool\"}",
            "legendFormat": "Agent Pool"
          },
          {
            "expr": "up{job=\"postgresql\"}",
            "legendFormat": "Database"
          },
          {
            "expr": "up{job=\"redis\"}",
            "legendFormat": "Cache"
          }
        ]
      },
      {
        "title": "API Response Time",
        "type": "graph",
        "targets": [
          {
            "expr": "histogram_quantile(0.95, http_request_duration_seconds_bucket{job=\"marketing-agents-api\"})",
            "legendFormat": "95th Percentile"
          },
          {
            "expr": "histogram_quantile(0.50, http_request_duration_seconds_bucket{job=\"marketing-agents-api\"})",
            "legendFormat": "50th Percentile"
          }
        ]
      },
      {
        "title": "Request Rate",
        "type": "graph",
        "targets": [
          {
            "expr": "rate(http_requests_total{job=\"marketing-agents-api\"}[5m])",
            "legendFormat": "Requests/sec"
          }
        ]
      },
      {
        "title": "Agent Performance",
        "type": "graph",
        "targets": [
          {
            "expr": "rate(agent_actions_total{job=\"agent-pool\"}[5m])",
            "legendFormat": "Actions/sec"
          },
          {
            "expr": "rate(agent_success_total{job=\"agent-pool\"}[5m])",
            "legendFormat": "Success Rate"
          }
        ]
      }
    ]
  }
}
```

## Backup and Disaster Recovery

### Database Backup Strategy

#### Automated Backup CronJob
```yaml
# PostgreSQL Backup CronJob
apiVersion: batch/v1
kind: CronJob
metadata:
  name: postgresql-backup
  namespace: database
spec:
  schedule: "0 2 * * *"  # Daily at 2 AM
  concurrencyPolicy: Forbid
  jobTemplate:
    spec:
      template:
        spec:
          containers:
          - name: backup
            image: postgres:15
            command:
            - /bin/bash
            - -c
            - |
              pg_dump -h $DB_HOST -U $DB_USER -d $DB_NAME | gzip > /backup/backup-$(date +%Y%m%d-%H%M%S).sql.gz
              aws s3 cp /backup/*.sql.gz s3://marketing-agents-backups/database/
              rm /backup/*.sql.gz
            env:
            - name: PGPASSWORD
              valueFrom:
                secretKeyRef:
                  name: postgresql-secret
                  key: password
            - name: DB_HOST
              value: "postgresql-cluster-0.postgresql.database.svc.cluster.local"
            - name: DB_USER
              valueFrom:
                secretKeyRef:
                  name: postgresql-secret
                  key: username
            - name: DB_NAME
              value: "marketing_db"
            - name: AWS_ACCESS_KEY_ID
              valueFrom:
                secretKeyRef:
                  name: aws-secret
                  key: access-key-id
            - name: AWS_SECRET_ACCESS_KEY
              valueFrom:
                secretKeyRef:
                  name: aws-secret
                  key: secret-access-key
            - name: AWS_DEFAULT_REGION
              value: "us-west-2"
            volumeMounts:
            - name: backup-volume
              mountPath: /backup
          volumes:
          - name: backup-volume
            emptyDir: {}
          restartPolicy: OnFailure
```

### Disaster Recovery Plan

#### Recovery Procedures
```yaml
# Disaster Recovery Runbook
apiVersion: v1
kind: ConfigMap
metadata:
  name: disaster-recovery-plan
  namespace: marketing-agents
data:
  recovery-procedures.md: |
    # Disaster Recovery Procedures
    
    ## Database Recovery
    
    ### 1. Identify Backup
    ```bash
    aws s3 ls s3://marketing-agents-backups/database/ | grep $(date -d '1 day ago' +%Y%m%d)
    ```
    
    ### 2. Restore Database
    ```bash
    # Download backup
    aws s3 cp s3://marketing-agents-backups/database/backup-YYYYMMDD-HHMMSS.sql.gz .
    
    # Restore to new instance
    gunzip backup-YYYYMMDD-HHMMSS.sql.gz
    psql -h $NEW_DB_HOST -U $DB_USER -d $DB_NAME < backup-YYYYMMDD-HHMMSS.sql
    ```
    
    ### 3. Update Application Configuration
    ```bash
    kubectl patch secret database-secret -n marketing-agents --patch='{"data":{"url":"'$NEW_DB_URL'"}}'
    kubectl rollout restart deployment/marketing-agents-api -n marketing-agents
    ```
    
    ## Application Recovery
    
    ### 1. Scale Down
    ```bash
    kubectl scale deployment marketing-agents-api -n marketing-agents --replicas=0
    kubectl scale deployment agent-pool -n marketing-agents --replicas=0
    ```
    
    ### 2. Restore from Backup
    ```bash
    # Restore application data
    kubectl apply -f k8s/backup/application-backup.yaml
    ```
    
    ### 3. Scale Up
    ```bash
    kubectl scale deployment marketing-agents-api -n marketing-agents --replicas=3
    kubectl scale deployment agent-pool -n marketing-agents --replicas=37
    ```
    
    ## Validation
    
    ### 1. Health Checks
    ```bash
    kubectl get pods -n marketing-agents
    curl https://api.marketing-agents.com/health
    ```
    
    ### 2. Data Integrity
    ```bash
    # Verify database connectivity
    kubectl exec -it postgresql-cluster-0 -n database -- psql -U postgres -d marketing_db -c "SELECT COUNT(*) FROM leads;"
    ```
    
    ### 3. Performance Testing
    ```bash
    # Run load tests
    kubectl apply -f k8s/testing/load-test.yaml
    ```
```

## Performance Optimization

### Caching Strategy

#### Redis Cache Configuration
```yaml
# Redis Cache Configuration
apiVersion: v1
kind: ConfigMap
metadata:
  name: redis-config
  namespace: cache
data:
  redis.conf: |
    # Memory Management
    maxmemory 3gb
    maxmemory-policy allkeys-lru
    
    # Persistence
    save 900 1
    save 300 10
    save 60 10000
    
    # Network
    tcp-keepalive 300
    timeout 0
    
    # Security
    requirepass ${REDIS_PASSWORD}
    
    # Performance
    tcp-backlog 511
    tcp-nodelay yes
    
    # Logging
    loglevel notice
    logfile ""
    
    # Snapshotting
    stop-writes-on-bgsave-error yes
    rdbcompression yes
    rdbchecksum yes
    dbfilename dump.rdb
    dir /data
```

### Load Balancing

#### NGINX Load Balancer Configuration
```yaml
# NGINX Load Balancer Config
apiVersion: v1
kind: ConfigMap
metadata:
  name: nginx-config
  namespace: ingress-nginx
data:
  nginx.conf: |
    events {
      worker_connections 4096;
      use epoll;
      multi_accept on;
    }
    
    http {
      include /etc/nginx/mime.types;
      default_type application/octet-stream;
      
      # Logging
      log_format main '$remote_addr - $remote_user [$time_local] "$request" '
                      '$status $body_bytes_sent "$http_referer" '
                      '"$http_user_agent" "$http_x_forwarded_for"';
      access_log /var/log/nginx/access.log main;
      error_log /var/log/nginx/error.log warn;
      
      # Performance
      sendfile on;
      tcp_nopush on;
      tcp_nodelay on;
      keepalive_timeout 65;
      types_hash_max_size 2048;
      client_max_body_size 100M;
      
      # Gzip
      gzip on;
      gzip_vary on;
      gzip_min_length 1024;
      gzip_proxied any;
      gzip_comp_level 6;
      gzip_types
        text/plain
        text/css
        text/xml
        text/javascript
        application/json
        application/javascript
        application/xml+rss
        application/atom+xml
        image/svg+xml;
      
      # Rate Limiting
      limit_req_zone $binary_remote_addr zone=api:10m rate=100r/m;
      limit_req_zone $binary_remote_addr zone=websocket:10m rate=1000r/m;
      
      # Upstream
      upstream api_backend {
        least_conn;
        server marketing-agents-api-0.marketing-agents-api.marketing-agents.svc.cluster.local:8000;
        server marketing-agents-api-1.marketing-agents-api.marketing-agents.svc.cluster.local:8000;
        server marketing-agents-api-2.marketing-agents-api.marketing-agents.svc.cluster.local:8000;
        keepalive 32;
      }
      
      upstream websocket_backend {
        least_conn;
        server marketing-agents-websocket-0.marketing-agents-websocket.marketing-agents.svc.cluster.local:8000;
        server marketing-agents-websocket-1.marketing-agents-websocket.marketing-agents.svc.cluster.local:8000;
        server marketing-agents-websocket-2.marketing-agents-websocket.marketing-agents.svc.cluster.local:8000;
        keepalive 32;
      }
      
      # Server
      server {
        listen 80;
        server_name api.marketing-agents.com;
        return 301 https://$server_name$request_uri;
      }
      
      server {
        listen 443 ssl http2;
        server_name api.marketing-agents.com;
        
        ssl_certificate /etc/nginx/ssl/tls.crt;
        ssl_certificate_key /etc/nginx/ssl/tls.key;
        ssl_protocols TLSv1.2 TLSv1.3;
        ssl_ciphers ECDHE-RSA-AES128-GCM-SHA256:ECDHE-RSA-AES256-GCM-SHA384;
        ssl_prefer_server_ciphers off;
        
        # API Routes
        location / {
          limit_req zone=api burst=20 nodelay;
          proxy_pass http://api_backend;
          proxy_set_header Host $host;
          proxy_set_header X-Real-IP $remote_addr;
          proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
          proxy_set_header X-Forwarded-Proto $scheme;
          proxy_connect_timeout 30s;
          proxy_send_timeout 30s;
          proxy_read_timeout 30s;
        }
        
        # WebSocket Routes
        location /ws {
          limit_req zone=websocket burst=100 nodelay;
          proxy_pass http://websocket_backend;
          proxy_http_version 1.1;
          proxy_set_header Upgrade $http_upgrade;
          proxy_set_header Connection "upgrade";
          proxy_set_header Host $host;
          proxy_set_header X-Real-IP $remote_addr;
          proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
          proxy_set_header X-Forwarded-Proto $scheme;
          proxy_connect_timeout 60s;
          proxy_send_timeout 60s;
          proxy_read_timeout 60s;
        }
        
        # Health Check
        location /health {
          access_log off;
          return 200 "healthy\n";
          add_header Content-Type text/plain;
        }
      }
    }
```

## Deployment Strategy

### Blue-Green Deployment

#### Deployment Configuration
```yaml
# Blue-Green Deployment Strategy
apiVersion: argoproj.io/v1alpha1
kind: Rollout
metadata:
  name: marketing-agents-api-rollout
  namespace: marketing-agents
spec:
  replicas: 6
  strategy:
    blueGreen:
      activeService: marketing-agents-api-active
      previewService: marketing-agents-api-preview
      autoPromotionEnabled: false
      scaleDownDelaySeconds: 30
      prePromotionAnalysis:
        templates:
        - templateName: success-rate
        args:
        - name: service-name
          value: marketing-agents-api-preview
      postPromotionAnalysis:
        templates:
        - templateName: success-rate
        args:
        - name: service-name
          value: marketing-agents-api-active
  selector:
    matchLabels:
      app: marketing-agents-api
  template:
    metadata:
      labels:
        app: marketing-agents-api
    spec:
      containers:
      - name: api
        image: marketing-agents/api:latest
        ports:
        - containerPort: 8000
        resources:
          requests:
            memory: "1Gi"
            cpu: "500m"
          limits:
            memory: "2Gi"
            cpu: "1000m"
        livenessProbe:
          httpGet:
            path: /health
            port: 8000
          initialDelaySeconds: 30
          periodSeconds: 10
        readinessProbe:
          httpGet:
            path: /health
            port: 8000
          initialDelaySeconds: 5
          periodSeconds: 5
```

## Conclusion

This production architecture provides:

1. **High Availability**: Multi-AZ deployment with automatic failover
2. **Scalability**: Horizontal scaling with auto-scaling policies
3. **Security**: Network policies, SSL termination, and secrets management
4. **Monitoring**: Comprehensive observability with Prometheus and Grafana
5. **Backup**: Automated backup and disaster recovery procedures
6. **Performance**: Optimized caching, load balancing, and connection pooling

The architecture is designed to handle enterprise-scale workloads while maintaining security, reliability, and performance standards required for production environments.
