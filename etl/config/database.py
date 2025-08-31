"""
Database configuration and connection management for ETL microservice.
"""

import os
import asyncio
from typing import Dict, Any
from contextlib import asynccontextmanager
import psycopg2
from psycopg2.pool import SimpleConnectionPool
import redis
from neo4j import GraphDatabase
import boto3
from pymilvus import connections
import structlog

logger = structlog.get_logger(__name__)

class DatabaseConfig:
    """Database configuration and connection management."""
    
    def __init__(self):
        self.postgres_pool = None
        self.redis_client = None
        self.neo4j_driver = None
        self.s3_client = None
        self.milvus_connection = None
        
    def initialize_connections(self):
        """Initialize all database connections."""
        try:
            # PostgreSQL connection pool
            self.postgres_pool = SimpleConnectionPool(
                minconn=1,
                maxconn=20,
                host=os.getenv('POSTGRES_HOST', 'localhost'),
                port=os.getenv('POSTGRES_PORT', 5432),
                database=os.getenv('POSTGRES_DB', 'purple_merit'),
                user=os.getenv('POSTGRES_USER', 'postgres'),
                password=os.getenv('POSTGRES_PASSWORD', 'password')
            )
            
            # Redis connection
            self.redis_client = redis.Redis(
                host=os.getenv('REDIS_HOST', 'localhost'),
                port=int(os.getenv('REDIS_PORT', 6379)),
                password=os.getenv('REDIS_PASSWORD'),
                decode_responses=True,
                socket_connect_timeout=5,
                socket_timeout=5
            )
            
            # Neo4j connection
            self.neo4j_driver = GraphDatabase.driver(
                uri=os.getenv('NEO4J_URI', 'bolt://localhost:7687'),
                auth=(
                    os.getenv('NEO4J_USER', 'neo4j'),
                    os.getenv('NEO4J_PASSWORD', 'password')
                )
            )
            
            # S3 client
            self.s3_client = boto3.client(
                's3',
                aws_access_key_id=os.getenv('AWS_ACCESS_KEY_ID'),
                aws_secret_access_key=os.getenv('AWS_SECRET_ACCESS_KEY'),
                region_name=os.getenv('AWS_REGION', 'us-east-1')
            )
            
            # Milvus connection
            connections.connect(
                alias="default",
                host=os.getenv('MILVUS_HOST', 'localhost'),
                port=os.getenv('MILVUS_PORT', 19530)
            )
            self.milvus_connection = connections.get_connection("default")
            
            logger.info("All database connections initialized successfully")
            
        except Exception as e:
            logger.error(f"Failed to initialize database connections: {e}")
            raise
    
    def get_postgres_connection(self):
        """Get a PostgreSQL connection from the pool."""
        if not self.postgres_pool:
            raise RuntimeError("PostgreSQL pool not initialized")
        return self.postgres_pool.getconn()
    
    def return_postgres_connection(self, conn):
        """Return a PostgreSQL connection to the pool."""
        if self.postgres_pool:
            self.postgres_pool.putconn(conn)
    
    def get_redis_client(self):
        """Get Redis client."""
        if not self.redis_client:
            raise RuntimeError("Redis client not initialized")
        return self.redis_client
    
    def get_neo4j_driver(self):
        """Get Neo4j driver."""
        if not self.neo4j_driver:
            raise RuntimeError("Neo4j driver not initialized")
        return self.neo4j_driver
    
    def get_s3_client(self):
        """Get S3 client."""
        if not self.s3_client:
            raise RuntimeError("S3 client not initialized")
        return self.s3_client
    
    def get_milvus_connection(self):
        """Get Milvus connection."""
        if not self.milvus_connection:
            raise RuntimeError("Milvus connection not initialized")
        return self.milvus_connection
    
    def close_connections(self):
        """Close all database connections."""
        try:
            if self.postgres_pool:
                self.postgres_pool.closeall()
                logger.info("PostgreSQL pool closed")
            
            if self.redis_client:
                self.redis_client.close()
                logger.info("Redis connection closed")
            
            if self.neo4j_driver:
                self.neo4j_driver.close()
                logger.info("Neo4j driver closed")
            
            if self.milvus_connection:
                connections.disconnect("default")
                logger.info("Milvus connection closed")
                
        except Exception as e:
            logger.error(f"Error closing database connections: {e}")

# Global database configuration instance
db_config = DatabaseConfig()

@asynccontextmanager
async def get_postgres_connection():
    """Async context manager for PostgreSQL connections."""
    conn = db_config.get_postgres_connection()
    try:
        yield conn
    finally:
        db_config.return_postgres_connection(conn)

