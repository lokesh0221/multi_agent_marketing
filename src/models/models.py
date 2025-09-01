from pydantic import BaseModel, Field
from typing import Dict, List, Optional, Any, Union
from datetime import datetime
from enum import Enum

class AgentType(str, Enum):
    LEAD_TRIAGE = "LeadTriage"
    ENGAGEMENT = "Engagement"
    OPTIMIZER = "Optimizer"
    MANAGER = "Manager"

class ActionType(str, Enum):
    TRIAGE = "triage"
    OUTREACH = "outreach"
    OPTIMIZE = "optimize"
    HANDOFF = "handoff"
    ESCALATE = "escalate"
    PAUSE_CAMPAIGN = "pause_campaign"
    RESUME_CAMPAIGN = "resume_campaign"
    UPDATE_SEGMENT = "update_segment"
    UPDATE_TEMPLATE = "update_template"
    CONSOLIDATE_MEMORY = "consolidate_memory"

class HandoffReason(str, Enum):
    NONE = "none"
    HIGH_VALUE = "high_value"
    COMPLAINT = "complaint"
    LEGAL = "legal"
    COMPLEX_REQUEST = "complex_request"

class TransportType(str, Enum):
    HTTP = "HTTP"
    WEBSOCKET = "WebSocket"

# Base Models
class BaseAgentModel(BaseModel):
    agent_id: str
    agent_type: AgentType
    status: str = "active"
    created_at: datetime = Field(default_factory=datetime.now)
    last_active: datetime = Field(default_factory=datetime.now)

class Lead(BaseModel):
    lead_id: str
    created_at: datetime
    source: str
    campaign_id: str
    triage_category: str
    lead_status: str
    lead_score: int = Field(ge=0, le=100)
    company_size: str
    industry: str
    persona: str
    region: str
    preferred_channel: str
    gdpr_consent: bool
    email: str
    phone: str
    assigned_engagement_agent: Optional[str] = None
    last_active_at: Optional[datetime] = None

class Campaign(BaseModel):
    campaign_id: str
    name: str
    objective: str
    start_date: datetime
    end_date: datetime
    channel_mix: List[str]
    daily_budget_usd: float
    total_budget_usd: float
    owner_email: str
    primary_region: str
    target_personas: List[str]
    kpi: str

class Interaction(BaseModel):
    interaction_id: str
    conversation_id: str
    lead_id: str
    campaign_id: str
    timestamp: datetime
    channel: str
    event_type: str
    agent_id: str
    variant_id: Optional[str] = None
    outcome: str
    metadata_json: Dict[str, Any]

class Conversation(BaseModel):
    conversation_id: str
    lead_id: str
    opened_at: datetime
    last_event_at: datetime
    status: str

# Memory Models
class ShortTermMemory(BaseModel):
    conversation_id: str
    lead_id: str
    last_utterance_summary: str
    active_intent: str
    slots_json: Dict[str, Any]
    expires_at: datetime

class LongTermMemory(BaseModel):
    lead_id: str
    region: str
    industry: str
    rfm_score: float = Field(ge=0.0, le=1.0)
    preferences_json: Dict[str, Any]
    last_updated_at: datetime

class EpisodicMemory(BaseModel):
    episode_id: str
    scenario: str
    action_sequence_json: List[Dict[str, Any]]
    outcome_score: float = Field(ge=0.0, le=1.0)
    notes: str

class KnowledgeGraphTriple(BaseModel):
    subject: str
    predicate: str
    object: str
    weight: float = Field(ge=0.1, le=1.0)
    source: str

# Agent Action Models
class AgentAction(BaseModel):
    action_id: str
    timestamp: datetime
    conversation_id: str
    lead_id: str
    action_type: ActionType
    source_agent: str
    source_agent_type: AgentType
    dest_agent_type: Optional[AgentType] = None
    handoff_context_json: Dict[str, Any]
    escalation_reason: HandoffReason

class HandoffContext(BaseModel):
    summary: str
    confidence: float = Field(ge=0.0, le=1.0)
    conversation_state: Dict[str, Any]
    campaign_context: Dict[str, Any]
    lead_preferences: Dict[str, Any]

# MCP Models
class MCPRequest(BaseModel):
    jsonrpc: str = "2.0"
    method: str
    params: Dict[str, Any]
    id: Union[str, int]

class MCPResponse(BaseModel):
    jsonrpc: str = "2.0"
    result: Optional[Dict[str, Any]] = None
    error: Optional[Dict[str, Any]] = None
    id: Union[str, int]

class MCPCall(BaseModel):
    rpc_id: str
    timestamp: datetime
    transport: TransportType
    method: str
    params_bytes: int
    duration_ms: int
    status_code: int
    source_agent_type: AgentType
    target_resource: str

class ResourceAccess(BaseModel):
    resource_uri: str
    timestamp: datetime
    scope: str
    operation: str
    success: bool
    actor: str

# Transport Models
class WebSocketSession(BaseModel):
    session_id: str
    timestamp: datetime
    messages_sent: int
    messages_received: int
    bytes_in: int
    bytes_out: int

class HTTPRequest(BaseModel):
    request_id: str
    timestamp: datetime
    method: str
    status_code: int
    bytes_in: int
    bytes_out: int

# Agent Communication Models
class AgentMessage(BaseModel):
    message_id: str
    timestamp: datetime
    sender_agent: str
    sender_type: AgentType
    recipient_agent: Optional[str] = None
    recipient_type: Optional[AgentType] = None
    message_type: str
    payload: Dict[str, Any]
    priority: int = Field(ge=1, le=5)

class CampaignUpdate(BaseModel):
    campaign_id: str
    timestamp: datetime
    update_type: str
    changes: Dict[str, Any]
    agent_id: str
    agent_type: AgentType

class LeadRecommendation(BaseModel):
    lead_id: str
    recommendation_type: str
    confidence: float = Field(ge=0.0, le=1.0)
    reasoning: str
    suggested_actions: List[Dict[str, Any]]
    agent_id: str
    agent_type: AgentType
