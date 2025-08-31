"""
CSV to database mappings for data transformation.
"""

from typing import Dict, Any, List, Callable
from datetime import datetime, date
import json
import pandas as pd

class CSVMapping:
    """Base class for CSV to database mappings."""
    
    def __init__(self, csv_file: str, target_table: str, schema_name: str):
        self.csv_file = csv_file
        self.target_table = target_table
        self.schema_name = schema_name
        self.field_mappings = {}
        self.transformers = {}
    
    def add_field_mapping(self, csv_field: str, db_field: str, transformer: Callable = None):
        """Add a field mapping from CSV to database."""
        self.field_mappings[csv_field] = db_field
        if transformer:
            self.transformers[csv_field] = transformer
    
    def transform_row(self, row: Dict[str, Any]) -> Dict[str, Any]:
        """Transform a CSV row to database format."""
        transformed = {}
        
        for csv_field, db_field in self.field_mappings.items():
            if csv_field in row:
                value = row[csv_field]
                
                # Apply transformer if exists
                if csv_field in self.transformers:
                    value = self.transformers[csv_field](value)
                
                transformed[db_field] = value
        
        return transformed

# Utility transformers
def parse_datetime(value):
    """Parse datetime string to datetime object."""
    if pd.isna(value) or value == '':
        return None
    try:
        return pd.to_datetime(value)
    except:
        return None

def parse_date(value):
    """Parse date string to date object."""
    if pd.isna(value) or value == '':
        return None
    try:
        dt = pd.to_datetime(value)
        return dt.date() if dt else None
    except:
        return None

def parse_json(value):
    """Parse JSON string to dict."""
    if pd.isna(value) or value == '':
        return None
    try:
        return json.loads(value) if isinstance(value, str) else value
    except:
        return value

def parse_boolean(value):
    """Parse boolean value."""
    if pd.isna(value) or value == '':
        return None
    if isinstance(value, bool):
        return value
    return str(value).lower() in ('true', '1', 'yes', 'y')

def parse_float(value):
    """Parse float value."""
    if pd.isna(value) or value == '':
        return None
    try:
        return float(value)
    except:
        return None

def parse_int(value):
    """Parse integer value."""
    if pd.isna(value) or value == '':
        return None
    try:
        return int(float(value))
    except:
        return None

# Campaign mapping
campaigns_mapping = CSVMapping('campaigns.csv', 'campaigns', 'campaigns')
campaigns_mapping.add_field_mapping('campaign_id', 'campaign_id')
campaigns_mapping.add_field_mapping('name', 'name')
campaigns_mapping.add_field_mapping('objective', 'objective')
campaigns_mapping.add_field_mapping('start_date', 'start_date', parse_date)
campaigns_mapping.add_field_mapping('end_date', 'end_date', parse_date)
campaigns_mapping.add_field_mapping('channel_mix', 'channel_mix', parse_json)
campaigns_mapping.add_field_mapping('budgets', 'budgets', parse_json)
campaigns_mapping.add_field_mapping('owner_email', 'owner_email')
campaigns_mapping.add_field_mapping('primary_region', 'primary_region')
campaigns_mapping.add_field_mapping('target_personas', 'target_personas', parse_json)
campaigns_mapping.add_field_mapping('kpi', 'kpi', parse_json)

# Leads mapping
leads_mapping = CSVMapping('leads.csv', 'leads', 'leads')
leads_mapping.add_field_mapping('lead_id', 'lead_id')
leads_mapping.add_field_mapping('created_at', 'created_at', parse_datetime)
leads_mapping.add_field_mapping('last_active_at', 'last_active_at', parse_datetime)
leads_mapping.add_field_mapping('source', 'source')
leads_mapping.add_field_mapping('campaign_id', 'campaign_id')
leads_mapping.add_field_mapping('triage_category', 'triage_category')
leads_mapping.add_field_mapping('lead_status', 'lead_status')
leads_mapping.add_field_mapping('lead_score', 'lead_score', parse_float)
leads_mapping.add_field_mapping('company_size', 'company_size')
leads_mapping.add_field_mapping('industry', 'industry')
leads_mapping.add_field_mapping('persona', 'persona')
leads_mapping.add_field_mapping('region', 'region')
leads_mapping.add_field_mapping('preferred_channel', 'preferred_channel')
leads_mapping.add_field_mapping('gdpr_consent', 'gdpr_consent', parse_boolean)
leads_mapping.add_field_mapping('email', 'email')
leads_mapping.add_field_mapping('phone', 'phone')
leads_mapping.add_field_mapping('assigned_engagement_agent', 'assigned_engagement_agent')

