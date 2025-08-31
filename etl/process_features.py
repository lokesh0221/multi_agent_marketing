#!/usr/bin/env python3
"""
Feature Processing Script for Purple Merit ETL
Handles batch and streaming feature computation with validation
"""

import argparse
import asyncio
import logging
import os
import sys
from pathlib import Path
import json
from datetime import datetime

# Add the current directory to Python path for imports
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from config.database import initialize_connections, close_connections
from processors.feature_processor import FeatureProcessor
from config.validation_rules import DataQualityValidator, GDPR_RULES, CRITICAL_RULES

def setup_logging(level='INFO'):
    """Setup structured logging"""
    logging.basicConfig(
        level=getattr(logging, level.upper()),
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )

def run_batch_feature_processing(data_dir: str, output_dir: str = None,
                                feature_store_type: str = 'local',
                                enable_validation: bool = True,
                                enable_gdpr_filtering: bool = True):
    """Run batch feature processing"""
    
    print("🚀 Starting batch feature processing...")
    print(f"📁 Data directory: {data_dir}")
    print(f"💾 Feature store: {feature_store_type}")
    print(f"✅ Validation enabled: {enable_validation}")
    print(f"🔒 GDPR filtering enabled: {enable_gdpr_filtering}")
    
    # Initialize database connections
    initialize_connections()
    
    try:
        # Initialize feature processor
        processor = FeatureProcessor(
            feature_store_type=feature_store_type,
            enable_validation=enable_validation,
            enable_gdpr_filtering=enable_gdpr_filtering
        )
        
        # Process features
        results = processor.process_batch_features(data_dir, output_dir)
        
        # Print results
        print("\n📊 Batch Processing Results:")
        print(f"✅ Processed leads: {results['processed_leads']}")
        print(f"❌ Failed leads: {results['failed_leads']}")
        print(f"🔒 GDPR filtered: {results['gdpr_filtered']}")
        print(f"⚠️  Validation errors: {results['validation_errors']}")
        print(f"⏱️  Processing time: {results['processing_time']:.2f} seconds")
        
        if results['errors']:
            print(f"\n❌ Errors ({len(results['errors'])}):")
            for error in results['errors'][:10]:  # Show first 10 errors
                print(f"  - {error}")
            if len(results['errors']) > 10:
                print(f"  ... and {len(results['errors']) - 10} more errors")
        
        # Save detailed results
        if output_dir:
            results_file = Path(output_dir) / f"feature_processing_results_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
            with open(results_file, 'w') as f:
                json.dump(results, f, indent=2, default=str)
            print(f"\n💾 Detailed results saved to: {results_file}")
        
        return results
        
    except Exception as e:
        print(f"❌ Batch feature processing failed: {e}")
        raise
    finally:
        close_connections()

async def run_streaming_feature_processing(lead_id: str, 
                                         interaction_data: dict,
                                         feature_store_type: str = 'local',
                                         enable_validation: bool = True,
                                         enable_gdpr_filtering: bool = True):
    """Run streaming feature processing for a single lead"""
    
    print(f"🔄 Processing streaming features for lead: {lead_id}")
    print(f"💾 Feature store: {feature_store_type}")
    print(f"✅ Validation enabled: {enable_validation}")
    print(f"🔒 GDPR filtering enabled: {enable_gdpr_filtering}")
    
    # Initialize database connections
    initialize_connections()
    
    try:
        # Initialize feature processor
        processor = FeatureProcessor(
            feature_store_type=feature_store_type,
            enable_validation=enable_validation,
            enable_gdpr_filtering=enable_gdpr_filtering
        )
        
        # Process features
        results = await processor.process_streaming_features(lead_id, interaction_data)
        
        # Print results
        print(f"\n📊 Streaming Processing Results for {lead_id}:")
        print(f"✅ Success: {results['success']}")
        print(f"🔄 Features updated: {results['features_updated']}")
        print(f"🔒 GDPR filtered: {results['gdpr_filtered']}")
        print(f"⏱️  Processing time: {results['processing_time']:.3f} seconds")
        
        if results['error']:
            print(f"❌ Error: {results['error']}")
        
        if results['validation_errors']:
            print(f"⚠️  Validation errors ({len(results['validation_errors'])}):")
            for error in results['validation_errors']:
                print(f"  - {error}")
        
        return results
        
    except Exception as e:
        print(f"❌ Streaming feature processing failed: {e}")
        raise
    finally:
        close_connections()

