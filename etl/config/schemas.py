"""
Canonical schemas for data validation and transformation.
"""

from typing import Dict, Any, Optional, List
from datetime import datetime, date
from pydantic import BaseModel, Field, validator
import json

class CampaignSchema(BaseModel):
    """Canonical schema for campaign data."""
    campaign_id: str = Field(..., description="Unique campaign identifier")
    name: str = Field(..., description="Campaign name")
    objective: Optional[str] = Field(None, description="Campaign objective")
    start_date: Optional[date] = Field(None, description="Campaign start date")
    end_date: Optional[date] = Field(None, description="Campaign end date")
    channel_mix: Optional[Dict[str, Any]] = Field(None, description="Channel mix configuration")
    budgets: Optional[Dict[str, Any]] = Field(None, description="Budget allocation")
    owner_email: Optional[str] = Field(None, description="Campaign owner email")
    primary_region: Optional[str] = Field(None, description="Primary target region")
    target_personas: Optional[Dict[str, Any]] = Field(None, description="Target personas")
    kpi: Optional[Dict[str, Any]] = Field(None, description="Key performance indicators")
    
    @validator('channel_mix', 'budgets', 'target_personas', 'kpi', pre=True)
    def parse_json_fields(cls, v):
        if isinstance(v, str):
            return json.loads(v)
        return v

class LeadSchema(BaseModel):
    """Canonical schema for lead data."""
    lead_id: str = Field(..., description="Unique lead identifier")
    created_at: Optional[datetime] = Field(None, description="Lead creation timestamp")
    last_active_at: Optional[datetime] = Field(None, description="Last activity timestamp")
    source: Optional[str] = Field(None, description="Lead source")
    campaign_id: Optional[str] = Field(None, description="Associated campaign ID")
    triage_category: Optional[str] = Field(None, description="Triage category")
    lead_status: Optional[str] = Field(None, description="Current lead status")
    lead_score: Optional[float] = Field(None, ge=0, le=100, description="Lead score (0-100)")
    company_size: Optional[str] = Field(None, description="Company size category")
    industry: Optional[str] = Field(None, description="Industry")
    persona: Optional[str] = Field(None, description="Target persona")
    region: Optional[str] = Field(None, description="Geographic region")
    preferred_channel: Optional[str] = Field(None, description="Preferred communication channel")
    gdpr_consent: Optional[bool] = Field(None, description="GDPR consent status")
    email: Optional[str] = Field(None, description="Email address")
    phone: Optional[str] = Field(None, description="Phone number")
    assigned_engagement_agent: Optional[str] = Field(None, description="Assigned agent")

class InteractionSchema(BaseModel):
    """Canonical schema for interaction data."""
    interaction_id: str = Field(..., description="Unique interaction identifier")
    conversation_id: Optional[str] = Field(None, description="Conversation identifier")
    lead_id: Optional[str] = Field(None, description="Associated lead ID")
    campaign_id: Optional[str] = Field(None, description="Associated campaign ID")
    timestamp: Optional[datetime] = Field(None, description="Interaction timestamp")
    channel: Optional[str] = Field(None, description="Communication channel")
    event_type: Optional[str] = Field(None, description="Event type")
    agent_id: Optional[str] = Field(None, description="Agent identifier")
    variant_id: Optional[str] = Field(None, description="A/B test variant ID")
    outcome: Optional[str] = Field(None, description="Interaction outcome")
    metadata_json: Optional[Dict[str, Any]] = Field(None, description="Additional metadata")
    
    @validator('metadata_json', pre=True)
    def parse_metadata(cls, v):
        if isinstance(v, str):
            return json.loads(v)
        return v

class ConversionSchema(BaseModel):
    """Canonical schema for conversion data."""
    conversion_id: str = Field(..., description="Unique conversion identifier")
    lead_id: Optional[str] = Field(None, description="Associated lead ID")
    campaign_id: Optional[str] = Field(None, description="Associated campaign ID")
    conversion_date: Optional[datetime] = Field(None, description="Conversion date")
    conversion_type: Optional[str] = Field(None, description="Type of conversion")
    conversion_value: Optional[float] = Field(None, ge=0, description="Conversion value")
    attribution_model: Optional[str] = Field(None, description="Attribution model used")