# Interactions mapping
interactions_mapping = CSVMapping('interactions.csv', 'interactions', 'interactions')
interactions_mapping.add_field_mapping('interaction_id', 'interaction_id')
interactions_mapping.add_field_mapping('conversation_id', 'conversation_id')
interactions_mapping.add_field_mapping('lead_id', 'lead_id')
interactions_mapping.add_field_mapping('campaign_id', 'campaign_id')
interactions_mapping.add_field_mapping('timestamp', 'timestamp', parse_datetime)
interactions_mapping.add_field_mapping('channel', 'channel')
interactions_mapping.add_field_mapping('event_type', 'event_type')
interactions_mapping.add_field_mapping('agent_id', 'agent_id')
interactions_mapping.add_field_mapping('variant_id', 'variant_id')
interactions_mapping.add_field_mapping('outcome', 'outcome')
interactions_mapping.add_field_mapping('metadata_json', 'metadata_json', parse_json)

# Conversions mapping
conversions_mapping = CSVMapping('conversions.csv', 'conversions', 'conversions')
conversions_mapping.add_field_mapping('conversion_id', 'conversion_id')
conversions_mapping.add_field_mapping('lead_id', 'lead_id')
conversions_mapping.add_field_mapping('campaign_id', 'campaign_id')
conversions_mapping.add_field_mapping('conversion_date', 'conversion_date', parse_datetime)
conversions_mapping.add_field_mapping('conversion_type', 'conversion_type')
conversions_mapping.add_field_mapping('conversion_value', 'conversion_value', parse_float)
conversions_mapping.add_field_mapping('attribution_model', 'attribution_model')

# Agent actions mapping
agent_actions_mapping = CSVMapping('agent_actions.csv', 'agent_actions', 'agent_actions')
agent_actions_mapping.add_field_mapping('action_id', 'action_id')
agent_actions_mapping.add_field_mapping('agent_id', 'agent_id')
agent_actions_mapping.add_field_mapping('lead_id', 'lead_id')
agent_actions_mapping.add_field_mapping('action_type', 'action_type')
agent_actions_mapping.add_field_mapping('action_timestamp', 'action_timestamp', parse_datetime)
agent_actions_mapping.add_field_mapping('action_details', 'action_details', parse_json)
agent_actions_mapping.add_field_mapping('outcome', 'outcome')

# Campaign daily mapping
campaign_daily_mapping = CSVMapping('campaign_daily.csv', 'campaign_daily', 'campaign_daily')
campaign_daily_mapping.add_field_mapping('campaign_id', 'campaign_id')
campaign_daily_mapping.add_field_mapping('date', 'date', parse_date)
campaign_daily_mapping.add_field_mapping('impressions', 'impressions', parse_int)
campaign_daily_mapping.add_field_mapping('clicks', 'clicks', parse_int)
campaign_daily_mapping.add_field_mapping('conversions', 'conversions', parse_int)
campaign_daily_mapping.add_field_mapping('spend', 'spend', parse_float)
campaign_daily_mapping.add_field_mapping('ctr', 'ctr', parse_float)
campaign_daily_mapping.add_field_mapping('conversion_rate', 'conversion_rate', parse_float)

# Segments mapping
segments_mapping = CSVMapping('segments.csv', 'segments', 'segments')
segments_mapping.add_field_mapping('segment_id', 'segment_id')
segments_mapping.add_field_mapping('name', 'name')
segments_mapping.add_field_mapping('description', 'description')
segments_mapping.add_field_mapping('criteria', 'criteria', parse_json)
segments_mapping.add_field_mapping('lead_count', 'lead_count', parse_int)