def validate_data_quality(data_dir: str, rules_to_apply: list = None):
    """Validate data quality for all datasets"""
    
    print("🔍 Starting data quality validation...")
    print(f"📁 Data directory: {data_dir}")
    
    # Initialize database connections
    initialize_connections()
    
    try:
        # Initialize validator
        validator = DataQualityValidator()
        
        # Load and validate datasets
        data_path = Path(data_dir)
        validation_results = {}
        
        # Define dataset files to validate
        dataset_files = {
            'campaigns': 'campaigns.csv',
            'leads': 'leads.csv',
            'interactions': 'interactions.csv',
            'conversions': 'conversions.csv',
            'campaign_daily': 'campaign_daily.csv',
            'ab_variants': 'ab_variants.csv'
        }
        
        for dataset_name, filename in dataset_files.items():
            file_path = data_path / filename
            if file_path.exists():
                print(f"\n📊 Validating {dataset_name}...")
                
                try:
                    # Load dataset
                    import pandas as pd
                    df = pd.read_csv(file_path)
                    
                    # Convert to list of dictionaries
                    data = df.to_dict('records')
                    
                    # Apply validation rules
                    rules = rules_to_apply or GDPR_RULES + CRITICAL_RULES
                    validation_result = validator.validate_dataset(data, rules)
                    
                    validation_results[dataset_name] = validation_result
                    
                    # Print results
                    print(f"  📈 Total records: {validation_result['total_records']}")
                    print(f"  ✅ Valid records: {validation_result['valid_records']}")
                    print(f"  ❌ Invalid records: {validation_result['invalid_records']}")
                    print(f"  ⚠️  Warnings: {validation_result['total_warnings']}")
                    print(f"  🔒 GDPR violations: {validation_result['gdpr_violations']}")
                    
                except Exception as e:
                    print(f"  ❌ Failed to validate {dataset_name}: {e}")
                    validation_results[dataset_name] = {'error': str(e)}
            else:
                print(f"\n⚠️  Dataset file not found: {filename}")
        
        # Print summary
        print("\n📋 Validation Summary:")
        total_records = sum(r.get('total_records', 0) for r in validation_results.values() if isinstance(r, dict))
        total_valid = sum(r.get('valid_records', 0) for r in validation_results.values() if isinstance(r, dict))
        total_gdpr_violations = sum(r.get('gdpr_violations', 0) for r in validation_results.values() if isinstance(r, dict))
        
        print(f"📊 Total records: {total_records}")
        print(f"✅ Valid records: {total_valid}")
        print(f"🔒 GDPR violations: {total_gdpr_violations}")
        
        if total_records > 0:
            validity_rate = (total_valid / total_records) * 100
            print(f"📈 Validity rate: {validity_rate:.1f}%")
        
        return validation_results
        
    except Exception as e:
        print(f"❌ Data quality validation failed: {e}")
        raise
    finally:
        close_connections()

def get_feature_statistics(feature_store_type: str = 'local'):
    """Get feature processing statistics"""
    
    print("📊 Getting feature processing statistics...")
    
    # Initialize database connections
    initialize_connections()
    
    try:
        # Initialize feature processor
        processor = FeatureProcessor(feature_store_type=feature_store_type)
        
        # Get statistics
        stats = processor.get_feature_statistics()
        
        print("\n📈 Feature Processing Statistics:")
        print(f"💾 Feature store type: {stats['feature_store_type']}")
        print(f"📦 Cache size: {stats['cache_size']}")
        print(f"🔒 GDPR cache size: {stats['gdpr_cache_size']}")
        print(f"✅ Validation enabled: {stats['validation_enabled']}")
        print(f"🔒 GDPR filtering enabled: {stats['gdpr_filtering_enabled']}")
        
        return stats
        
    except Exception as e:
        print(f"❌ Failed to get feature statistics: {e}")
        raise
    finally:
        close_connections()

