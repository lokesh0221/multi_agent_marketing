#!/usr/bin/env python3
"""
Campaign data ingestion script.
Usage: python ingest_campaigns.py --csv-file path/to/campaigns.csv --mode seed|stream
"""

import argparse
import os
import sys
import structlog
from pathlib import Path

# Add the etl directory to the Python path
sys.path.append(str(Path(__file__).parent))

from config.database import initialize_databases, db_config
from processors.campaign_processor import CampaignProcessor

# Configure logging
structlog.configure(
    processors=[
        structlog.stdlib.filter_by_level,
        structlog.stdlib.add_logger_name,
        structlog.stdlib.add_log_level,
        structlog.stdlib.PositionalArgumentsFormatter(),
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.processors.StackInfoRenderer(),
        structlog.processors.format_exc_info,
        structlog.processors.UnicodeDecoder(),
        structlog.processors.JSONRenderer()
    ],
    context_class=dict,
    logger_factory=structlog.stdlib.LoggerFactory(),
    wrapper_class=structlog.stdlib.BoundLogger,
    cache_logger_on_first_use=True,
)

logger = structlog.get_logger(__name__)

def main():
    """Main function for campaign data ingestion."""
    parser = argparse.ArgumentParser(description='Ingest campaign data from CSV')
    parser.add_argument('--csv-file', required=True, help='Path to campaigns CSV file')
    parser.add_argument('--mode', choices=['seed', 'stream'], default='seed', 
                       help='Ingestion mode: seed (one-time) or stream (continuous)')
    parser.add_argument('--batch-size', type=int, default=1000, 
                       help='Batch size for database operations')
    parser.add_argument('--validate-only', action='store_true', 
                       help='Only validate data without ingesting')
    
    args = parser.parse_args()
    
    # Validate CSV file exists
    if not os.path.exists(args.csv_file):
        logger.error(f"CSV file not found: {args.csv_file}")
        sys.exit(1)
    
    try:
        # Initialize databases
        logger.info("Initializing databases...")
        initialize_databases()
        
        # Initialize processor
        processor = CampaignProcessor()
        
        if args.mode == 'seed':
            # One-time ingestion
            logger.info(f"Starting seed ingestion for {args.csv_file}")
            
            if args.validate_only:
                # Only validate data
                logger.info("Running data validation only")
                df = processor.read_csv_file(args.csv_file)
                transformed_data = processor.transform_csv_data('campaigns.csv', df.to_dict('records'))
                validation_results = processor.validate_campaign_data(transformed_data)
                
                logger.info("Validation completed", **validation_results)
                
                if validation_results['invalid_records'] > 0:
                    logger.warning(f"Found {validation_results['invalid_records']} invalid records")
                    for error in validation_results['errors'][:10]:  # Show first 10 errors
                        logger.error(f"Validation error: {error}")
                
            else:
                # Full ingestion
                results = processor.process_csv_file(args.csv_file, args.batch_size)
                
                if results['status'] == 'success':
                    logger.info("Campaign ingestion completed successfully", **results)
                    
                    # Get statistics
                    stats = processor.get_campaign_statistics()
                    logger.info("Campaign statistics", **stats)
                    
                else:
                    logger.error("Campaign ingestion failed", **results)
                    sys.exit(1)
        
        elif args.mode == 'stream':
            # Continuous streaming ingestion
            logger.info("Starting streaming ingestion mode")
            
            # This would typically involve watching a directory or queue
            # For now, we'll just process the file once
            logger.warning("Streaming mode not fully implemented - processing file once")
            results = processor.process_csv_file(args.csv_file, args.batch_size)
            
            if results['status'] == 'success':
                logger.info("Streaming ingestion completed", **results)
            else:
                logger.error("Streaming ingestion failed", **results)
                sys.exit(1)
        
    except KeyboardInterrupt:
        logger.info("Ingestion interrupted by user")
        sys.exit(0)
    except Exception as e:
        logger.error(f"Campaign ingestion failed: {e}")
        sys.exit(1)
    finally:
        # Clean up database connections
        try:
            db_config.close_connections()
            logger.info("Database connections closed")
        except Exception as e:
            logger.error(f"Error closing database connections: {e}")

if __name__ == '__main__':
    main()
