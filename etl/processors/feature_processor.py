"""
Feature Processor for Purple Merit ETL
Handles batch and streaming feature computation with validation
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional, Tuple
import json
import logging
import asyncio
from pathlib import Path
import structlog

from config.database import get_postgres_connection, get_redis_connection
from config.validation_rules import DataQualityValidator, GDPR_RULES, CRITICAL_RULES
from features.feature_engine import FeatureEngine
from utils.csv_parser import read_csv_with_auto_detection
from utils.data_validator import validate_data_quality

class FeatureProcessor:
    """Feature processor for batch and streaming feature computation"""
    
    def __init__(self, feature_store_type: str = 'local', 
                 enable_validation: bool = True,
                 enable_gdpr_filtering: bool = True):
        
        self.feature_store_type = feature_store_type
        self.enable_validation = enable_validation
        self.enable_gdpr_filtering = enable_gdpr_filtering
        
        # Initialize components
        self.feature_engine = FeatureEngine()
        self.validator = DataQualityValidator() if enable_validation else None
        
        # Setup logging
        self.logger = structlog.get_logger(__name__)
        
        # Feature computation cache
        self.feature_cache = {}
        
        # GDPR consent tracking
        self.gdpr_consent_cache = {}
    
    def process_batch_features(self, data_directory: str, 
                             output_directory: str = None) -> Dict[str, Any]:
        """Process features in batch mode for all leads"""
        
        self.logger.info("Starting batch feature processing", data_dir=data_directory)
        
        results = {
            'processed_leads': 0,
            'failed_leads': 0,
            'gdpr_filtered': 0,
            'validation_errors': 0,
            'features_generated': 0,
            'processing_time': 0,
            'errors': []
        }
        
        start_time = datetime.now()
        
        try:
            # Load all required datasets
            datasets = self._load_batch_datasets(data_directory)
            if not datasets:
                raise ValueError("No valid datasets found in data directory")
            
            # Get all unique lead IDs
            all_lead_ids = self._get_all_lead_ids(datasets)
            self.logger.info("Found leads for feature processing", count=len(all_lead_ids))
            
            # Process features for each lead
            for lead_id in all_lead_ids:
                try:
                    lead_result = self._process_single_lead_features(
                        lead_id, datasets, batch_mode=True
                    )
                    
                    if lead_result['success']:
                        results['processed_leads'] += 1
                        results['features_generated'] += 1
                    else:
                        results['failed_leads'] += 1
                        results['errors'].append(lead_result['error'])
                        
                        if lead_result.get('gdpr_filtered'):
                            results['gdpr_filtered'] += 1
                        if lead_result.get('validation_error'):
                            results['validation_errors'] += 1
                            
                except Exception as e:
                    results['failed_leads'] += 1
                    results['errors'].append(f"Lead {lead_id}: {str(e)}")
                    self.logger.error("Failed to process lead features", 
                                    lead_id=lead_id, error=str(e))
            
            # Store batch results
            if output_directory:
                self._store_batch_results(results, output_directory)
            
        except Exception as e:
            self.logger.error("Batch feature processing failed", error=str(e))
            results['errors'].append(f"Batch processing error: {str(e)}")
        
        results['processing_time'] = (datetime.now() - start_time).total_seconds()
        
        self.logger.info("Batch feature processing completed", 
                        processed=results['processed_leads'],
                        failed=results['failed_leads'],
                        gdpr_filtered=results['gdpr_filtered'],
                        processing_time=results['processing_time'])
        
        return results
    
    async def process_streaming_features(self, lead_id: str, 
                                       interaction_data: Dict[str, Any],
                                       trigger_type: str = 'interaction') -> Dict[str, Any]:
        """Process features in streaming mode for a single lead"""
        
        self.logger.info("Processing streaming features", 
                        lead_id=lead_id, trigger_type=trigger_type)
        
        results = {
            'lead_id': lead_id,
            'success': False,
            'features_updated': False,
            'gdpr_filtered': False,
            'validation_errors': [],
            'processing_time': 0,
            'error': None
        }
        
        start_time = datetime.now()
        
        try:
            # Check GDPR consent for marketing features
            if self.enable_gdpr_filtering:
                gdpr_check = await self._check_gdpr_consent(lead_id)
                if not gdpr_check['has_consent']:
                    results['gdpr_filtered'] = True
                    results['error'] = "GDPR consent required for feature processing"
                    return results
            
            # Load relevant datasets for this lead
            datasets = await self._load_streaming_datasets(lead_id, interaction_data)
            
            # Process features
            lead_result = self._process_single_lead_features(
                lead_id, datasets, batch_mode=False
            )
            
            if lead_result['success']:
                results['success'] = True
                results['features_updated'] = True
                
                # Update feature cache
                self.feature_cache[lead_id] = lead_result['features']
                
            else:
                results['error'] = lead_result['error']
                results['validation_errors'] = lead_result.get('validation_errors', [])
                
        except Exception as e:
            results['error'] = str(e)
            self.logger.error("Streaming feature processing failed", 
                            lead_id=lead_id, error=str(e))
        
        results['processing_time'] = (datetime.now() - start_time).total_seconds()
        
        return results
    
    def _process_single_lead_features(self, lead_id: str, 
                                    datasets: Dict[str, pd.DataFrame],
                                    batch_mode: bool = True) -> Dict[str, Any]:
        """Process features for a single lead"""
        
        results = {
            'lead_id': lead_id,
            'success': False,
            'features': None,
            'gdpr_filtered': False,
            'validation_error': False,
            'error': None
        }
        
        try:
            # Validate lead data if validation is enabled
            if self.enable_validation and self.validator:
                validation_result = self._validate_lead_data(lead_id, datasets)
                if not validation_result['valid']:
                    results['validation_error'] = True
                    results['error'] = f"Validation failed: {validation_result['errors']}"
                    return results
            
            # Extract text data for feature engineering
            text_data = self._extract_text_data(lead_id, datasets)
            
            # Compute all features
            features = self.feature_engine.compute_all_features(
                lead_id=lead_id,
                interactions_df=datasets.get('interactions'),
                conversions_df=datasets.get('conversions'),
                campaign_daily_df=datasets.get('campaign_daily'),
                leads_df=datasets.get('leads'),
                campaigns_df=datasets.get('campaigns'),
                ab_variants_df=datasets.get('ab_variants'),
                text_data=text_data
            )
            
            # Store features
            if self.feature_engine.store_features(features, self.feature_store_type):
                results['success'] = True
                results['features'] = features
            else:
                results['error'] = "Failed to store features"
                
        except Exception as e:
            results['error'] = str(e)
        
        return results
    
    def _load_batch_datasets(self, data_directory: str) -> Dict[str, pd.DataFrame]:
        """Load all datasets for batch processing"""
        
        datasets = {}
        data_path = Path(data_directory)
        
        # Define expected dataset files
        dataset_files = {
            'interactions': 'interactions.csv',
            'conversions': 'conversions.csv',
            'campaign_daily': 'campaign_daily.csv',
            'leads': 'leads.csv',
            'campaigns': 'campaigns.csv',
            'ab_variants': 'ab_variants.csv'
        }
        
        for dataset_name, filename in dataset_files.items():
            file_path = data_path / filename
            if file_path.exists():
                try:
                    datasets[dataset_name] = read_csv_with_auto_detection(str(file_path))
                    self.logger.info(f"Loaded dataset", dataset=dataset_name, rows=len(datasets[dataset_name]))
                except Exception as e:
                    self.logger.warning(f"Failed to load dataset", dataset=dataset_name, error=str(e))
            else:
                self.logger.info(f"Dataset file not found", dataset=dataset_name, file=filename)
        
        return datasets
    
    async def _load_streaming_datasets(self, lead_id: str, 
                                     interaction_data: Dict[str, Any]) -> Dict[str, pd.DataFrame]:
        """Load datasets for streaming processing"""
        
        datasets = {}
        
        try:
            # Get lead data from database
            conn = get_postgres_connection()
            cursor = conn.cursor()
            
            # Load lead data
            cursor.execute("SELECT * FROM leads WHERE lead_id = %s", (lead_id,))
            lead_data = cursor.fetchone()
            if lead_data:
                datasets['leads'] = pd.DataFrame([lead_data], columns=[desc[0] for desc in cursor.description])
            
            # Load recent interactions for this lead
            cursor.execute("""
                SELECT * FROM interactions 
                WHERE lead_id = %s 
                ORDER BY timestamp DESC 
                LIMIT 100
            """, (lead_id,))
            interactions_data = cursor.fetchall()
            if interactions_data:
                datasets['interactions'] = pd.DataFrame(interactions_data, 
                                                      columns=[desc[0] for desc in cursor.description])
            
            # Add new interaction data
            if interaction_data:
                new_interaction = pd.DataFrame([interaction_data])
                if 'interactions' in datasets:
                    datasets['interactions'] = pd.concat([new_interaction, datasets['interactions']], 
                                                       ignore_index=True)
                else:
                    datasets['interactions'] = new_interaction
            
            cursor.close()
            conn.close()
            
        except Exception as e:
            self.logger.error("Failed to load streaming datasets", lead_id=lead_id, error=str(e))
        
        return datasets
    
    def _get_all_lead_ids(self, datasets: Dict[str, pd.DataFrame]) -> List[str]:
        """Get all unique lead IDs from datasets"""
        
        lead_ids = set()
        
        # Get lead IDs from leads dataset
        if 'leads' in datasets and 'lead_id' in datasets['leads'].columns:
            lead_ids.update(datasets['leads']['lead_id'].dropna().unique())
        
        # Get lead IDs from interactions dataset
        if 'interactions' in datasets and 'lead_id' in datasets['interactions'].columns:
            lead_ids.update(datasets['interactions']['lead_id'].dropna().unique())
        
        # Get lead IDs from conversions dataset
        if 'conversions' in datasets and 'lead_id' in datasets['conversions'].columns:
            lead_ids.update(datasets['conversions']['lead_id'].dropna().unique())
        
        return list(lead_ids)
    
    def _validate_lead_data(self, lead_id: str, 
                          datasets: Dict[str, pd.DataFrame]) -> Dict[str, Any]:
        """Validate lead data using validation rules"""
        
        validation_results = {
            'valid': True,
            'errors': [],
            'warnings': [],
            'gdpr_violations': []
        }
        
        try:
            # Validate lead data
            if 'leads' in datasets:
                lead_data = datasets['leads'][datasets['leads']['lead_id'] == lead_id]
                if not lead_data.empty:
                    lead_record = lead_data.iloc[0].to_dict()
                    lead_validation = self.validator.validate_record(lead_record, GDPR_RULES)
                    
                    if not lead_validation['valid']:
                        validation_results['valid'] = False
                        validation_results['errors'].extend(lead_validation['errors'])
                        validation_results['gdpr_violations'].extend(lead_validation['gdpr_violations'])
            
            # Validate interaction data
            if 'interactions' in datasets:
                lead_interactions = datasets['interactions'][datasets['interactions']['lead_id'] == lead_id]
                if not lead_interactions.empty:
                    for _, interaction in lead_interactions.iterrows():
                        interaction_record = interaction.to_dict()
                        interaction_validation = self.validator.validate_record(interaction_record, CRITICAL_RULES)
                        
                        if not interaction_validation['valid']:
                            validation_results['valid'] = False
                            validation_results['errors'].extend(interaction_validation['errors'])
            
        except Exception as e:
            validation_results['valid'] = False
            validation_results['errors'].append(f"Validation error: {str(e)}")
        
        return validation_results
    
    async def _check_gdpr_consent(self, lead_id: str) -> Dict[str, Any]:
        """Check GDPR consent for a lead"""
        
        result = {
            'has_consent': False,
            'consent_type': None,
            'consent_date': None
        }
        
        try:
            # Check cache first
            if lead_id in self.gdpr_consent_cache:
                return self.gdpr_consent_cache[lead_id]
            
            # Check database
            conn = get_postgres_connection()
            cursor = conn.cursor()
            
            cursor.execute("""
                SELECT gdpr_consent, gdpr_consent_date, gdpr_consent_type 
                FROM leads 
                WHERE lead_id = %s
            """, (lead_id,))
            
            consent_data = cursor.fetchone()
            cursor.close()
            conn.close()
            
            if consent_data:
                result['has_consent'] = bool(consent_data[0])
                result['consent_date'] = consent_data[1]
                result['consent_type'] = consent_data[2]
            
            # Cache result
            self.gdpr_consent_cache[lead_id] = result
            
        except Exception as e:
            self.logger.error("Failed to check GDPR consent", lead_id=lead_id, error=str(e))
        
        return result
    
    def _extract_text_data(self, lead_id: str, 
                          datasets: Dict[str, pd.DataFrame]) -> List[str]:
        """Extract text data for feature engineering"""
        
        text_data = []
        
        try:
            # Extract text from interactions
            if 'interactions' in datasets:
                lead_interactions = datasets['interactions'][datasets['interactions']['lead_id'] == lead_id]
                if not lead_interactions.empty:
                    # Extract metadata_json content
                    if 'metadata_json' in lead_interactions.columns:
                        for metadata in lead_interactions['metadata_json'].dropna():
                            if isinstance(metadata, str):
                                try:
                                    metadata_dict = json.loads(metadata)
                                    if 'subject_line' in metadata_dict:
                                        text_data.append(metadata_dict['subject_line'])
                                    if 'call_to_action' in metadata_dict:
                                        text_data.append(metadata_dict['call_to_action'])
                                    if 'content' in metadata_dict:
                                        text_data.append(metadata_dict['content'])
                                except:
                                    pass
            
            # Extract text from lead data
            if 'leads' in datasets:
                lead_data = datasets['leads'][datasets['leads']['lead_id'] == lead_id]
                if not lead_data.empty:
                    lead_record = lead_data.iloc[0]
                    if 'company_size' in lead_record:
                        text_data.append(str(lead_record['company_size']))
                    if 'industry' in lead_record:
                        text_data.append(str(lead_record['industry']))
                    if 'persona' in lead_record:
                        text_data.append(str(lead_record['persona']))
            
        except Exception as e:
            self.logger.error("Failed to extract text data", lead_id=lead_id, error=str(e))
        
        return text_data
    
    def _store_batch_results(self, results: Dict[str, Any], output_directory: str):
        """Store batch processing results"""
        
        try:
            output_path = Path(output_directory)
            output_path.mkdir(exist_ok=True)
            
            # Save results summary
            results_file = output_path / f"batch_results_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
            with open(results_file, 'w') as f:
                json.dump(results, f, indent=2, default=str)
            
            # Save error details
            if results['errors']:
                errors_file = output_path / f"batch_errors_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
                with open(errors_file, 'w') as f:
                    json.dump(results['errors'], f, indent=2)
            
            self.logger.info("Batch results stored", output_dir=output_directory)
            
        except Exception as e:
            self.logger.error("Failed to store batch results", error=str(e))
    
    def get_lead_features(self, lead_id: str) -> Optional[Dict[str, Any]]:
        """Get computed features for a lead"""
        
        # Check cache first
        if lead_id in self.feature_cache:
            return self.feature_cache[lead_id]
        
        # Get from feature store
        features = self.feature_engine.get_features(lead_id, self.feature_store_type)
        
        if features:
            # Update cache
            self.feature_cache[lead_id] = features
        
        return features
    
    def get_feature_statistics(self) -> Dict[str, Any]:
        """Get feature processing statistics"""
        
        stats = {
            'cache_size': len(self.feature_cache),
            'gdpr_cache_size': len(self.gdpr_consent_cache),
            'feature_store_type': self.feature_store_type,
            'validation_enabled': self.enable_validation,
            'gdpr_filtering_enabled': self.enable_gdpr_filtering
        }
        
        return stats
    
    def clear_cache(self):
        """Clear feature and GDPR caches"""
        self.feature_cache.clear()
        self.gdpr_consent_cache.clear()
        self.logger.info("Feature processor cache cleared")
