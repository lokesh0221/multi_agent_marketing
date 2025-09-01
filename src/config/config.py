import os
from typing import Dict, Any
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    # Database Configuration
    DATABASE_URL: str = "postgresql://user:password@localhost/marketing_db"
    REDIS_URL: str = "redis://localhost:6379"
    
    # Agent Configuration
    LEAD_TRIAGE_AGENTS: int = 10
    ENGAGEMENT_AGENTS: int = 20
    OPTIMIZER_AGENTS: int = 7
    
    # MCP Configuration
    MCP_SERVER_HOST: str = "0.0.0.0"
    MCP_SERVER_PORT: int = 8000
    MCP_WEBSOCKET_PORT: int = 8000
    
    # Memory Configuration
    SHORT_TERM_TTL: int = 3600  # 1 hour
    LONG_TERM_TTL: int = 86400 * 30  # 30 days
    EPISODIC_TTL: int = 86400 * 90  # 90 days
    
    # Security
    SECRET_KEY: str = "your-secret-key-here"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    
    # Logging
    LOG_LEVEL: str = "INFO"
    
    class Config:
        env_file = ".env"

settings = Settings()

# Agent type mappings
AGENT_TYPES = {
    "LeadTriage": "LT",
    "Engagement": "EN", 
    "Optimizer": "OP"
}

# Resource URIs for MCP
RESOURCE_URIS = {
    "leads": "db://leads",
    "interactions": "db://interactions", 
    "campaigns": "db://campaigns",
    "analytics": "analytics://events",
    "knowledge_graph": "kg://graph",
    "memory_cache": "cache://memory"
}

# Handoff reasons
HANDOFF_REASONS = [
    "none", "high_value", "complaint", "legal", "complex_request"
]

# Action types
ACTION_TYPES = [
    "triage", "outreach", "optimize", "handoff", "escalate",
    "pause_campaign", "resume_campaign", "update_segment",
    "update_template", "consolidate_memory"
]