def create_tables():
    """Create all necessary tables in PostgreSQL."""
    create_campaigns_table = """
    CREATE TABLE IF NOT EXISTS campaigns (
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
    """
    
    create_leads_table = """
    CREATE TABLE IF NOT EXISTS leads (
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
    """
    
    create_interactions_table = """
    CREATE TABLE IF NOT EXISTS interactions (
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
    """
    
    create_conversions_table = """
    CREATE TABLE IF NOT EXISTS conversions (
        conversion_id VARCHAR(50) PRIMARY KEY,
        lead_id VARCHAR(50) REFERENCES leads(lead_id),
        campaign_id VARCHAR(50) REFERENCES campaigns(campaign_id),
        conversion_date TIMESTAMP,
        conversion_type VARCHAR(100),
        conversion_value DECIMAL(10,2),
        attribution_model VARCHAR(50),
        created_at TIMESTAMP DEFAULT NOW()
    );
    """
    
    create_agent_actions_table = """
    CREATE TABLE IF NOT EXISTS agent_actions (
        action_id VARCHAR(50) PRIMARY KEY,
        agent_id VARCHAR(50),
        lead_id VARCHAR(50) REFERENCES leads(lead_id),
        action_type VARCHAR(100),
        action_timestamp TIMESTAMP,
        action_details JSONB,
        outcome VARCHAR(100),
        created_at TIMESTAMP DEFAULT NOW()
    );
    """
    
    create_campaign_daily_table = """
    CREATE TABLE IF NOT EXISTS campaign_daily (
        id SERIAL PRIMARY KEY,
        campaign_id VARCHAR(50) REFERENCES campaigns(campaign_id),
        date DATE,
        impressions INTEGER,
        clicks INTEGER,
        conversions INTEGER,
        spend DECIMAL(10,2),
        ctr DECIMAL(5,4),
        conversion_rate DECIMAL(5,4),
        created_at TIMESTAMP DEFAULT NOW()
    );
    """
    
    create_segments_table = """
    CREATE TABLE IF NOT EXISTS segments (
        segment_id VARCHAR(50) PRIMARY KEY,
        name VARCHAR(255),
        description TEXT,
        criteria JSONB,
        lead_count INTEGER,
        created_at TIMESTAMP DEFAULT NOW(),
        updated_at TIMESTAMP DEFAULT NOW()
    );
    """
    
    create_security_auth_events_table = """
    CREATE TABLE IF NOT EXISTS security_auth_events (
        event_id VARCHAR(50) PRIMARY KEY,
        user_id VARCHAR(50),
        event_type VARCHAR(100),
        event_timestamp TIMESTAMP,
        ip_address INET,
        user_agent TEXT,
        success BOOLEAN,
        failure_reason TEXT,
        created_at TIMESTAMP DEFAULT NOW()
    );
    """
    
    create_transport_logs_table = """
    CREATE TABLE IF NOT EXISTS transport_logs (
        log_id VARCHAR(50) PRIMARY KEY,
        timestamp TIMESTAMP,
        log_level VARCHAR(20),
        service_name VARCHAR(100),
        message TEXT,
        metadata JSONB,
        created_at TIMESTAMP DEFAULT NOW()
    );
    """
    
    tables = [
        create_campaigns_table,
        create_leads_table,
        create_interactions_table,
        create_conversions_table,
        create_agent_actions_table,
        create_campaign_daily_table,
        create_segments_table,
        create_security_auth_events_table,
        create_transport_logs_table
    ]
    
    with get_postgres_connection() as conn:
        with conn.cursor() as cursor:
            for table_sql in tables:
                cursor.execute(table_sql)
            conn.commit()
    
    logger.info("All tables created successfully")

def create_neo4j_constraints():
    """Create Neo4j constraints and indexes."""
    with db_config.get_neo4j_driver().session() as session:
        # Create constraints
        session.run("CREATE CONSTRAINT IF NOT EXISTS FOR (e:Entity) REQUIRE e.id IS UNIQUE")
        session.run("CREATE CONSTRAINT IF NOT EXISTS FOR (r:Relationship) REQUIRE r.id IS UNIQUE")
        
        # Create indexes
        session.run("CREATE INDEX IF NOT EXISTS FOR (e:Entity) ON (e.type)")
        session.run("CREATE INDEX IF NOT EXISTS FOR (r:RELATES_TO) ON (r.type)")
        
    logger.info("Neo4j constraints and indexes created successfully")

def create_milvus_collections():
    """Create Milvus collections for vector storage."""
    from pymilvus import Collection, FieldSchema, CollectionSchema, DataType
    
    # Lead embeddings collection
    lead_fields = [
        FieldSchema(name="id", dtype=DataType.VARCHAR, is_primary=True, max_length=50),
        FieldSchema(name="embedding", dtype=DataType.FLOAT_VECTOR, dim=768)
    ]
    lead_schema = CollectionSchema(fields=lead_fields, description="Lead embeddings")
    
    try:
        lead_collection = Collection(name="lead_embeddings", schema=lead_schema)
        lead_collection.create_index(field_name="embedding", index_params={
            "metric_type": "COSINE",
            "index_type": "IVF_FLAT",
            "params": {"nlist": 1024}
        })
        logger.info("Milvus lead embeddings collection created successfully")
    except Exception as e:
        logger.warning(f"Lead embeddings collection may already exist: {e}")
    
    # Conversation embeddings collection
    conv_fields = [
        FieldSchema(name="id", dtype=DataType.VARCHAR, is_primary=True, max_length=50),
        FieldSchema(name="embedding", dtype=DataType.FLOAT_VECTOR, dim=768)
    ]
    conv_schema = CollectionSchema(fields=conv_fields, description="Conversation embeddings")
    
    try:
        conv_collection = Collection(name="conversation_embeddings", schema=conv_schema)
        conv_collection.create_index(field_name="embedding", index_params={
            "metric_type": "COSINE",
            "index_type": "IVF_FLAT",
            "params": {"nlist": 1024}
        })
        logger.info("Milvus conversation embeddings collection created successfully")
    except Exception as e:
        logger.warning(f"Conversation embeddings collection may already exist: {e}")

def initialize_databases():
    """Initialize all databases with schemas and constraints."""
    try:
        db_config.initialize_connections()
        create_tables()
        create_neo4j_constraints()
        create_milvus_collections()
        logger.info("All databases initialized successfully")
    except Exception as e:
        logger.error(f"Failed to initialize databases: {e}")
        raise