class AgentActionSchema(BaseModel):
    """Canonical schema for agent action data."""
    action_id: str = Field(..., description="Unique action identifier")
    agent_id: Optional[str] = Field(None, description="Agent identifier")
    lead_id: Optional[str] = Field(None, description="Associated lead ID")
    action_type: Optional[str] = Field(None, description="Type of action")
    action_timestamp: Optional[datetime] = Field(None, description="Action timestamp")
    action_details: Optional[Dict[str, Any]] = Field(None, description="Action details")
    outcome: Optional[str] = Field(None, description="Action outcome")
    
    @validator('action_details', pre=True)
    def parse_action_details(cls, v):
        if isinstance(v, str):
            return json.loads(v)
        return v

class CampaignDailySchema(BaseModel):
    """Canonical schema for daily campaign metrics."""
    campaign_id: str = Field(..., description="Campaign identifier")
    date: date = Field(..., description="Date of metrics")
    impressions: Optional[int] = Field(None, ge=0, description="Number of impressions")
    clicks: Optional[int] = Field(None, ge=0, description="Number of clicks")
    conversions: Optional[int] = Field(None, ge=0, description="Number of conversions")
    spend: Optional[float] = Field(None, ge=0, description="Amount spent")
    ctr: Optional[float] = Field(None, ge=0, le=1, description="Click-through rate")
    conversion_rate: Optional[float] = Field(None, ge=0, le=1, description="Conversion rate")

class SegmentSchema(BaseModel):
    """Canonical schema for segment data."""
    segment_id: str = Field(..., description="Unique segment identifier")
    name: Optional[str] = Field(None, description="Segment name")
    description: Optional[str] = Field(None, description="Segment description")
    criteria: Optional[Dict[str, Any]] = Field(None, description="Segment criteria")
    lead_count: Optional[int] = Field(None, ge=0, description="Number of leads in segment")
    
    @validator('criteria', pre=True)
    def parse_criteria(cls, v):
        if isinstance(v, str):
            return json.loads(v)
        return v

class SecurityAuthEventSchema(BaseModel):
    """Canonical schema for security authentication events."""
    event_id: str = Field(..., description="Unique event identifier")
    user_id: Optional[str] = Field(None, description="User identifier")
    event_type: Optional[str] = Field(None, description="Event type")
    event_timestamp: Optional[datetime] = Field(None, description="Event timestamp")
    ip_address: Optional[str] = Field(None, description="IP address")
    user_agent: Optional[str] = Field(None, description="User agent string")
    success: Optional[bool] = Field(None, description="Authentication success")
    failure_reason: Optional[str] = Field(None, description="Failure reason if unsuccessful")

class TransportLogSchema(BaseModel):
    """Canonical schema for transport logs."""
    log_id: str = Field(..., description="Unique log identifier")
    timestamp: Optional[datetime] = Field(None, description="Log timestamp")
    log_level: Optional[str] = Field(None, description="Log level")
    service_name: Optional[str] = Field(None, description="Service name")
    message: Optional[str] = Field(None, description="Log message")
    metadata: Optional[Dict[str, Any]] = Field(None, description="Additional metadata")
    
    @validator('metadata', pre=True)
    def parse_metadata(cls, v):
        if isinstance(v, str):
            return json.loads(v)
        return v

class MemoryShortTermSchema(BaseModel):
    """Canonical schema for short-term memory data."""
    session_id: str = Field(..., description="Session identifier")
    lead_id: Optional[str] = Field(None, description="Associated lead ID")
    conversation_id: Optional[str] = Field(None, description="Conversation identifier")
    memory_data: Optional[Dict[str, Any]] = Field(None, description="Memory data")
    ttl_seconds: int = Field(..., ge=1, description="Time to live in seconds")
    created_at: Optional[datetime] = Field(None, description="Creation timestamp")
    
    @validator('memory_data', pre=True)
    def parse_memory_data(cls, v):
        if isinstance(v, str):
            return json.loads(v)
        return v

class MemoryLongTermSchema(BaseModel):
    """Canonical schema for long-term memory data."""
    memory_id: str = Field(..., description="Unique memory identifier")
    lead_id: Optional[str] = Field(None, description="Associated lead ID")
    memory_type: Optional[str] = Field(None, description="Type of memory")
    memory_content: Optional[Dict[str, Any]] = Field(None, description="Memory content")
    importance_score: Optional[float] = Field(None, ge=0, le=1, description="Importance score")
    created_at: Optional[datetime] = Field(None, description="Creation timestamp")
    last_accessed: Optional[datetime] = Field(None, description="Last access timestamp")
    
    @validator('memory_content', pre=True)
    def parse_memory_content(cls, v):
        if isinstance(v, str):
            return json.loads(v)
        return v

