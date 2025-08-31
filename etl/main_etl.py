#!/usr/bin/env python3
"""
Main ETL runner for Purple Merit data ingestion
"""

import argparse
import asyncio
import logging
import os
import sys
from pathlib import Path

# Add the current directory to Python path for imports
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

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
        campaigns_file = Path(f"{data_dir}/campaigns.csv")
        if campaigns_file.exists():
            print("📊 Processing campaigns...")
            campaign_processor = CampaignProcessor()
            results = campaign_processor.process_csv_file(str(campaigns_file), batch_size)
            print(f"✅ Processed {results['processed_count']} campaigns")
        else:
            print("⚠️  No campaigns.csv found, skipping...")
        
        # Process memory data
        memory_file = Path(f"{data_dir}/memory_short_term.csv")
        if memory_file.exists():
            print("🧠 Processing short-term memory...")
            memory_processor = MemoryProcessor()
            results = memory_processor.process_short_term_memory(str(memory_file))
            print(f"✅ Processed {results['processed_count']} memory records")
        else:
            print("⚠️  No memory_short_term.csv found, skipping...")
        
        # Process long-term memory
        long_term_memory_file = Path(f"{data_dir}/memory_long_term.csv")
        if long_term_memory_file.exists():
            print("🧠 Processing long-term memory...")
            memory_processor = MemoryProcessor()
            results = memory_processor.process_long_term_memory(str(long_term_memory_file))
            print(f"✅ Processed {results['processed_count']} long-term memories")
        else:
            print("⚠️  No memory_long_term.csv found, skipping...")
        
        # Process episodic memory
        episodic_memory_file = Path(f"{data_dir}/memory_episodic.csv")
        if episodic_memory_file.exists():
            print("🧠 Processing episodic memory...")
            memory_processor = MemoryProcessor()
            results = memory_processor.process_episodic_memory(str(episodic_memory_file))
            print(f"✅ Processed {results['processed_count']} episodic memories")
        else:
            print("⚠️  No memory_episodic.csv found, skipping...")
        
        print("🎉 Seed ingestion completed successfully!")
        
    except Exception as e:
        print(f"❌ Error during seed ingestion: {e}")
        raise
    finally:
        close_connections()

async def run_streaming_ingestion(watch_dir: str):
    """Run continuous streaming ingestion"""
    print("🔄 Starting streaming ingestion...")
    print(f"📁 Watching directory: {watch_dir}")
    
    # Create watch directory if it doesn't exist
    Path(watch_dir).mkdir(parents=True, exist_ok=True)
    
    # Initialize database connections
    initialize_connections()
    
    try:
        # Create and start stream processor
        processor = StreamProcessor(watch_directory=watch_dir)
        print("👀 File watcher started. Add CSV files to the watch directory to trigger processing.")
        print("Press Ctrl+C to stop...")
        await processor.start()
    except KeyboardInterrupt:
        print("\n⏹️  Stopping streaming ingestion...")
    except Exception as e:
        print(f"❌ Error during streaming ingestion: {e}")
        raise
    finally:
        close_connections()

def validate_environment():
    """Validate that required environment variables are set"""
    required_vars = [
        'POSTGRES_HOST', 'POSTGRES_DB', 'POSTGRES_USER', 'POSTGRES_PASSWORD',
        'REDIS_HOST', 'NEO4J_URI', 'NEO4J_USER', 'NEO4J_PASSWORD'
    ]
    
    missing_vars = []
    for var in required_vars:
        if not os.getenv(var):
            missing_vars.append(var)
    
    if missing_vars:
        print("❌ Missing required environment variables:")
        for var in missing_vars:
            print(f"   - {var}")
        print("\nPlease set these variables in your .env file or environment.")
        return False
    
    return True

def main():
    parser = argparse.ArgumentParser(
        description='Purple Merit ETL Service',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Run seed ingestion with sample data
  python main_etl.py --mode=seed --data-dir data/sample

  # Run streaming ingestion
  python main_etl.py --mode=stream --watch-dir data/incoming

  # Run with custom batch size and debug logging
  python main_etl.py --mode=seed --data-dir data/sample --batch-size=500 --log-level=DEBUG
        """
    )
    
    parser.add_argument('--mode', choices=['seed', 'stream'], required=True,
                       help='Ingestion mode: seed (one-time) or stream (continuous)')
    parser.add_argument('--data-dir', default='./data/sample',
                       help='Directory containing CSV files (for seed mode)')
    parser.add_argument('--watch-dir', default='./data/incoming',
                       help='Directory to watch for new files (for stream mode)')
    parser.add_argument('--batch-size', type=int, default=1000,
                       help='Batch size for processing')
    parser.add_argument('--log-level', default='INFO',
                       choices=['DEBUG', 'INFO', 'WARNING', 'ERROR'],
                       help='Logging level')
    parser.add_argument('--skip-validation', action='store_true',
                       help='Skip environment validation')
    
    args = parser.parse_args()
    
    # Setup logging
    setup_logging(args.log_level)
    
    # Validate environment (unless skipped)
    if not args.skip_validation and not validate_environment():
        sys.exit(1)
    
    try:
        if args.mode == 'seed':
            run_seed_ingestion(args.data_dir, args.batch_size)
        elif args.mode == 'stream':
            asyncio.run(run_streaming_ingestion(args.watch_dir))
    except KeyboardInterrupt:
        print("\n⏹️  Operation interrupted by user")
        sys.exit(0)
    except Exception as e:
        print(f"❌ Fatal error: {e}")
        sys.exit(1)

if __name__ == '__main__':
    main()
