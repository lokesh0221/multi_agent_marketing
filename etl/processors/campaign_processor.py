"""
Campaign data processor for ETL pipeline.
"""

import pandas as pd
from typing import List, Dict, Any, Optional
import structlog
from ..config.database import db_config, get_postgres_connection
from ..config.schemas import validate_data, CampaignSchema
from ..config.mappings import get_mapping, transform_csv_data
from ..utils.csv_parser import read_csv_file
from ..utils.data_validator import validate_data_quality

logger = structlog.get_logger(__name__)

class CampaignProcessor:
    """Processor for campaign data ingestion."""
    
    def __init__(self):
        self.mapping = get_mapping('campaigns.csv')
        self.table_name = 'campaigns'
        self.schema_name = 'campaigns'
    
    def process_csv_file(self, csv_file_path: str, batch_size: int = 1000) -> Dict[str, Any]:
        """Process campaign CSV file and ingest into PostgreSQL."""
        logger.info(f"Starting campaign data processing for {csv_file_path}")
        
        try:
            # Read CSV file
            df = read_csv_file(csv_file_path)
            logger.info(f"Read {len(df)} campaign records from CSV")
            
            # Transform data
            transformed_data = transform_csv_data('campaigns.csv', df.to_dict('records'))
            logger.info(f"Transformed {len(transformed_data)} campaign records")
            
            # Validate data quality
            validation_results = validate_data_quality(transformed_data, self.schema_name)
            logger.info(f"Data quality validation: {validation_results}")
            
            # Ingest into PostgreSQL
            ingestion_results = self._ingest_to_postgres(transformed_data, batch_size)
            
            # Store metadata in S3
            metadata_results = self._store_metadata_in_s3(csv_file_path, transformed_data)
            
            results = {
                'total_records': len(transformed_data),
                'ingestion_results': ingestion_results,
                'validation_results': validation_results,
                'metadata_results': metadata_results,
                'status': 'success'
            }
            
            logger.info(f"Campaign processing completed successfully", **results)
            return results
            
        except Exception as e:
            logger.error(f"Campaign processing failed: {e}")
            return {
                'status': 'error',
                'error': str(e),
                'total_records': 0
            }
    
    def _ingest_to_postgres(self, data: List[Dict[str, Any]], batch_size: int) -> Dict[str, Any]:
        """Ingest campaign data into PostgreSQL."""
        logger.info(f"Ingesting {len(data)} campaign records to PostgreSQL")
        
        try:
            with get_postgres_connection() as conn:
                with conn.cursor() as cursor:
                    
                    # Prepare insert statement
                    columns = list(data[0].keys()) if data else []
                    placeholders = ', '.join(['%s'] * len(columns))
                    insert_sql = f"""
                        INSERT INTO {self.table_name} ({', '.join(columns)})
                        VALUES ({placeholders})
                        ON CONFLICT (campaign_id) 
                        DO UPDATE SET
                            name = EXCLUDED.name,
                            objective = EXCLUDED.objective,
                            start_date = EXCLUDED.start_date,
                            end_date = EXCLUDED.end_date,
                            channel_mix = EXCLUDED.channel_mix,
                            budgets = EXCLUDED.budgets,
                            owner_email = EXCLUDED.owner_email,
                            primary_region = EXCLUDED.primary_region,
                            target_personas = EXCLUDED.target_personas,
                            kpi = EXCLUDED.kpi,
                            updated_at = NOW()
                    """
                    
                    # Process in batches
                    total_inserted = 0
                    total_updated = 0
                    
                    for i in range(0, len(data), batch_size):
                        batch = data[i:i + batch_size]
                        
                        # Prepare batch data
                        batch_values = []
                        for record in batch:
                            row_values = []
                            for column in columns:
                                value = record.get(column)
                                row_values.append(value)
                            batch_values.append(row_values)
                        
                        # Execute batch insert
                        cursor.executemany(insert_sql, batch_values)
                        
                        # Count affected rows
                        affected_rows = cursor.rowcount
                        total_inserted += affected_rows
                        
                        logger.info(f"Processed batch {i//batch_size + 1}: {len(batch)} records")
                    
                    conn.commit()
                    
                    results = {
                        'total_records': len(data),
                        'inserted': total_inserted,
                        'batch_size': batch_size,
                        'status': 'success'
                    }
                    
                    logger.info(f"PostgreSQL ingestion completed", **results)
                    return results
                    
        except Exception as e:
            logger.error(f"PostgreSQL ingestion failed: {e}")
            raise
    
    def _store_metadata_in_s3(self, csv_file_path: str, data: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Store campaign metadata in S3."""
        try:
            s3_client = db_config.get_s3_client()
            bucket_name = 'purple-merit-metadata'
            
            # Create metadata summary
            metadata = {
                'file_path': csv_file_path,
                'table_name': self.table_name,
                'total_records': len(data),
                'processed_at': pd.Timestamp.now().isoformat(),
                'schema_version': '1.0',
                'data_summary': {
                    'campaign_count': len(data),
                    'unique_campaigns': len(set(record.get('campaign_id') for record in data)),
                    'date_range': {
                        'earliest_start': min(record.get('start_date') for record in data if record.get('start_date')),
                        'latest_end': max(record.get('end_date') for record in data if record.get('end_date'))
                    }
                }
            }
            
            # Upload to S3
            key = f"campaigns/metadata_{pd.Timestamp.now().strftime('%Y%m%d_%H%M%S')}.json"
            s3_client.put_object(
                Bucket=bucket_name,
                Key=key,
                Body=str(metadata),
                ContentType='application/json'
            )
            
            results = {
                's3_bucket': bucket_name,
                's3_key': key,
                'status': 'success'
            }
            
            logger.info(f"Metadata stored in S3", **results)
            return results
            
        except Exception as e:
            logger.error(f"S3 metadata storage failed: {e}")
            return {
                'status': 'error',
                'error': str(e)
            }
    
    def validate_campaign_data(self, data: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Validate campaign data against schema."""
        validation_results = {
            'total_records': len(data),
            'valid_records': 0,
            'invalid_records': 0,
            'errors': []
        }
        
        for i, record in enumerate(data):
            try:
                # Validate against schema
                validated_record = validate_data(record, self.schema_name)
                validation_results['valid_records'] += 1
                
            except Exception as e:
                validation_results['invalid_records'] += 1
                validation_results['errors'].append({
                    'record_index': i,
                    'campaign_id': record.get('campaign_id'),
                    'error': str(e)
                })
        
        return validation_results
    
    def get_campaign_statistics(self) -> Dict[str, Any]:
        """Get campaign statistics from database."""
        try:
            with get_postgres_connection() as conn:
                with conn.cursor() as cursor:
                    
                    # Get basic statistics
                    cursor.execute(f"""
                        SELECT 
                            COUNT(*) as total_campaigns,
                            COUNT(CASE WHEN start_date IS NOT NULL THEN 1 END) as campaigns_with_start_date,
                            COUNT(CASE WHEN end_date IS NOT NULL THEN 1 END) as campaigns_with_end_date,
                            COUNT(CASE WHEN start_date <= CURRENT_DATE AND end_date >= CURRENT_DATE THEN 1 END) as active_campaigns,
                            COUNT(DISTINCT primary_region) as unique_regions,
                            COUNT(DISTINCT owner_email) as unique_owners
                        FROM {self.table_name}
                    """)
                    
                    stats = cursor.fetchone()
                    
                    # Get campaign types
                    cursor.execute(f"""
                        SELECT 
                            objective,
                            COUNT(*) as count
                        FROM {self.table_name}
                        WHERE objective IS NOT NULL
                        GROUP BY objective
                        ORDER BY count DESC
                        LIMIT 10
                    """)
                    
                    campaign_types = cursor.fetchall()
                    
                    results = {
                        'total_campaigns': stats[0],
                        'campaigns_with_start_date': stats[1],
                        'campaigns_with_end_date': stats[2],
                        'active_campaigns': stats[3],
                        'unique_regions': stats[4],
                        'unique_owners': stats[5],
                        'campaign_types': dict(campaign_types)
                    }
                    
                    return results
                    
        except Exception as e:
            logger.error(f"Failed to get campaign statistics: {e}")
            return {
                'error': str(e)
            }
    
    def cleanup_old_campaigns(self, days_old: int = 365) -> Dict[str, Any]:
        """Clean up old campaign data."""
        try:
            with get_postgres_connection() as conn:
                with conn.cursor() as cursor:
                    
                    # Count records to be deleted
                    cursor.execute(f"""
                        SELECT COUNT(*) 
                        FROM {self.table_name} 
                        WHERE end_date < CURRENT_DATE - INTERVAL '{days_old} days'
                    """)
                    
                    count_to_delete = cursor.fetchone()[0]
                    
                    if count_to_delete > 0:
                        # Delete old records
                        cursor.execute(f"""
                            DELETE FROM {self.table_name} 
                            WHERE end_date < CURRENT_DATE - INTERVAL '{days_old} days'
                        """)
                        
                        deleted_count = cursor.rowcount
                        conn.commit()
                        
                        results = {
                            'deleted_records': deleted_count,
                            'days_old': days_old,
                            'status': 'success'
                        }
                        
                        logger.info(f"Cleaned up {deleted_count} old campaign records")
                        return results
                    else:
                        return {
                            'deleted_records': 0,
                            'days_old': days_old,
                            'status': 'no_records_to_delete'
                        }
                        
        except Exception as e:
            logger.error(f"Campaign cleanup failed: {e}")
            return {
                'status': 'error',
                'error': str(e)
            }