def main():
    parser = argparse.ArgumentParser(
        description='Purple Merit Feature Processing',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Run batch feature processing
  python process_features.py batch --data-dir data/sample --output-dir results

  # Run streaming feature processing
  python process_features.py stream --lead-id LEAD001 --interaction-data '{"event_type": "click", "channel": "email"}'

  # Validate data quality
  python process_features.py validate --data-dir data/sample

  # Get feature statistics
  python process_features.py stats --feature-store local
        """
    )
    
    subparsers = parser.add_subparsers(dest='command', help='Available commands')
    
    # Batch processing command
    batch_parser = subparsers.add_parser('batch', help='Run batch feature processing')
    batch_parser.add_argument('--data-dir', required=True, help='Directory containing CSV files')
    batch_parser.add_argument('--output-dir', help='Directory to save results')
    batch_parser.add_argument('--feature-store', default='local', 
                             choices=['local', 'redis', 'postgres'],
                             help='Feature store type')
    batch_parser.add_argument('--disable-validation', action='store_true',
                             help='Disable data validation')
    batch_parser.add_argument('--disable-gdpr', action='store_true',
                             help='Disable GDPR filtering')
    batch_parser.add_argument('--log-level', default='INFO',
                             choices=['DEBUG', 'INFO', 'WARNING', 'ERROR'],
                             help='Logging level')
    
    # Streaming processing command
    stream_parser = subparsers.add_parser('stream', help='Run streaming feature processing')
    stream_parser.add_argument('--lead-id', required=True, help='Lead ID to process')
    stream_parser.add_argument('--interaction-data', required=True, 
                              help='JSON string of interaction data')
    stream_parser.add_argument('--feature-store', default='local',
                              choices=['local', 'redis', 'postgres'],
                              help='Feature store type')
    stream_parser.add_argument('--disable-validation', action='store_true',
                              help='Disable data validation')
    stream_parser.add_argument('--disable-gdpr', action='store_true',
                              help='Disable GDPR filtering')
    stream_parser.add_argument('--log-level', default='INFO',
                              choices=['DEBUG', 'INFO', 'WARNING', 'ERROR'],
                              help='Logging level')
    
    # Validation command
    validate_parser = subparsers.add_parser('validate', help='Validate data quality')
    validate_parser.add_argument('--data-dir', required=True, help='Directory containing CSV files')
    validate_parser.add_argument('--rules', nargs='+', help='Specific validation rules to apply')
    validate_parser.add_argument('--log-level', default='INFO',
                                choices=['DEBUG', 'INFO', 'WARNING', 'ERROR'],
                                help='Logging level')
    
    # Statistics command
    stats_parser = subparsers.add_parser('stats', help='Get feature processing statistics')
    stats_parser.add_argument('--feature-store', default='local',
                             choices=['local', 'redis', 'postgres'],
                             help='Feature store type')
    stats_parser.add_argument('--log-level', default='INFO',
                             choices=['DEBUG', 'INFO', 'WARNING', 'ERROR'],
                             help='Logging level')
    
    args = parser.parse_args()
    
    if not args.command:
        parser.print_help()
        return
    
    # Setup logging
    setup_logging(args.log_level)
    
    try:
        if args.command == 'batch':
            run_batch_feature_processing(
                data_dir=args.data_dir,
                output_dir=args.output_dir,
                feature_store_type=args.feature_store,
                enable_validation=not args.disable_validation,
                enable_gdpr_filtering=not args.disable_gdpr
            )
            
        elif args.command == 'stream':
            # Parse interaction data
            try:
                interaction_data = json.loads(args.interaction_data)
            except json.JSONDecodeError as e:
                print(f"❌ Invalid JSON in interaction data: {e}")
                return
            
            asyncio.run(run_streaming_feature_processing(
                lead_id=args.lead_id,
                interaction_data=interaction_data,
                feature_store_type=args.feature_store,
                enable_validation=not args.disable_validation,
                enable_gdpr_filtering=not args.disable_gdpr
            ))
            
        elif args.command == 'validate':
            validate_data_quality(args.data_dir, args.rules)
            
        elif args.command == 'stats':
            get_feature_statistics(args.feature_store)
            
    except KeyboardInterrupt:
        print("\n⏹️  Operation interrupted by user")
        sys.exit(0)
    except Exception as e:
        print(f"❌ Fatal error: {e}")
        sys.exit(1)

if __name__ == '__main__':
    main()
