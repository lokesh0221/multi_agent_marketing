# ETL Microservice

## Overview
The ETL (Extract, Transform, Load) microservice handles data ingestion from CSV files into multiple persistent stores with canonical schema mapping.

## 🚀 Quick Start Guide

### Prerequisites
- Python 3.8+
- PostgreSQL 12+
- Redis 6+
- Neo4j 4.4+
- Milvus 2.0+ (for vector database)
- AWS CLI configured (for S3 access)

### 1. Environment Setup

```bash
# Clone the repository (if not already done)
git clone <repository-url>
cd "Purple Merit"

# Navigate to ETL directory
cd etl

# Create virtual environment
python -m venv venv

# Activate virtual environment
# On Windows:
venv\Scripts\activate
# On macOS/Linux:
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

### 2. Configuration

Create a `.env` file in the `etl` directory:

```bash
# Copy example environment file
cp .env.example .env
```

Edit `.env` with your database credentials:

```env
# PostgreSQL Configuration
POSTGRES_HOST=localhost
POSTGRES_PORT=5432
POSTGRES_DB=purple_merit
POSTGRES_USER=your_username
POSTGRES_PASSWORD=your_password

# Redis Configuration
REDIS_HOST=localhost
REDIS_PORT=6379
REDIS_DB=0
REDIS_PASSWORD=

# Neo4j Configuration
NEO4J_URI=bolt://localhost:7687
NEO4J_USER=neo4j
NEO4J_PASSWORD=your_password

# Milvus Configuration
MILVUS_HOST=localhost
MILVUS_PORT=19530

# AWS S3 Configuration
AWS_ACCESS_KEY_ID=your_access_key
AWS_SECRET_ACCESS_KEY=your_secret_key
AWS_REGION=us-east-1
S3_BUCKET=purple-merit-data

# ETL Configuration
BATCH_SIZE=1000
LOG_LEVEL=INFO
WATCH_DIRECTORY=./data/incoming
```

### 3. Database Setup

#### PostgreSQL Setup
```bash
# Create database
createdb purple_merit

# Or using psql
psql -U postgres
CREATE DATABASE purple_merit;
\q
```

#### Redis Setup
```bash
# Start Redis server
redis-server

# Test connection
redis-cli ping
# Should return: PONG
```

#### Neo4j Setup
```bash
# Start Neo4j (adjust path as needed)
neo4j start

# Access Neo4j browser at: http://localhost:7474
# Default credentials: neo4j/neo4j
```

#### Milvus Setup (Docker)
```bash
# Start Milvus using Docker Compose
wget https://github.com/milvus-io/milvus/releases/download/v2.3.3/milvus-standalone-docker-compose.yml
docker-compose -f milvus-standalone-docker-compose.yml up -d
```

### 4. Sample Data Preparation

Create sample CSV files for testing:

```bash
# Create data directory
mkdir -p data/sample

# Create sample campaigns.csv
cat > data/sample/campaigns.csv << EOF
campaign_id,name,objective,start_date,end_date,channel_mix,budgets,owner_email,primary_region,target_personas,kpi
CAMP001,Summer Sale 2024,Increase Revenue,2024-06-01,2024-08-31,"{""email"": 0.4, ""social"": 0.3, ""search"": 0.3}","{""total"": 50000, ""daily"": 1000}","john@company.com","North America","{""enterprise"": 0.6, ""sme"": 0.4}","{""target_revenue"": 100000, ""target_conversions"": 500}"
CAMP002,Product Launch,Generate Leads,2024-07-01,2024-09-30,"{""email"": 0.5, ""social"": 0.2, ""search"": 0.3}","{""total"": 30000, ""daily"": 800}","sarah@company.com","Europe","{""enterprise"": 0.7, ""sme"": 0.3}","{""target_leads"": 1000, ""target_engagement"": 0.15}"
EOF

# Create sample memory_short_term.csv
cat > data/sample/memory_short_term.csv << EOF
session_id,timestamp,user_id,interaction_type,content,context,ttl_seconds
SESS001,2024-01-15T10:30:00,USER001,chat_message,"Hello, I'm interested in your product","{""campaign_id"": ""CAMP001"", ""source"": ""website""}",3600
SESS002,2024-01-15T11:45:00,USER002,form_submission,"Contact form submitted","{""campaign_id"": ""CAMP002"", ""source"": ""email""}",7200
EOF
```

## 🏃‍♂️ Running the ETL Service

### Option 1: One-time Data Ingestion (Seed Mode)

```bash
# Ingest campaigns data
python ingest_campaigns.py --csv-file data/sample/campaigns.csv --mode=seed --batch-size=100