# Security auth events mapping
security_auth_events_mapping = CSVMapping('security_auth_events.csv', 'security_auth_events', 'security_auth_events')
security_auth_events_mapping.add_field_mapping('event_id', 'event_id')
security_auth_events_mapping.add_field_mapping('user_id', 'user_id')
security_auth_events_mapping.add_field_mapping('event_type', 'event_type')
security_auth_events_mapping.add_field_mapping('event_timestamp', 'event_timestamp', parse_datetime)
security_auth_events_mapping.add_field_mapping('ip_address', 'ip_address')
security_auth_events_mapping.add_field_mapping('user_agent', 'user_agent')
security_auth_events_mapping.add_field_mapping('success', 'success', parse_boolean)
security_auth_events_mapping.add_field_mapping('failure_reason', 'failure_reason')

# Transport logs mapping
transport_logs_mapping = CSVMapping('transport_http_requests.csv', 'transport_logs', 'transport_logs')
transport_logs_mapping.add_field_mapping('log_id', 'log_id')
transport_logs_mapping.add_field_mapping('timestamp', 'timestamp', parse_datetime)
transport_logs_mapping.add_field_mapping('log_level', 'log_level')
transport_logs_mapping.add_field_mapping('service_name', 'service_name')
transport_logs_mapping.add_field_mapping('message', 'message')
transport_logs_mapping.add_field_mapping('metadata', 'metadata', parse_json)

# Memory short-term mapping (Redis)
memory_short_term_mapping = CSVMapping('memory_short_term.csv', 'memory_short_term', 'memory_short_term')
memory_short_term_mapping.add_field_mapping('session_id', 'session_id')
memory_short_term_mapping.add_field_mapping('lead_id', 'lead_id')
memory_short_term_mapping.add_field_mapping('conversation_id', 'conversation_id')
memory_short_term_mapping.add_field_mapping('memory_data', 'memory_data', parse_json)
memory_short_term_mapping.add_field_mapping('ttl_seconds', 'ttl_seconds', parse_int)
memory_short_term_mapping.add_field_mapping('created_at', 'created_at', parse_datetime)

# Memory long-term mapping (PostgreSQL + Vector)
memory_long_term_mapping = CSVMapping('memory_long_term.csv', 'memory_long_term', 'memory_long_term')
memory_long_term_mapping.add_field_mapping('memory_id', 'memory_id')
memory_long_term_mapping.add_field_mapping('lead_id', 'lead_id')
memory_long_term_mapping.add_field_mapping('memory_type', 'memory_type')
memory_long_term_mapping.add_field_mapping('memory_content', 'memory_content', parse_json)
memory_long_term_mapping.add_field_mapping('importance_score', 'importance_score', parse_float)
memory_long_term_mapping.add_field_mapping('created_at', 'created_at', parse_datetime)
memory_long_term_mapping.add_field_mapping('last_accessed', 'last_accessed', parse_datetime)

# Memory episodic mapping (PostgreSQL)
memory_episodic_mapping = CSVMapping('memory_episodic.csv', 'memory_episodic', 'memory_episodic')
memory_episodic_mapping.add_field_mapping('episode_id', 'episode_id')
memory_episodic_mapping.add_field_mapping('lead_id', 'lead_id')
memory_episodic_mapping.add_field_mapping('conversation_id', 'conversation_id')
memory_episodic_mapping.add_field_mapping('episode_summary', 'episode_summary')
memory_episodic_mapping.add_field_mapping('key_events', 'key_events', parse_json)
memory_episodic_mapping.add_field_mapping('emotional_tone', 'emotional_tone')
memory_episodic_mapping.add_field_mapping('created_at', 'created_at', parse_datetime)

