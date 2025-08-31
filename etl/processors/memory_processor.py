"""
Memory data processor for ETL pipeline.
Handles short-term, long-term, and episodic memory data.
"""

import pandas as pd
import json
import numpy as np
from typing import List, Dict, Any, Optional
import structlog
from sentence_transformers import SentenceTransformer
from ..config.database import db_config, get_postgres_connection
from ..config.schemas import validate_data
from ..config.mappings import get_mapping, transform_csv_data
from ..utils.csv_parser import read_csv_file
from ..utils.data_validator import validate_data_quality

logger = structlog.get_logger(__name__)

class MemoryProcessor:
    """Processor for memory data ingestion across different stores."""
    
    def __init__(self):
        self.embedding_model = SentenceTransformer('all-MiniLM-L6-v2')
        self.redis_client = db_config.get_redis_client()
        self.neo4j_driver = db_config.get_neo4j_driver()
        
    def process_short_term_memory(self, csv_file_path: str) -> Dict[str, Any]:
        """Process short-term memory data to Redis with TTL."""
        logger.info(f"Processing short-term memory from {csv_file_path}")
        
        try:
            # Read and transform data
            df = read_csv_file(csv_file_path)
            transformed_data = transform_csv_data('memory_short_term.csv', df.to_dict('records'))
            
            # Validate data
            validation_results = validate_data_quality(transformed_data, 'memory_short_term')
            
            # Store in Redis with TTL
            redis_results = self._store_short_term_in_redis(transformed_data)
            
            results = {
                'total_records': len(transformed_data),
                'validation_results': validation_results,
                'redis_results': redis_results,
                'status': 'success'
            }
            
            logger.info(f"Short-term memory processing completed", **results)
            return results
            
        except Exception as e:
            logger.error(f"Short-term memory processing failed: {e}")
            return {'status': 'error', 'error': str(e)}
    
    def process_long_term_memory(self, csv_file_path: str, batch_size: int = 1000) -> Dict[str, Any]:
        """Process long-term memory data to PostgreSQL and vector DB."""
        logger.info(f"Processing long-term memory from {csv_file_path}")
        
        try:
            # Read and transform data
            df = read_csv_file(csv_file_path)
            transformed_data = transform_csv_data('memory_long_term.csv', df.to_dict('records'))
            
            # Validate data
            validation_results = validate_data_quality(transformed_data, 'memory_long_term')
            
            # Store in PostgreSQL
            postgres_results = self._store_long_term_in_postgres(transformed_data, batch_size)
            
            # Generate and store embeddings in vector DB
            vector_results = self._store_long_term_embeddings(transformed_data)
            
            results = {
                'total_records': len(transformed_data),
                'validation_results': validation_results,
                'postgres_results': postgres_results,
                'vector_results': vector_results,
                'status': 'success'
            }
            
            logger.info(f"Long-term memory processing completed", **results)
            return results
            
        except Exception as e:
            logger.error(f"Long-term memory processing failed: {e}")
            return {'status': 'error', 'error': str(e)}
    
    def process_episodic_memory(self, csv_file_path: str, batch_size: int = 1000) -> Dict[str, Any]:
        """Process episodic memory data to PostgreSQL."""
        logger.info(f"Processing episodic memory from {csv_file_path}")
        
        try:
            # Read and transform data
            df = read_csv_file(csv_file_path)
            transformed_data = transform_csv_data('memory_episodic.csv', df.to_dict('records'))
            
            # Validate data
            validation_results = validate_data_quality(transformed_data, 'memory_episodic')
            
            # Store in PostgreSQL
            postgres_results = self._store_episodic_in_postgres(transformed_data, batch_size)
            
            # Store episode summaries in vector DB
            vector_results = self._store_episodic_embeddings(transformed_data)
            
            results = {
                'total_records': len(transformed_data),
                'validation_results': validation_results,
                'postgres_results': postgres_results,
                'vector_results': vector_results,
                'status': 'success'
            }
            
            logger.info(f"Episodic memory processing completed", **results)
            return results
            
        except Exception as e:
            logger.error(f"Episodic memory processing failed: {e}")
            return {'status': 'error', 'error': str(e)}
    
    def _store_short_term_in_redis(self, data: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Store short-term memory data in Redis with TTL."""
        logger.info(f"Storing {len(data)} short-term memory records in Redis")
        
        try:
            stored_count = 0
            error_count = 0
            
            for record in data:
                try:
                    session_id = record.get('session_id')
                    ttl_seconds = record.get('ttl_seconds', 3600)  # Default 1 hour
                    memory_data = record.get('memory_data', {})
                    
                    if session_id and memory_data:
                        # Store in Redis with TTL
                        key = f"memory:short_term:{session_id}"
                        value = json.dumps(memory_data)
                        
                        self.redis_client.setex(key, ttl_seconds, value)
                        stored_count += 1
                        
                except Exception as e:
                    error_count += 1
                    logger.error(f"Failed to store short-term memory record: {e}")
            
            results = {
                'stored_count': stored_count,
                'error_count': error_count,
                'status': 'success'
            }
            
            logger.info(f"Redis short-term memory storage completed", **results)
            return results
            
        except Exception as e:
            logger.error(f"Redis short-term memory storage failed: {e}")
            return {'status': 'error', 'error': str(e)}
    
    def _store_long_term_in_postgres(self, data: List[Dict[str, Any]], batch_size: int) -> Dict[str, Any]:
        """Store long-term memory data in PostgreSQL."""
        logger.info(f"Storing {len(data)} long-term memory records in PostgreSQL")
        
        try:
            with get_postgres_connection() as conn:
                with conn.cursor() as cursor:
                    
                    # Create table if not exists
                    create_table_sql = """
                    CREATE TABLE IF NOT EXISTS memory_long_term (
                        memory_id VARCHAR(50) PRIMARY KEY,
                        lead_id VARCHAR(50),
                        memory_type VARCHAR(100),
                        memory_content JSONB,
                        importance_score DECIMAL(3,2),
                        created_at TIMESTAMP,
                        last_accessed TIMESTAMP,
                        created_at_db TIMESTAMP DEFAULT NOW()
                    );
                    """
                    cursor.execute(create_table_sql)
                    
                    # Prepare insert statement
                    columns = ['memory_id', 'lead_id', 'memory_type', 'memory_content', 
                             'importance_score', 'created_at', 'last_accessed']
                    placeholders = ', '.join(['%s'] * len(columns))
                    
                    insert_sql = f"""
                        INSERT INTO memory_long_term ({', '.join(columns)})
                        VALUES ({placeholders})
                        ON CONFLICT (memory_id) 
                        DO UPDATE SET
                            memory_content = EXCLUDED.memory_content,
                            importance_score = EXCLUDED.importance_score,
                            last_accessed = EXCLUDED.last_accessed
                    """
                    
                    # Process in batches
                    total_inserted = 0
                    
                    for i in range(0, len(data), batch_size):
                        batch = data[i:i + batch_size]
                        
                        batch_values = []
                        for record in batch:
                            row_values = []
                            for column in columns:
                                value = record.get(column)
                                row_values.append(value)
                            batch_values.append(row_values)
                        
                        cursor.executemany(insert_sql, batch_values)
                        total_inserted += len(batch)
                    
                    conn.commit()
                    
                    results = {
                        'total_records': len(data),
                        'inserted': total_inserted,
                        'status': 'success'
                    }
                    
                    logger.info(f"PostgreSQL long-term memory storage completed", **results)
                    return results
                    
        except Exception as e:
            logger.error(f"PostgreSQL long-term memory storage failed: {e}")
            return {'status': 'error', 'error': str(e)}
    
    def _store_long_term_embeddings(self, data: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Generate and store long-term memory embeddings in vector DB."""
        logger.info(f"Generating embeddings for {len(data)} long-term memory records")
        
        try:
            from pymilvus import Collection
            
            # Get collection
            collection = Collection("memory_long_term_embeddings")
            collection.load()
            
            stored_count = 0
            error_count = 0
            
            for record in data:
                try:
                    memory_id = record.get('memory_id')
                    memory_content = record.get('memory_content', {})
                    
                    if memory_id and memory_content:
                        # Generate text for embedding
                        text_for_embedding = self._extract_text_from_memory(memory_content)
                        
                        if text_for_embedding:
                            # Generate embedding
                            embedding = self.embedding_model.encode([text_for_embedding])[0]
                            
                            # Insert into vector DB
                            collection.insert([
                                [memory_id],
                                [embedding.tolist()]
                            ])
                            
                            stored_count += 1
                
                except Exception as e:
                    error_count += 1
                    logger.error(f"Failed to store long-term memory embedding: {e}")
            
            results = {
                'stored_count': stored_count,
                'error_count': error_count,
                'status': 'success'
            }
            
            logger.info(f"Long-term memory embeddings storage completed", **results)
            return results
            
        except Exception as e:
            logger.error(f"Long-term memory embeddings storage failed: {e}")
            return {'status': 'error', 'error': str(e)}
    
    def _store_episodic_in_postgres(self, data: List[Dict[str, Any]], batch_size: int) -> Dict[str, Any]:
        """Store episodic memory data in PostgreSQL."""
        logger.info(f"Storing {len(data)} episodic memory records in PostgreSQL")
        
        try:
            with get_postgres_connection() as conn:
                with conn.cursor() as cursor:
                    
                    # Create table if not exists
                    create_table_sql = """
                    CREATE TABLE IF NOT EXISTS memory_episodic (
                        episode_id VARCHAR(50) PRIMARY KEY,
                        lead_id VARCHAR(50),
                        conversation_id VARCHAR(50),
                        episode_summary TEXT,
                        key_events JSONB,
                        emotional_tone VARCHAR(50),
                        created_at TIMESTAMP,
                        created_at_db TIMESTAMP DEFAULT NOW()
                    );
                    """
                    cursor.execute(create_table_sql)
                    
                    # Prepare insert statement
                    columns = ['episode_id', 'lead_id', 'conversation_id', 'episode_summary', 
                             'key_events', 'emotional_tone', 'created_at']
                    placeholders = ', '.join(['%s'] * len(columns))
                    
                    insert_sql = f"""
                        INSERT INTO memory_episodic ({', '.join(columns)})
                        VALUES ({placeholders})
                        ON CONFLICT (episode_id) 
                        DO UPDATE SET
                            episode_summary = EXCLUDED.episode_summary,
                            key_events = EXCLUDED.key_events,
                            emotional_tone = EXCLUDED.emotional_tone
                    """
                    
                    # Process in batches
                    total_inserted = 0
                    
                    for i in range(0, len(data), batch_size):
                        batch = data[i:i + batch_size]
                        
                        batch_values = []
                        for record in batch:
                            row_values = []
                            for column in columns:
                                value = record.get(column)
                                row_values.append(value)
                            batch_values.append(row_values)
                        
                        cursor.executemany(insert_sql, batch_values)
                        total_inserted += len(batch)
                    
                    conn.commit()
                    
                    results = {
                        'total_records': len(data),
                        'inserted': total_inserted,
                        'status': 'success'
                    }
                    
                    logger.info(f"PostgreSQL episodic memory storage completed", **results)
                    return results
                    
        except Exception as e:
            logger.error(f"PostgreSQL episodic memory storage failed: {e}")
            return {'status': 'error', 'error': str(e)}
    
    def _store_episodic_embeddings(self, data: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Generate and store episodic memory embeddings in vector DB."""
        logger.info(f"Generating embeddings for {len(data)} episodic memory records")
        
        try:
            from pymilvus import Collection
            
            # Get collection
            collection = Collection("memory_episodic_embeddings")
            collection.load()
            
            stored_count = 0
            error_count = 0
            
            for record in data:
                try:
                    episode_id = record.get('episode_id')
                    episode_summary = record.get('episode_summary', '')
                    
                    if episode_id and episode_summary:
                        # Generate embedding
                        embedding = self.embedding_model.encode([episode_summary])[0]
                        
                        # Insert into vector DB
                        collection.insert([
                            [episode_id],
                            [embedding.tolist()]
                        ])
                        
                        stored_count += 1
                
                except Exception as e:
                    error_count += 1
                    logger.error(f"Failed to store episodic memory embedding: {e}")
            
            results = {
                'stored_count': stored_count,
                'error_count': error_count,
                'status': 'success'
            }
            
            logger.info(f"Episodic memory embeddings storage completed", **results)
            return results
            
        except Exception as e:
            logger.error(f"Episodic memory embeddings storage failed: {e}")
            return {'status': 'error', 'error': str(e)}
    
    def _extract_text_from_memory(self, memory_content: Dict[str, Any]) -> str:
        """Extract text content from memory for embedding generation."""
        if isinstance(memory_content, dict):
            # Extract relevant text fields
            text_parts = []
            
            if 'summary' in memory_content:
                text_parts.append(str(memory_content['summary']))
            
            if 'content' in memory_content:
                text_parts.append(str(memory_content['content']))
            
            if 'description' in memory_content:
                text_parts.append(str(memory_content['description']))
            
            if 'key_points' in memory_content:
                if isinstance(memory_content['key_points'], list):
                    text_parts.extend([str(point) for point in memory_content['key_points']])
                else:
                    text_parts.append(str(memory_content['key_points']))
            
            return ' '.join(text_parts)
        
        return str(memory_content)
    
    def search_similar_memories(self, query: str, memory_type: str = 'long_term', limit: int = 10) -> List[Dict[str, Any]]:
        """Search for similar memories using vector similarity."""
        try:
            from pymilvus import Collection
            
            # Generate query embedding
            query_embedding = self.embedding_model.encode([query])[0]
            
            # Get appropriate collection
            collection_name = f"memory_{memory_type}_embeddings"
            collection = Collection(collection_name)
            collection.load()
            
            # Search for similar vectors
            search_params = {
                "metric_type": "COSINE",
                "params": {"nprobe": 10}
            }
            
            results = collection.search(
                data=[query_embedding.tolist()],
                anns_field="embedding",
                param=search_params,
                limit=limit,
                output_fields=["id"]
            )
            
            # Get memory details from PostgreSQL
            memory_ids = [hit.entity.get('id') for hit in results[0]]
            
            with get_postgres_connection() as conn:
                with conn.cursor() as cursor:
                    table_name = f"memory_{memory_type}"
                    placeholders = ', '.join(['%s'] * len(memory_ids))
                    
                    cursor.execute(f"""
                        SELECT * FROM {table_name} 
                        WHERE memory_id IN ({placeholders})
                    """, memory_ids)
                    
                    columns = [desc[0] for desc in cursor.description]
                    memories = []
                    
                    for row in cursor.fetchall():
                        memory = dict(zip(columns, row))
                        memories.append(memory)
            
            return memories
            
        except Exception as e:
            logger.error(f"Memory search failed: {e}")
            return []
    
    def get_memory_statistics(self) -> Dict[str, Any]:
        """Get memory statistics from all stores."""
        try:
            stats = {}
            
            # Redis statistics
            redis_stats = self.redis_client.info('memory')
            stats['redis'] = {
                'used_memory': redis_stats.get('used_memory_human'),
                'total_keys': self.redis_client.dbsize()
            }
            
            # PostgreSQL statistics
            with get_postgres_connection() as conn:
                with conn.cursor() as cursor:
                    
                    # Long-term memory stats
                    cursor.execute("SELECT COUNT(*) FROM memory_long_term")
                    stats['long_term_count'] = cursor.fetchone()[0]
                    
                    # Episodic memory stats
                    cursor.execute("SELECT COUNT(*) FROM memory_episodic")
                    stats['episodic_count'] = cursor.fetchone()[0]
                    
                    # Memory by type
                    cursor.execute("""
                        SELECT memory_type, COUNT(*) 
                        FROM memory_long_term 
                        GROUP BY memory_type
                    """)
                    stats['memory_by_type'] = dict(cursor.fetchall())
            
            return stats
            
        except Exception as e:
            logger.error(f"Failed to get memory statistics: {e}")
            return {'error': str(e)}