# Ingest memory data
python -c "
from processors.memory_processor import MemoryProcessor
from config.database import initialize_connections, close_connections

# Initialize connections
initialize_connections()

# Process memory data
processor = MemoryProcessor()
results = processor.process_short_term_memory('data/sample/memory_short_term.csv')

print(f'Processed {results[\"processed_count\"]} memory records')

# Close connections
close_connections()
"
```

### Option 2: Continuous Streaming Mode

```bash
# Start the streaming processor
python stream_processor.py --watch-dir data/incoming --log-level INFO
```

In another terminal, add new files to trigger processing:

```bash
# Copy new files to the watch directory
cp data/sample/campaigns.csv data/incoming/
cp data/sample/memory_short_term.csv data/incoming/
```

### Option 3: Using the Main ETL Script

Create a main runner script:

```bash
# Create main_etl.py
cat > main_etl.py << 'EOF'
#!/usr/bin/env python3
"""
Main ETL runner for Purple Merit data ingestion
"""

import argparse
import asyncio
import logging
from pathlib import Path

from config.database import initialize_connections, close_connections
from processors.campaign_processor import CampaignProcessor
from processors.memory_processor import MemoryProcessor
from stream_processor import StreamProcessor

def setup_logging(level='INFO'):
    """Setup structured logging"""
    logging.basicConfig(
        level=getattr(logging, level.upper()),
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )

def run_seed_ingestion(data_dir: str, batch_size: int = 1000):
    """Run one-time seed ingestion"""
    print("🚀 Starting seed ingestion...")
    
    # Initialize database connections
    initialize_connections()
    
    try:
        # Process campaigns
        if Path(f"{data_dir}/campaigns.csv").exists():
            print("📊 Processing campaigns...")
            campaign_processor = CampaignProcessor()
            results = campaign_processor.process_csv_file(f"{data_dir}/campaigns.csv", batch_size)
            print(f"✅ Processed {results['processed_count']} campaigns")
        
        # Process memory data
        if Path(f"{data_dir}/memory_short_term.csv").exists():
            print("🧠 Processing short-term memory...")
            memory_processor = MemoryProcessor()
            results = memory_processor.process_short_term_memory(f"{data_dir}/memory_short_term.csv")
            print(f"✅ Processed {results['processed_count']} memory records")
        
        print("🎉 Seed ingestion completed successfully!")
        
    finally:
        close_connections()

async def run_streaming_ingestion(watch_dir: str):
    """Run continuous streaming ingestion"""
    print("🔄 Starting streaming ingestion...")
    
    # Initialize database connections
    initialize_connections()
    
    try:
        # Create and start stream processor
        processor = StreamProcessor(watch_directory=watch_dir)
        await processor.start()
    except KeyboardInterrupt:
        print("\n⏹️  Stopping streaming ingestion...")
    finally:
        close_connections()

def main():
    parser = argparse.ArgumentParser(description='Purple Merit ETL Service')
    parser.add_argument('--mode', choices=['seed', 'stream'], required=True,
                       help='Ingestion mode: seed (one-time) or stream (continuous)')
    parser.add_argument('--data-dir', default='./data/sample',
                       help='Directory containing CSV files (for seed mode)')
    parser.add_argument('--watch-dir', default='./data/incoming',
                       help='Directory to watch for new files (for stream mode)')
    parser.add_argument('--batch-size', type=int, default=1000,
                       help='Batch size for processing')
    parser.add_argument('--log-level', default='INFO',
                       help='Logging level')
    
    args = parser.parse_args()
    
    # Setup logging
    setup_logging(args.log_level)
    
    if args.mode == 'seed':
        run_seed_ingestion(args.data_dir, args.batch_size)
    elif args.mode == 'stream':
        asyncio.run(run_streaming_ingestion(args.watch_dir))

if __name__ == '__main__':
    main()
EOF

# Make it executable
chmod +x main_etl.py

# Run seed ingestion
python main_etl.py --mode=seed --data-dir data/sample

# Run streaming ingestion
python main_etl.py --mode=stream --watch-dir data/incoming
```

## 📊 Usage Examples

### Example 1: Process Campaign Data
```bash
# Process campaigns with validation only
python ingest_campaigns.py --csv-file data/campaigns.csv --mode=seed --validate-only