# Semantic triples mapping (Neo4j)
semantic_triples_mapping = CSVMapping('semantic_kg_triples.csv', 'semantic_triples', 'semantic_triples')
semantic_triples_mapping.add_field_mapping('triple_id', 'triple_id')
semantic_triples_mapping.add_field_mapping('subject_id', 'subject_id')
semantic_triples_mapping.add_field_mapping('subject_type', 'subject_type')
semantic_triples_mapping.add_field_mapping('predicate', 'predicate')
semantic_triples_mapping.add_field_mapping('object_id', 'object_id')
semantic_triples_mapping.add_field_mapping('object_type', 'object_type')
semantic_triples_mapping.add_field_mapping('confidence', 'confidence', parse_float)
semantic_triples_mapping.add_field_mapping('source', 'source')
semantic_triples_mapping.add_field_mapping('created_at', 'created_at', parse_datetime)

# A/B variants mapping
ab_variants_mapping = CSVMapping('ab_variants.csv', 'ab_variants', 'ab_variants')
ab_variants_mapping.add_field_mapping('variant_id', 'variant_id')
ab_variants_mapping.add_field_mapping('campaign_id', 'campaign_id')
ab_variants_mapping.add_field_mapping('variant_name', 'variant_name')
ab_variants_mapping.add_field_mapping('variant_type', 'variant_type')
ab_variants_mapping.add_field_mapping('variant_config', 'variant_config', parse_json)
ab_variants_mapping.add_field_mapping('traffic_allocation', 'traffic_allocation', parse_float)
ab_variants_mapping.add_field_mapping('is_control', 'is_control', parse_boolean)
ab_variants_mapping.add_field_mapping('created_at', 'created_at', parse_datetime)

# Conversations mapping
conversations_mapping = CSVMapping('conversations.csv', 'conversations', 'conversations')
conversations_mapping.add_field_mapping('conversation_id', 'conversation_id')
conversations_mapping.add_field_mapping('lead_id', 'lead_id')
conversations_mapping.add_field_mapping('campaign_id', 'campaign_id')
conversations_mapping.add_field_mapping('agent_id', 'agent_id')
conversations_mapping.add_field_mapping('variant_id', 'variant_id')
conversations_mapping.add_field_mapping('start_time', 'start_time', parse_datetime)
conversations_mapping.add_field_mapping('end_time', 'end_time', parse_datetime)
conversations_mapping.add_field_mapping('channel', 'channel')
conversations_mapping.add_field_mapping('status', 'status')
conversations_mapping.add_field_mapping('summary', 'summary')
conversations_mapping.add_field_mapping('sentiment_score', 'sentiment_score', parse_float)
conversations_mapping.add_field_mapping('created_at', 'created_at', parse_datetime)

# Mapping registry
MAPPING_REGISTRY = {
    'campaigns.csv': campaigns_mapping,
    'leads.csv': leads_mapping,
    'interactions.csv': interactions_mapping,
    'conversions.csv': conversions_mapping,
    'agent_actions.csv': agent_actions_mapping,
    'campaign_daily.csv': campaign_daily_mapping,
    'segments.csv': segments_mapping,
    'security_auth_events.csv': security_auth_events_mapping,
    'transport_http_requests.csv': transport_logs_mapping,
    'memory_short_term.csv': memory_short_term_mapping,
    'memory_long_term.csv': memory_long_term_mapping,
    'memory_episodic.csv': memory_episodic_mapping,
    'semantic_kg_triples.csv': semantic_triples_mapping,
    'ab_variants.csv': ab_variants_mapping,
    'conversations.csv': conversations_mapping
}

def get_mapping(csv_file: str) -> CSVMapping:
    """Get mapping for a CSV file."""
    return MAPPING_REGISTRY.get(csv_file)

def get_all_mappings() -> Dict[str, CSVMapping]:
    """Get all available mappings."""
    return MAPPING_REGISTRY.copy()

def transform_csv_data(csv_file: str, data: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Transform CSV data using the appropriate mapping."""
    mapping = get_mapping(csv_file)
    if not mapping:
        raise ValueError(f"No mapping found for {csv_file}")
    
    transformed_data = []
    for row in data:
        transformed_row = mapping.transform_row(row)
        transformed_data.append(transformed_row)
    
    return transformed_data