class MemoryEpisodicSchema(BaseModel):
    """Canonical schema for episodic memory data."""
    episode_id: str = Field(..., description="Unique episode identifier")
    lead_id: Optional[str] = Field(None, description="Associated lead ID")
    conversation_id: Optional[str] = Field(None, description="Conversation identifier")
    episode_summary: Optional[str] = Field(None, description="Episode summary")
    key_events: Optional[List[Dict[str, Any]]] = Field(None, description="Key events in episode")
    emotional_tone: Optional[str] = Field(None, description="Emotional tone")
    created_at: Optional[datetime] = Field(None, description="Creation timestamp")
    
    @validator('key_events', pre=True)
    def parse_key_events(cls, v):
        if isinstance(v, str):
            return json.loads(v)
        return v

class SemanticTripleSchema(BaseModel):
    """Canonical schema for semantic knowledge graph triples."""
    triple_id: str = Field(..., description="Unique triple identifier")
    subject_id: str = Field(..., description="Subject entity ID")
    subject_type: str = Field(..., description="Subject entity type")
    predicate: str = Field(..., description="Relationship predicate")
    object_id: str = Field(..., description="Object entity ID")
    object_type: str = Field(..., description="Object entity type")
    confidence: Optional[float] = Field(None, ge=0, le=1, description="Confidence score")
    source: Optional[str] = Field(None, description="Source of triple")
    created_at: Optional[datetime] = Field(None, description="Creation timestamp")

class ABVariantSchema(BaseModel):
    """Canonical schema for A/B test variants."""
    variant_id: str = Field(..., description="Unique variant identifier")
    campaign_id: Optional[str] = Field(None, description="Associated campaign ID")
    variant_name: Optional[str] = Field(None, description="Variant name")
    variant_type: Optional[str] = Field(None, description="Type of variant")
    variant_config: Optional[Dict[str, Any]] = Field(None, description="Variant configuration")
    traffic_allocation: Optional[float] = Field(None, ge=0, le=1, description="Traffic allocation percentage")
    is_control: Optional[bool] = Field(None, description="Is control variant")
    created_at: Optional[datetime] = Field(None, description="Creation timestamp")
    
    @validator('variant_config', pre=True)
    def parse_variant_config(cls, v):
        if isinstance(v, str):
            return json.loads(v)
        return v

class ConversationSchema(BaseModel):
    """Canonical schema for conversation data."""
    conversation_id: str = Field(..., description="Unique conversation identifier")
    lead_id: Optional[str] = Field(None, description="Associated lead ID")
    campaign_id: Optional[str] = Field(None, description="Associated campaign ID")
    agent_id: Optional[str] = Field(None, description="Agent identifier")
    variant_id: Optional[str] = Field(None, description="A/B test variant ID")
    start_time: Optional[datetime] = Field(None, description="Conversation start time")
    end_time: Optional[datetime] = Field(None, description="Conversation end time")
    channel: Optional[str] = Field(None, description="Communication channel")
    status: Optional[str] = Field(None, description="Conversation status")
    summary: Optional[str] = Field(None, description="Conversation summary")
    sentiment_score: Optional[float] = Field(None, ge=-1, le=1, description="Sentiment score")
    created_at: Optional[datetime] = Field(None, description="Creation timestamp")

# Schema registry for easy access
SCHEMA_REGISTRY = {
    'campaigns': CampaignSchema,
    'leads': LeadSchema,
    'interactions': InteractionSchema,
    'conversions': ConversionSchema,
    'agent_actions': AgentActionSchema,
    'campaign_daily': CampaignDailySchema,
    'segments': SegmentSchema,
    'security_auth_events': SecurityAuthEventSchema,
    'transport_logs': TransportLogSchema,
    'memory_short_term': MemoryShortTermSchema,
    'memory_long_term': MemoryLongTermSchema,
    'memory_episodic': MemoryEpisodicSchema,
    'semantic_triples': SemanticTripleSchema,
    'ab_variants': ABVariantSchema,
    'conversations': ConversationSchema
}

def get_schema(schema_name: str):
    """Get schema class by name."""
    return SCHEMA_REGISTRY.get(schema_name)

def validate_data(data: Dict[str, Any], schema_name: str) -> Dict[str, Any]:
    """Validate data against canonical schema."""
    schema_class = get_schema(schema_name)
    if not schema_class:
        raise ValueError(f"Unknown schema: {schema_name}")
    
    # Create schema instance for validation
    schema_instance = schema_class(**data)
    return schema_instance.dict()
