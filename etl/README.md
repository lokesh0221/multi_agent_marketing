# ETL Microservice

## Overview
The ETL (Extract, Transform, Load) microservice handles data ingestion from CSV files into multiple persistent stores with canonical schema mapping.

## Architecture

### Data Stores
- **PostgreSQL**: Relational data (campaigns, leads, interactions, etc.)
- **Neo4j**: Graph relationships and semantic knowledge
- **Redis**: Short-term session data with TTL
- **Vector DB**: Embeddings for similarity search
- **S3**: Large JSON blobs and metadata

### ETL Pipelines
- `ingest_campaigns`: Campaign data ingestion
- `ingest_leads`: Lead data with relationships
- `ingest_interactions`: Interaction events
- `ingest_memory`: Memory data to appropriate stores
- `ingest_semantic`: Knowledge graph triples

## Quick Start

```bash
# Install dependencies
pip install -r requirements.txt

# Configure environment
cp .env.example .env
# Edit .env with your database credentials

# Run initial data ingestion
python -m etl.ingest_campaigns --mode=seed
python -m etl.ingest_leads --mode=seed
python -m etl.ingest_interactions --mode=seed

# Start streaming ingestion
python -m etl.stream_processor
```

## CSV to Database Mapping

### Relational Data (PostgreSQL)

#### campaigns.csv → campaigns table
```sql
CREATE TABLE campaigns (
    campaign_id VARCHAR(50) PRIMARY KEY,
    name VARCHAR(255) NOT NULL,
    objective TEXT,
    start_date DATE,
    end_date DATE,
    channel_mix JSONB,
    budgets JSONB,
    owner_email VARCHAR(255),
    primary_region VARCHAR(100),
    target_personas JSONB,
    kpi JSONB,
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW()
);
```

#### leads.csv → leads table
```sql
CREATE TABLE leads (
    lead_id VARCHAR(50) PRIMARY KEY,
    created_at TIMESTAMP,
    last_active_at TIMESTAMP,
    source VARCHAR(100),
    campaign_id VARCHAR(50) REFERENCES campaigns(campaign_id),
    triage_category VARCHAR(50),
    lead_status VARCHAR(50),
    lead_score DECIMAL(5,2),
    company_size VARCHAR(50),
    industry VARCHAR(100),
    persona VARCHAR(100),
    region VARCHAR(100),
    preferred_channel VARCHAR(50),
    gdpr_consent BOOLEAN,
    email VARCHAR(255),
    phone VARCHAR(50),
    assigned_engagement_agent VARCHAR(100),
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW()
);
```

#### interactions.csv → interactions table
```sql
CREATE TABLE interactions (
    interaction_id VARCHAR(50) PRIMARY KEY,
    conversation_id VARCHAR(50),
    lead_id VARCHAR(50) REFERENCES leads(lead_id),
    campaign_id VARCHAR(50) REFERENCES campaigns(campaign_id),
    timestamp TIMESTAMP,
    channel VARCHAR(50),
    event_type VARCHAR(50),
    agent_id VARCHAR(50),
    variant_id VARCHAR(50),
    outcome VARCHAR(100),
    metadata_json JSONB,
    created_at TIMESTAMP DEFAULT NOW()
);
```

### Graph Data (Neo4j)

#### semantic_kg_triples.csv → Knowledge Graph
```cypher
// Create constraints
CREATE CONSTRAINT FOR (e:Entity) REQUIRE e.id IS UNIQUE;
CREATE CONSTRAINT FOR (r:Relationship) REQUIRE r.id IS UNIQUE;

// Create triples
CREATE (subject:Entity {id: $subject_id, type: $subject_type})
CREATE (object:Entity {id: $object_id, type: $object_type})
CREATE (subject)-[r:RELATES_TO {type: $relationship_type, confidence: $confidence}]->(object)
```

### Vector Data (FAISS/Milvus)

#### Lead Embeddings
```python
# Generate embeddings for lead profiles
lead_embedding = generate_lead_embedding(lead_data)
vector_db.insert(f"lead_{lead_id}", lead_embedding)
```

### Session Data (Redis)

#### memory_short_term.csv → Redis TTL
```python
# Store with TTL
redis_client.setex(f"session_{session_id}", ttl_seconds, session_data)
```

## ETL Pipeline Structure

```
etl/
├── config/
│   ├── database.py          # Database connections
│   ├── schemas.py           # Canonical schemas
│   └── mappings.py          # CSV to DB mappings
├── processors/
│   ├── campaign_processor.py
│   ├── lead_processor.py
│   ├── interaction_processor.py
│   ├── memory_processor.py
│   └── semantic_processor.py
├── utils/
│   ├── csv_parser.py        # CSV parsing utilities
│   ├── data_validator.py    # Data validation
│   └── logger.py           # Logging utilities
├── ingest_campaigns.py
├── ingest_leads.py
├── ingest_interactions.py
├── ingest_memory.py
├── ingest_semantic.py
└── stream_processor.py
```

## Data Flow

1. **Extract**: Read CSV files from source
2. **Transform**: Apply canonical schema mapping
3. **Validate**: Data quality checks
4. **Load**: Write to appropriate stores
5. **Monitor**: Track ingestion metrics

## Performance Considerations

- **Batch Processing**: Process large datasets in chunks
- **Parallel Processing**: Use multiprocessing for independent pipelines
- **Connection Pooling**: Efficient database connections
- **Error Handling**: Retry logic for failed operations
- **Monitoring**: Track ingestion rates and errors

## Monitoring & Alerting

- Ingestion success/failure rates
- Data quality metrics
- Processing latency
- Storage utilization
- Error rates and types
