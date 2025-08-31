"""
Feature Engineering Pipeline for Purple Merit ETL
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional, Tuple
import json
import logging
from sklearn.feature_extraction.text import TfidfVectorizer
from sentence_transformers import SentenceTransformer
import hashlib
import pickle
from pathlib import Path

from config.database import get_postgres_connection, get_redis_connection
from config.schemas import FeatureSchema

class FeatureEngine:
    """Feature engineering engine for batch and streaming processing"""
    
    def __init__(self, feature_store_path: str = "./feature_store"):
        self.feature_store_path = Path(feature_store_path)
        self.feature_store_path.mkdir(exist_ok=True)
        
        # Initialize text processing models
        self.tfidf_vectorizer = TfidfVectorizer(max_features=100, stop_words='english')
        self.sentence_transformer = SentenceTransformer('all-MiniLM-L6-v2')
        
        # Feature cache for streaming
        self.feature_cache = {}
        
        # Setup logging
        self.logger = logging.getLogger(__name__)
    
    def compute_interaction_features(self, interactions_df: pd.DataFrame, 
                                   lead_id: str = None) -> Dict[str, Any]:
        """Compute interaction aggregate features"""
        
        if lead_id:
            # Filter for specific lead
            lead_interactions = interactions_df[interactions_df['lead_id'] == lead_id]
        else:
            lead_interactions = interactions_df
        
        if lead_interactions.empty:
            return self._get_default_interaction_features()
        
        # Basic interaction counts
        features = {
            'num_emails_sent': len(lead_interactions[lead_interactions['event_type'] == 'email_sent']),
            'num_emails_opened': len(lead_interactions[lead_interactions['event_type'] == 'email_open']),
            'num_clicks': len(lead_interactions[lead_interactions['event_type'] == 'click']),
            'num_form_submissions': len(lead_interactions[lead_interactions['event_type'] == 'form_submission']),
            'num_chat_interactions': len(lead_interactions[lead_interactions['event_type'] == 'chat_message']),
            'total_interactions': len(lead_interactions)
        }
        
        # Calculate rates
        if features['num_emails_sent'] > 0:
            features['email_open_rate'] = features['num_emails_opened'] / features['num_emails_sent']
            features['click_rate'] = features['num_clicks'] / features['num_emails_sent']
        else:
            features['email_open_rate'] = 0.0
            features['click_rate'] = 0.0
        
        # Last interaction timing
        if 'timestamp' in lead_interactions.columns:
            lead_interactions['timestamp'] = pd.to_datetime(lead_interactions['timestamp'])
            last_interaction = lead_interactions['timestamp'].max()
            features['last_interaction_days_ago'] = (datetime.now() - last_interaction).days
            features['first_interaction_days_ago'] = (datetime.now() - lead_interactions['timestamp'].min()).days
        else:
            features['last_interaction_days_ago'] = 999
            features['first_interaction_days_ago'] = 999
        
        # Channel distribution
        if 'channel' in lead_interactions.columns:
            channel_counts = lead_interactions['channel'].value_counts()
            features['preferred_channel'] = channel_counts.index[0] if len(channel_counts) > 0 else 'unknown'
            features['channel_diversity'] = len(channel_counts)
        
        # Campaign engagement
        if 'campaign_id' in lead_interactions.columns:
            campaign_counts = lead_interactions['campaign_id'].value_counts()
            features['campaigns_engaged'] = len(campaign_counts)
            features['primary_campaign'] = campaign_counts.index[0] if len(campaign_counts) > 0 else 'unknown'
        
        return features
    
    def compute_rfm_features(self, conversions_df: pd.DataFrame, 
                           campaign_daily_df: pd.DataFrame,
                           lead_id: str = None) -> Dict[str, Any]:
        """Compute RFM (Recency, Frequency, Monetary) features"""
        
        if lead_id:
            # Filter for specific lead
            lead_conversions = conversions_df[conversions_df['lead_id'] == lead_id]
            lead_campaigns = campaign_daily_df[campaign_daily_df['lead_id'] == lead_id]
        else:
            lead_conversions = conversions_df
            lead_campaigns = campaign_daily_df
        
        if lead_conversions.empty and lead_campaigns.empty:
            return self._get_default_rfm_features()
        
        features = {}
        
        # Recency
        if not lead_conversions.empty and 'conversion_date' in lead_conversions.columns:
            lead_conversions['conversion_date'] = pd.to_datetime(lead_conversions['conversion_date'])
            last_conversion = lead_conversions['conversion_date'].max()
            features['days_since_last_conversion'] = (datetime.now() - last_conversion).days
        else:
            features['days_since_last_conversion'] = 999
        
        # Frequency
        features['total_conversions'] = len(lead_conversions)
        features['conversion_frequency'] = features['total_conversions'] / max(1, features['days_since_last_conversion'])
        
        # Monetary
        if 'conversion_value' in lead_conversions.columns:
            features['total_conversion_value'] = lead_conversions['conversion_value'].sum()
            features['avg_conversion_value'] = lead_conversions['conversion_value'].mean()
            features['max_conversion_value'] = lead_conversions['conversion_value'].max()
        else:
            features['total_conversion_value'] = 0.0
            features['avg_conversion_value'] = 0.0
            features['max_conversion_value'] = 0.0
        
        # Campaign spending
        if not lead_campaigns.empty and 'daily_spend' in lead_campaigns.columns:
            features['total_campaign_spend'] = lead_campaigns['daily_spend'].sum()
            features['avg_daily_spend'] = lead_campaigns['daily_spend'].mean()
        else:
            features['total_campaign_spend'] = 0.0
            features['avg_daily_spend'] = 0.0
        
        # ROI calculation
        if features['total_campaign_spend'] > 0:
            features['roi'] = (features['total_conversion_value'] - features['total_campaign_spend']) / features['total_campaign_spend']
        else:
            features['roi'] = 0.0
        
        return features
    
    def compute_channel_preference_features(self, interactions_df: pd.DataFrame,
                                          leads_df: pd.DataFrame,
                                          lead_id: str = None) -> Dict[str, Any]:
        """Compute channel preference features"""
        
        if lead_id:
            lead_interactions = interactions_df[interactions_df['lead_id'] == lead_id]
            lead_data = leads_df[leads_df['lead_id'] == lead_id]
        else:
            lead_interactions = interactions_df
            lead_data = leads_df
        
        features = {}
        
        # Actual channel usage from interactions
        if not lead_interactions.empty and 'channel' in lead_interactions.columns:
            channel_usage = lead_interactions['channel'].value_counts()
            features['most_used_channel'] = channel_usage.index[0] if len(channel_usage) > 0 else 'unknown'
            features['channel_usage_count'] = len(channel_usage)
            
            # Channel effectiveness (clicks per channel)
            channel_clicks = lead_interactions[lead_interactions['event_type'] == 'click']['channel'].value_counts()
            features['most_effective_channel'] = channel_clicks.index[0] if len(channel_clicks) > 0 else 'unknown'
        else:
            features['most_used_channel'] = 'unknown'
            features['channel_usage_count'] = 0
            features['most_effective_channel'] = 'unknown'
        
        # Preferred channel from lead data
        if not lead_data.empty and 'preferred_channel' in lead_data.columns:
            features['stated_preferred_channel'] = lead_data['preferred_channel'].iloc[0]
            features['channel_preference_match'] = (
                features['most_used_channel'] == features['stated_preferred_channel']
            )
        else:
            features['stated_preferred_channel'] = 'unknown'
            features['channel_preference_match'] = False
        
        return features
    
    def compute_campaign_context_features(self, campaigns_df: pd.DataFrame,
                                        lead_id: str = None) -> Dict[str, Any]:
        """Compute campaign context features using one-hot encoding"""
        
        if lead_id:
            # Get campaigns associated with this lead (would need to join with interactions)
            # For now, use all campaigns
            pass
        
        features = {}
        
        if campaigns_df.empty:
            return self._get_default_campaign_features()
        
        # One-hot encode campaign objectives
        if 'objective' in campaigns_df.columns:
            objectives = campaigns_df['objective'].unique()
            for objective in objectives:
                if objective:
                    features[f'campaign_objective_{objective.lower().replace(" ", "_")}'] = 1.0
        
        # Channel mix features
        if 'channel_mix' in campaigns_df.columns:
            all_channels = set()
            for channel_mix in campaigns_df['channel_mix'].dropna():
                if isinstance(channel_mix, str):
                    try:
                        channels = json.loads(channel_mix)
                        all_channels.update(channels.keys())
                    except:
                        continue
                elif isinstance(channel_mix, dict):
                    all_channels.update(channel_mix.keys())
            
            for channel in all_channels:
                features[f'channel_mix_{channel}'] = 0.0
            
            # Set values based on actual campaign data
            for _, campaign in campaigns_df.iterrows():
                if 'channel_mix' in campaign and campaign['channel_mix']:
                    try:
                        if isinstance(campaign['channel_mix'], str):
                            channels = json.loads(campaign['channel_mix'])
                        else:
                            channels = campaign['channel_mix']
                        
                        for channel, value in channels.items():
                            features[f'channel_mix_{channel}'] = max(features.get(f'channel_mix_{channel}', 0), value)
                    except:
                        continue
        
        # KPI features
        if 'kpi' in campaigns_df.columns:
            all_kpis = set()
            for kpi in campaigns_df['kpi'].dropna():
                if isinstance(kpi, str):
                    try:
                        kpi_dict = json.loads(kpi)
                        all_kpis.update(kpi_dict.keys())
                    except:
                        continue
                elif isinstance(kpi, dict):
                    all_kpis.update(kpi.keys())
            
            for kpi in all_kpis:
                features[f'kpi_{kpi.lower().replace(" ", "_")}'] = 0.0
        
        return features
    
    def compute_ab_variant_features(self, ab_variants_df: pd.DataFrame,
                                  interactions_df: pd.DataFrame,
                                  lead_id: str = None) -> Dict[str, Any]:
        """Compute A/B testing variant features"""
        
        if lead_id:
            lead_interactions = interactions_df[interactions_df['lead_id'] == lead_id]
        else:
            lead_interactions = interactions_df
        
        features = {}
        
        if lead_interactions.empty or 'variant_id' not in lead_interactions.columns:
            return self._get_default_ab_features()
        
        # Variant engagement
        variant_counts = lead_interactions['variant_id'].value_counts()
        features['variants_exposed'] = len(variant_counts)
        features['primary_variant'] = variant_counts.index[0] if len(variant_counts) > 0 else 'unknown'
        
        # Variant CTR calculation
        variant_clicks = lead_interactions[lead_interactions['event_type'] == 'click']['variant_id'].value_counts()
        variant_impressions = lead_interactions[lead_interactions['event_type'] == 'impression']['variant_id'].value_counts()
        
        features['variant_ctr'] = {}
        for variant in variant_counts.index:
            clicks = variant_clicks.get(variant, 0)
            impressions = variant_impressions.get(variant, 0)
            features['variant_ctr'][variant] = clicks / max(1, impressions)
        
        # Conversion lift (would need conversion data)
        features['conversion_lift'] = 0.0  # Placeholder
        
        return features
    
    def compute_text_features(self, text_data: List[str], 
                            feature_type: str = 'tfidf') -> Dict[str, Any]:
        """Compute text features using TF-IDF or embeddings"""
        
        features = {}
        
        if not text_data or all(not text for text in text_data):
            return self._get_default_text_features()
        
        # Clean and combine text
        combined_text = ' '.join([str(text) for text in text_data if text])
        
        if feature_type == 'tfidf':
            # TF-IDF features
            try:
                tfidf_features = self.tfidf_vectorizer.fit_transform([combined_text])
                feature_names = self.tfidf_vectorizer.get_feature_names_out()
                
                for i, feature_name in enumerate(feature_names):
                    features[f'tfidf_{feature_name}'] = tfidf_features[0, i]
            except Exception as e:
                self.logger.warning(f"TF-IDF feature extraction failed: {e}")
        
        elif feature_type == 'embeddings':
            # Sentence embeddings
            try:
                embedding = self.sentence_transformer.encode(combined_text)
                for i, value in enumerate(embedding):
                    features[f'embedding_{i}'] = float(value)
            except Exception as e:
                self.logger.warning(f"Embedding feature extraction failed: {e}")
        
        # Text statistics
        features['text_length'] = len(combined_text)
        features['word_count'] = len(combined_text.split())
        features['avg_word_length'] = np.mean([len(word) for word in combined_text.split()]) if combined_text.split() else 0
        
        return features
    
    def compute_all_features(self, lead_id: str, 
                           interactions_df: pd.DataFrame = None,
                           conversions_df: pd.DataFrame = None,
                           campaign_daily_df: pd.DataFrame = None,
                           leads_df: pd.DataFrame = None,
                           campaigns_df: pd.DataFrame = None,
                           ab_variants_df: pd.DataFrame = None,
                           text_data: List[str] = None) -> Dict[str, Any]:
        """Compute all features for a lead"""
        
        features = {
            'lead_id': lead_id,
            'feature_timestamp': datetime.now().isoformat(),
            'feature_version': '1.0'
        }
        
        # Interaction features
        if interactions_df is not None:
            interaction_features = self.compute_interaction_features(interactions_df, lead_id)
            features.update(interaction_features)
        
        # RFM features
        if conversions_df is not None or campaign_daily_df is not None:
            rfm_features = self.compute_rfm_features(conversions_df or pd.DataFrame(), 
                                                   campaign_daily_df or pd.DataFrame(), 
                                                   lead_id)
            features.update(rfm_features)
        
        # Channel preference features
        if interactions_df is not None and leads_df is not None:
            channel_features = self.compute_channel_preference_features(interactions_df, leads_df, lead_id)
            features.update(channel_features)
        
        # Campaign context features
        if campaigns_df is not None:
            campaign_features = self.compute_campaign_context_features(campaigns_df, lead_id)
            features.update(campaign_features)
        
        # A/B variant features
        if ab_variants_df is not None and interactions_df is not None:
            ab_features = self.compute_ab_variant_features(ab_variants_df, interactions_df, lead_id)
            features.update(ab_features)
        
        # Text features
        if text_data:
            text_features = self.compute_text_features(text_data, 'embeddings')
            features.update(text_features)
        
        return features
    
    def store_features(self, features: Dict[str, Any], 
                      feature_store_type: str = 'local') -> bool:
        """Store computed features"""
        
        try:
            if feature_store_type == 'local':
                return self._store_features_local(features)
            elif feature_store_type == 'redis':
                return self._store_features_redis(features)
            elif feature_store_type == 'postgres':
                return self._store_features_postgres(features)
            else:
                raise ValueError(f"Unknown feature store type: {feature_store_type}")
        except Exception as e:
            self.logger.error(f"Failed to store features: {e}")
            return False
    
    def _store_features_local(self, features: Dict[str, Any]) -> bool:
        """Store features locally as pickle files"""
        try:
            lead_id = features['lead_id']
            feature_file = self.feature_store_path / f"features_{lead_id}.pkl"
            
            with open(feature_file, 'wb') as f:
                pickle.dump(features, f)
            
            return True
        except Exception as e:
            self.logger.error(f"Failed to store features locally: {e}")
            return False
    
    def _store_features_redis(self, features: Dict[str, Any]) -> bool:
        """Store features in Redis"""
        try:
            redis_client = get_redis_connection()
            lead_id = features['lead_id']
            key = f"features:{lead_id}"
            
            # Store as JSON string
            redis_client.setex(key, 86400, json.dumps(features))  # 24 hour TTL
            
            return True
        except Exception as e:
            self.logger.error(f"Failed to store features in Redis: {e}")
            return False
    
    def _store_features_postgres(self, features: Dict[str, Any]) -> bool:
        """Store features in PostgreSQL"""
        try:
            conn = get_postgres_connection()
            cursor = conn.cursor()
            
            lead_id = features['lead_id']
            feature_json = json.dumps(features)
            
            # Upsert features
            cursor.execute("""
                INSERT INTO lead_features (lead_id, features, created_at, updated_at)
                VALUES (%s, %s, NOW(), NOW())
                ON CONFLICT (lead_id)
                DO UPDATE SET
                    features = EXCLUDED.features,
                    updated_at = NOW()
            """, (lead_id, feature_json))
            
            conn.commit()
            cursor.close()
            conn.close()
            
            return True
        except Exception as e:
            self.logger.error(f"Failed to store features in PostgreSQL: {e}")
            return False
    
    def get_features(self, lead_id: str, 
                    feature_store_type: str = 'local') -> Optional[Dict[str, Any]]:
        """Retrieve stored features"""
        
        try:
            if feature_store_type == 'local':
                return self._get_features_local(lead_id)
            elif feature_store_type == 'redis':
                return self._get_features_redis(lead_id)
            elif feature_store_type == 'postgres':
                return self._get_features_postgres(lead_id)
            else:
                raise ValueError(f"Unknown feature store type: {feature_store_type}")
        except Exception as e:
            self.logger.error(f"Failed to retrieve features: {e}")
            return None
    
    def _get_features_local(self, lead_id: str) -> Optional[Dict[str, Any]]:
        """Retrieve features from local storage"""
        try:
            feature_file = self.feature_store_path / f"features_{lead_id}.pkl"
            if feature_file.exists():
                with open(feature_file, 'rb') as f:
                    return pickle.load(f)
            return None
        except Exception as e:
            self.logger.error(f"Failed to retrieve features from local storage: {e}")
            return None
    
    def _get_features_redis(self, lead_id: str) -> Optional[Dict[str, Any]]:
        """Retrieve features from Redis"""
        try:
            redis_client = get_redis_connection()
            key = f"features:{lead_id}"
            feature_data = redis_client.get(key)
            
            if feature_data:
                return json.loads(feature_data)
            return None
        except Exception as e:
            self.logger.error(f"Failed to retrieve features from Redis: {e}")
            return None
    
    def _get_features_postgres(self, lead_id: str) -> Optional[Dict[str, Any]]:
        """Retrieve features from PostgreSQL"""
        try:
            conn = get_postgres_connection()
            cursor = conn.cursor()
            
            cursor.execute("""
                SELECT features FROM lead_features 
                WHERE lead_id = %s
            """, (lead_id,))
            
            result = cursor.fetchone()
            cursor.close()
            conn.close()
            
            if result:
                return json.loads(result[0])
            return None
        except Exception as e:
            self.logger.error(f"Failed to retrieve features from PostgreSQL: {e}")
            return None
    
    def _get_default_interaction_features(self) -> Dict[str, Any]:
        """Default interaction features for leads with no interactions"""
        return {
            'num_emails_sent': 0,
            'num_emails_opened': 0,
            'num_clicks': 0,
            'num_form_submissions': 0,
            'num_chat_interactions': 0,
            'total_interactions': 0,
            'email_open_rate': 0.0,
            'click_rate': 0.0,
            'last_interaction_days_ago': 999,
            'first_interaction_days_ago': 999,
            'preferred_channel': 'unknown',
            'channel_diversity': 0,
            'campaigns_engaged': 0,
            'primary_campaign': 'unknown'
        }
    
    def _get_default_rfm_features(self) -> Dict[str, Any]:
        """Default RFM features for leads with no conversions"""
        return {
            'days_since_last_conversion': 999,
            'total_conversions': 0,
            'conversion_frequency': 0.0,
            'total_conversion_value': 0.0,
            'avg_conversion_value': 0.0,
            'max_conversion_value': 0.0,
            'total_campaign_spend': 0.0,
            'avg_daily_spend': 0.0,
            'roi': 0.0
        }
    
    def _get_default_campaign_features(self) -> Dict[str, Any]:
        """Default campaign features"""
        return {
            'campaign_objective_unknown': 1.0
        }
    
    def _get_default_ab_features(self) -> Dict[str, Any]:
        """Default A/B testing features"""
        return {
            'variants_exposed': 0,
            'primary_variant': 'unknown',
            'variant_ctr': {},
            'conversion_lift': 0.0
        }
    
    def _get_default_text_features(self) -> Dict[str, Any]:
        """Default text features"""
        return {
            'text_length': 0,
            'word_count': 0,
            'avg_word_length': 0.0
        }
