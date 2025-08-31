#!/usr/bin/env python3
"""
Streaming data processor for continuous ETL pipeline.
Handles real-time data ingestion from multiple sources.
"""

import asyncio
import time
import os
import sys
import structlog
from pathlib import Path
from typing import Dict, Any, List
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler
import queue
import threading

# Add the etl directory to the Python path
sys.path.append(str(Path(__file__).parent))

from config.database import initialize_databases, db_config
from processors.campaign_processor import CampaignProcessor
from processors.memory_processor import MemoryProcessor
from utils.csv_parser import read_csv_file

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

class CSVFileHandler(FileSystemEventHandler):
    """File system event handler for CSV files."""
    
    def __init__(self, processor_queue: queue.Queue):
        self.processor_queue = processor_queue
        self.processed_files = set()
    
    def on_created(self, event):
        if not event.is_directory and event.src_path.endswith('.csv'):
            logger.info(f"New CSV file detected: {event.src_path}")
            self.processor_queue.put(('file_created', event.src_path))
    
    def on_modified(self, event):
        if not event.is_directory and event.src_path.endswith('.csv'):
            # Avoid processing the same file multiple times
            if event.src_path not in self.processed_files:
                logger.info(f"CSV file modified: {event.src_path}")
                self.processor_queue.put(('file_modified', event.src_path))
                self.processed_files.add(event.src_path)

class StreamProcessor:
    """Main streaming processor for continuous data ingestion."""
    
    def __init__(self, watch_directory: str = None):
        self.watch_directory = watch_directory or os.getenv('CSV_WATCH_DIR', './data')
        self.processor_queue = queue.Queue()
        self.running = False
        self.observer = None
        
        # Initialize processors
        self.campaign_processor = CampaignProcessor()
        self.memory_processor = MemoryProcessor()
        
        # File type to processor mapping
        self.processor_mapping = {
            'campaigns.csv': self.campaign_processor.process_csv_file,
            'leads.csv': self._process_leads,  # TODO: Implement leads processor
            'interactions.csv': self._process_interactions,  # TODO: Implement interactions processor
            'memory_short_term.csv': self.memory_processor.process_short_term_memory,
            'memory_long_term.csv': self.memory_processor.process_long_term_memory,
            'memory_episodic.csv': self.memory_processor.process_episodic_memory,
            'semantic_kg_triples.csv': self._process_semantic_triples,  # TODO: Implement semantic processor
        }
    
    async def start(self):
        """Start the streaming processor."""
        logger.info("Starting streaming processor")
        
        try:
            # Initialize databases
            initialize_databases()
            
            # Start file watcher if directory exists
            if os.path.exists(self.watch_directory):
                await self._start_file_watcher()
            
            # Start processing loop
            self.running = True
            await self._processing_loop()
            
        except Exception as e:
            logger.error(f"Failed to start streaming processor: {e}")
            raise
    
    async def _start_file_watcher(self):
        """Start file system watcher."""
        logger.info(f"Starting file watcher for directory: {self.watch_directory}")
        
        event_handler = CSVFileHandler(self.processor_queue)
        self.observer = Observer()
        self.observer.schedule(event_handler, self.watch_directory, recursive=True)
        self.observer.start()
        
        logger.info("File watcher started successfully")
    
    async def _processing_loop(self):
        """Main processing loop."""
        logger.info("Starting processing loop")
        
        while self.running:
            try:
                # Check for new files to process
                try:
                    event_type, file_path = self.processor_queue.get_nowait()
                    await self._process_file(event_type, file_path)
                except queue.Empty:
                    # No files to process, check for existing files
                    await self._process_existing_files()
                
                # Sleep briefly to avoid busy waiting
                await asyncio.sleep(1)
                
            except KeyboardInterrupt:
                logger.info("Received interrupt signal, shutting down")
                self.running = False
                break
            except Exception as e:
                logger.error(f"Error in processing loop: {e}")
                await asyncio.sleep(5)  # Wait before retrying
    
    async def _process_file(self, event_type: str, file_path: str):
        """Process a single file."""
        try:
            logger.info(f"Processing file: {file_path} (event: {event_type})")
            
            # Determine file type and processor
            file_name = os.path.basename(file_path)
            processor_func = self.processor_mapping.get(file_name)
            
            if processor_func:
                # Process the file
                if asyncio.iscoroutinefunction(processor_func):
                    results = await processor_func(file_path)
                else:
                    # Run synchronous processor in thread pool
                    loop = asyncio.get_event_loop()
                    results = await loop.run_in_executor(None, processor_func, file_path)
                
                if results.get('status') == 'success':
                    logger.info(f"Successfully processed {file_name}", **results)
                else:
                    logger.error(f"Failed to process {file_name}", **results)
            else:
                logger.warning(f"No processor found for file: {file_name}")
                
        except Exception as e:
            logger.error(f"Error processing file {file_path}: {e}")
    
    async def _process_existing_files(self):
        """Process any existing CSV files in the watch directory."""
        try:
            for file_name in os.listdir(self.watch_directory):
                if file_name.endswith('.csv'):
                    file_path = os.path.join(self.watch_directory, file_name)
                    processor_func = self.processor_mapping.get(file_name)
                    
                    if processor_func and not self._is_file_being_processed(file_path):
                        logger.info(f"Processing existing file: {file_name}")
                        await self._process_file('existing', file_path)
                        
        except Exception as e:
            logger.error(f"Error processing existing files: {e}")
    
    def _is_file_being_processed(self, file_path: str) -> bool:
        """Check if a file is currently being processed."""
        # Simple implementation - could be enhanced with file locks
        return False
    
    async def _process_leads(self, file_path: str):
        """Process leads data (placeholder)."""
        logger.info(f"Processing leads from {file_path}")
        # TODO: Implement leads processor
        return {'status': 'not_implemented', 'file': file_path}
    
    async def _process_interactions(self, file_path: str):
        """Process interactions data (placeholder)."""
        logger.info(f"Processing interactions from {file_path}")
        # TODO: Implement interactions processor
        return {'status': 'not_implemented', 'file': file_path}
    
    async def _process_semantic_triples(self, file_path: str):
        """Process semantic triples data (placeholder)."""
        logger.info(f"Processing semantic triples from {file_path}")
        # TODO: Implement semantic triples processor
        return {'status': 'not_implemented', 'file': file_path}
    
    async def stop(self):
        """Stop the streaming processor."""
        logger.info("Stopping streaming processor")
        self.running = False
        
        if self.observer:
            self.observer.stop()
            self.observer.join()
        
        # Close database connections
        db_config.close_connections()
        logger.info("Streaming processor stopped")

async def main():
    """Main function for streaming processor."""
    import argparse
    
    parser = argparse.ArgumentParser(description='Streaming ETL processor')
    parser.add_argument('--watch-dir', help='Directory to watch for CSV files')
    parser.add_argument('--process-existing', action='store_true', 
                       help='Process existing CSV files on startup')
    
    args = parser.parse_args()
    
    # Create processor
    processor = StreamProcessor(watch_directory=args.watch_dir)
    
    try:
        # Start processor
        await processor.start()
        
    except KeyboardInterrupt:
        logger.info("Received interrupt signal")
    except Exception as e:
        logger.error(f"Streaming processor failed: {e}")
        sys.exit(1)
    finally:
        # Stop processor
        await processor.stop()

if __name__ == '__main__':
    # Run the async main function
    asyncio.run(main())