# Process campaigns with custom batch size
python ingest_campaigns.py --csv-file data/campaigns.csv --mode=seed --batch-size=500

# Check processing results
python -c "
from processors.campaign_processor import CampaignProcessor
processor = CampaignProcessor()
stats = processor.get_processing_statistics()
print(f'Total campaigns: {stats[\"total_count\"]}')
print(f'Successfully processed: {stats[\"success_count\"]}')
print(f'Failed: {stats[\"error_count\"]}')
"
```

### Example 2: Process Memory Data
```bash
# Process short-term memory (Redis)
python -c "
from processors.memory_processor import MemoryProcessor
from config.database import initialize_connections

initialize_connections()
processor = MemoryProcessor()

# Process short-term memory
results = processor.process_short_term_memory('data/memory_short_term.csv')
print(f'Stored {results[\"processed_count\"]} sessions in Redis')

# Process long-term memory (PostgreSQL + Vector DB)
results = processor.process_long_term_memory('data/memory_long_term.csv')
print(f'Stored {results[\"processed_count\"]} memories with embeddings')
"
```

### Example 3: Monitor Streaming Processing
```bash
# Start streaming in background
nohup python stream_processor.py --watch-dir data/incoming > etl.log 2>&1 &

# Monitor logs
tail -f etl.log

# Check Redis for session data
redis-cli keys "memory:short_term:*"

# Check PostgreSQL for campaign data
psql -U your_username -d purple_merit -c "SELECT COUNT(*) FROM campaigns;"
```

## 🔧 Troubleshooting

### Common Issues

1. **Database Connection Errors**
   ```bash
   # Test PostgreSQL connection
   psql -h localhost -U your_username -d purple_merit -c "SELECT 1;"
   
   # Test Redis connection
   redis-cli ping
   
   # Test Neo4j connection
   cypher-shell -u neo4j -p your_password "RETURN 1;"
   ```

2. **Missing Dependencies**
   ```bash
   # Reinstall requirements
   pip install -r requirements.txt --force-reinstall
   
   # Check Python version
   python --version  # Should be 3.8+
   ```

3. **Permission Issues**
   ```bash
   # Fix file permissions
   chmod +x *.py
   chmod 755 data/
   ```

4. **Memory Issues**
   ```bash
   # Reduce batch size
   python ingest_campaigns.py --batch-size=100
   
   # Monitor memory usage
   python -c "
   import psutil
   print(f'Memory usage: {psutil.virtual_memory().percent}%')
   "
   ```

### Debug Mode
```bash
# Enable debug logging
export LOG_LEVEL=DEBUG
python main_etl.py --mode=seed --log-level=DEBUG

# Or set in .env file
echo "LOG_LEVEL=DEBUG" >> .env
```

## 📈 Monitoring & Metrics

### Check Processing Status
```bash
# PostgreSQL statistics
psql -U your_username -d purple_merit -c "
SELECT 
    'campaigns' as table_name, COUNT(*) as record_count 
FROM campaigns
UNION ALL
SELECT 
    'leads' as table_name, COUNT(*) as record_count 
FROM leads
UNION ALL
SELECT 
    'interactions' as table_name, COUNT(*) as record_count 
FROM interactions;
"

# Redis session count
redis-cli keys "memory:short_term:*" | wc -l

# Neo4j node count
cypher-shell -u neo4j -p your_password "MATCH (n) RETURN labels(n), count(n);"
```

### Performance Monitoring
```bash
# Monitor processing time
time python ingest_campaigns.py --csv-file large_campaigns.csv --mode=seed

# Check database performance
psql -U your_username -d purple_merit -c "
SELECT 
    schemaname,
    tablename,
    attname,
    n_distinct,
    correlation
FROM pg_stats 
WHERE tablename IN ('campaigns', 'leads', 'interactions')
ORDER BY tablename, attname;
"
```

## 🎯 Next Steps

1. **Implement Missing Processors**: Complete `_process_leads`, `_process_interactions`, and `_process_semantic_triples` methods
2. **Add Data Validation**: Implement comprehensive data quality checks
3. **Set Up Monitoring**: Configure Prometheus/Grafana for ETL metrics
4. **Add Error Recovery**: Implement retry logic and dead letter queues
5. **Performance Optimization**: Add parallel processing and connection pooling
6. **Security**: Add encryption and access controls

---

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
├── stream_processor.py
└── main_etl.py             # Main runner script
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
