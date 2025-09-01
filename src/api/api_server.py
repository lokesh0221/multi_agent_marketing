#!/usr/bin/env python3
"""
Marketing Multi-Agent System API Server
Provides REST APIs for the complete multi-agent marketing system
"""

import asyncio
import logging
import json
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional
from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException, BackgroundTasks, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import uvicorn

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..'))

from src.agents import orchestrator
from src.memory import memory_system
from src.mcp import mcp_server
from src.models import Lead, Campaign, Interaction, ShortTermMemory, KnowledgeGraphTriple
from src.config import settings

# Configure logging
logging.basicConfig(
    level=getattr(logging, settings.LOG_LEVEL),
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# API Models
class LeadRequest(BaseModel):
    lead_id: str
    company_size: str
    industry: str
    persona: str
    region: str
    preferred_channel: str
    email: str
    phone: Optional[str] = None
    source: str = "api"
    campaign_id: Optional[str] = None

class InteractionRequest(BaseModel):
    lead_id: str
    interaction_type: str
    channel: str
    content: str
    metadata: Optional[Dict[str, Any]] = None

class CampaignRequest(BaseModel):
    campaign_id: str
    name: str
    budget: float
    target_audience: Dict[str, Any]
    optimization_type: str = "general"

class MemoryRequest(BaseModel):
    conversation_id: str
    lead_id: str
    last_utterance_summary: str
    active_intent: str
    slots_json: Dict[str, Any]

class KnowledgeGraphRequest(BaseModel):
    subject: str
    predicate: str
    object: str
    weight: float = 0.5
    source: str = "api"



# WebSocket connections
active_connections: Dict[str, WebSocket] = {}

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager"""
    # Startup
    logger.info("🚀 Starting Marketing Multi-Agent System API Server...")
    
    try:
        # Initialize memory system
        await memory_system.initialize()
        logger.info("✅ Memory system initialized")
        
        # Initialize MCP server
        await mcp_server.initialize()
        logger.info("✅ MCP server initialized")
        
        # Initialize agent orchestrator
        await orchestrator.initialize()
        logger.info("✅ Agent orchestrator initialized")
        
        logger.info(f"🎉 API Server ready! Available agents: {sum([len(orchestrator.lead_triage_agents), len(orchestrator.engagement_agents), len(orchestrator.optimizer_agents)])}")
        
    except Exception as e:
        logger.error(f"❌ Failed to initialize system: {e}")
        raise
    
    yield
    
    # Shutdown
    logger.info("🛑 Shutting down Marketing Multi-Agent System...")
    await orchestrator.close()
    logger.info("✅ System shutdown complete")

# Update FastAPI app with lifespan
app = FastAPI(
    title="Marketing Multi-Agent System API",
    description="REST API for the Marketing Multi-Agent System with AI memory capabilities",
    version="1.0.0",
    lifespan=lifespan
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Health and Status Endpoints
@app.get("/")
async def root():
    """Root endpoint with system status"""
    return {
        "message": "Marketing Multi-Agent System API",
        "version": "1.0.0",
        "status": "running",
        "timestamp": datetime.now().isoformat()
    }

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    try:
        # Check system components
        memory_ok = memory_system is not None
        orchestrator_ok = orchestrator is not None
        
        return {
            "status": "healthy" if memory_ok and orchestrator_ok else "degraded",
            "components": {
                "memory_system": "ok" if memory_ok else "error",
                "agent_orchestrator": "ok" if orchestrator_ok else "error",
                "mcp_server": "ok"
            },
            "timestamp": datetime.now().isoformat()
        }
    except Exception as e:
        return {
            "status": "unhealthy",
            "error": str(e),
            "timestamp": datetime.now().isoformat()
        }

@app.get("/status")
async def system_status():
    """Get detailed system status"""
    try:
        analytics = await orchestrator.get_system_analytics()
        return {
            "status": "operational",
            "agents": analytics['total_agents'],
            "health": analytics['system_health'],
            "performance": analytics['agent_performance'],
            "timestamp": datetime.now().isoformat()
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error getting system status: {e}")

# Lead Management APIs
@app.post("/leads/process")
async def process_lead(lead_request: LeadRequest, background_tasks: BackgroundTasks):
    """Process a new lead through the agent pipeline"""
    try:
        # Convert to lead format
        lead_data = {
            "lead_id": lead_request.lead_id,
            "created_at": datetime.now().isoformat(),
            "source": lead_request.source,
            "campaign_id": lead_request.campaign_id,
            "triage_category": "New Lead",
            "lead_status": "New",
            "lead_score": 50,  # Default score
            "company_size": lead_request.company_size,
            "industry": lead_request.industry,
            "persona": lead_request.persona,
            "region": lead_request.region,
            "preferred_channel": lead_request.preferred_channel,
            "gdpr_consent": True,
            "email": lead_request.email,
            "phone": lead_request.phone,
            "conversation_id": f"CONV-{lead_request.lead_id}"
        }
        
        # Process lead
        result = await orchestrator.process_new_lead(lead_data)
        
        return {
            "success": True,
            "lead_id": lead_request.lead_id,
            "result": result,
            "timestamp": datetime.now().isoformat()
        }
        
    except Exception as e:
        logger.error(f"Error processing lead: {e}")
        raise HTTPException(status_code=500, detail=f"Error processing lead: {e}")

@app.post("/leads/{lead_id}/interactions")
async def handle_interaction(lead_id: str, interaction_request: InteractionRequest):
    """Handle lead interaction"""
    try:
        interaction_data = {
            "interaction_id": f"INT-{datetime.now().timestamp()}",
            "lead_id": lead_id,
            "conversation_id": f"CONV-{lead_id}",
            "interaction_type": interaction_request.interaction_type,
            "channel": interaction_request.channel,
            "timestamp": datetime.now().isoformat(),
            "content": interaction_request.content,
            "metadata": interaction_request.metadata or {}
        }
        
        result = await orchestrator.handle_interaction(interaction_data)
        
        return {
            "success": True,
            "interaction_id": interaction_data["interaction_id"],
            "result": result,
            "timestamp": datetime.now().isoformat()
        }
        
    except Exception as e:
        logger.error(f"Error handling interaction: {e}")
        raise HTTPException(status_code=500, detail=f"Error handling interaction: {e}")

# Campaign Management APIs
@app.post("/campaigns/optimize")
async def optimize_campaign(campaign_request: CampaignRequest):
    """Optimize a campaign"""
    try:
        result = await orchestrator.optimize_campaign(
            campaign_request.campaign_id, 
            campaign_request.optimization_type
        )
        
        return {
            "success": True,
            "campaign_id": campaign_request.campaign_id,
            "result": result,
            "timestamp": datetime.now().isoformat()
        }
        
    except Exception as e:
        logger.error(f"Error optimizing campaign: {e}")
        raise HTTPException(status_code=500, detail=f"Error optimizing campaign: {e}")

@app.post("/campaigns/{campaign_id}/ab-test")
async def create_ab_test(campaign_id: str, test_type: str = "creative_test"):
    """Create A/B test for a campaign"""
    try:
        result = await orchestrator.create_ab_test(campaign_id, test_type)
        
        return {
            "success": True,
            "campaign_id": campaign_id,
            "test_type": test_type,
            "result": result,
            "timestamp": datetime.now().isoformat()
        }
        
    except Exception as e:
        logger.error(f"Error creating A/B test: {e}")
        raise HTTPException(status_code=500, detail=f"Error creating A/B test: {e}")

# Memory System APIs
@app.post("/memory/short-term")
async def store_short_term_memory(memory_request: MemoryRequest):
    """Store short-term memory"""
    try:
        memory_data = ShortTermMemory(
            conversation_id=memory_request.conversation_id,
            lead_id=memory_request.lead_id,
            last_utterance_summary=memory_request.last_utterance_summary,
            active_intent=memory_request.active_intent,
            slots_json=memory_request.slots_json,
            expires_at=datetime.now() + timedelta(hours=1)
        )
        
        success = await memory_system.store_short_term_memory(memory_data)
        
        return {
            "success": success,
            "conversation_id": memory_request.conversation_id,
            "stored": success,
            "timestamp": datetime.now().isoformat()
        }
        
    except Exception as e:
        logger.error(f"Error storing short-term memory: {e}")
        raise HTTPException(status_code=500, detail=f"Error storing memory: {e}")

@app.get("/memory/short-term/{conversation_id}")
async def get_short_term_memory(conversation_id: str):
    """Retrieve short-term memory"""
    try:
        memory = await memory_system.retrieve_short_term_memory(conversation_id)
        
        if memory:
            return {
                "success": True,
                "memory": {
                    "conversation_id": memory.conversation_id,
                    "lead_id": memory.lead_id,
                    "last_utterance_summary": memory.last_utterance_summary,
                    "active_intent": memory.active_intent,
                    "slots_json": memory.slots_json,
                    "expires_at": memory.expires_at.isoformat()
                },
                "timestamp": datetime.now().isoformat()
            }
        else:
            return {
                "success": False,
                "message": "Memory not found",
                "timestamp": datetime.now().isoformat()
            }
            
    except Exception as e:
        logger.error(f"Error retrieving short-term memory: {e}")
        raise HTTPException(status_code=500, detail=f"Error retrieving memory: {e}")

@app.post("/memory/knowledge-graph")
async def add_knowledge_triple(triple_request: KnowledgeGraphRequest):
    """Add knowledge graph triple"""
    try:
        triple = KnowledgeGraphTriple(
            subject=triple_request.subject,
            predicate=triple_request.predicate,
            object=triple_request.object,
            weight=triple_request.weight,
            source=triple_request.source
        )
        
        memory_system.add_knowledge_triple(triple)
        
        return {
            "success": True,
            "triple": {
                "subject": triple.subject,
                "predicate": triple.predicate,
                "object": triple.object,
                "weight": triple.weight
            },
            "timestamp": datetime.now().isoformat()
        }
        
    except Exception as e:
        logger.error(f"Error adding knowledge triple: {e}")
        raise HTTPException(status_code=500, detail=f"Error adding knowledge triple: {e}")

@app.get("/memory/knowledge-graph/{concept}")
async def query_knowledge_graph(concept: str, max_depth: int = 2):
    """Query knowledge graph for related concepts"""
    try:
        related_concepts = memory_system.find_related_concepts(concept, max_depth)
        
        return {
            "success": True,
            "concept": concept,
            "related_concepts": related_concepts,
            "count": len(related_concepts),
            "timestamp": datetime.now().isoformat()
        }
        
    except Exception as e:
        logger.error(f"Error querying knowledge graph: {e}")
        raise HTTPException(status_code=500, detail=f"Error querying knowledge graph: {e}")

# Analytics APIs
@app.get("/analytics/system")
async def get_system_analytics():
    """Get comprehensive system analytics"""
    try:
        analytics = await orchestrator.get_system_analytics()
        
        return {
            "success": True,
            "analytics": analytics,
            "timestamp": datetime.now().isoformat()
        }
        
    except Exception as e:
        logger.error(f"Error getting system analytics: {e}")
        raise HTTPException(status_code=500, detail=f"Error getting analytics: {e}")

@app.get("/analytics/agents")
async def get_agent_analytics():
    """Get agent-specific analytics"""
    try:
        analytics = await orchestrator.get_system_analytics()
        
        return {
            "success": True,
            "agent_distribution": analytics['total_agents'],
            "agent_performance": analytics['agent_performance'],
            "system_health": analytics['system_health'],
            "timestamp": datetime.now().isoformat()
        }
        
    except Exception as e:
        logger.error(f"Error getting agent analytics: {e}")
        raise HTTPException(status_code=500, detail=f"Error getting agent analytics: {e}")

# MCP JSON-RPC endpoint
@app.post("/mcp/jsonrpc")
async def handle_mcp_jsonrpc(request: Dict[str, Any]):
    """Handle MCP JSON-RPC 2.0 requests"""
    try:
        # Convert dict to MCPRequest object
        from src.models import MCPRequest
        mcp_request = MCPRequest(**request)
        
        # Process the MCP request
        result = await mcp_server.process_mcp_request(mcp_request)
        return result
    except Exception as e:
        logger.error(f"Error processing MCP request: {e}")
        raise HTTPException(status_code=500, detail=f"Error processing MCP request: {e}")

# MCP WebSocket endpoint
@app.websocket("/mcp/ws/{agent_id}")
async def mcp_websocket_endpoint(websocket: WebSocket, agent_id: str):
    """MCP WebSocket endpoint for agent communication"""
    await websocket.accept()
    active_connections[f"mcp_{agent_id}"] = websocket
    
    try:
        while True:
            # Handle MCP WebSocket messages
            data = await websocket.receive_text()
            message = json.loads(data)
            
            # Process MCP message
            response = await mcp_server.handle_websocket_message(agent_id, message)
            await websocket.send_text(json.dumps(response))
            
    except WebSocketDisconnect:
        logger.info(f"MCP WebSocket agent {agent_id} disconnected")
    except Exception as e:
        logger.error(f"MCP WebSocket error for {agent_id}: {e}")
    finally:
        if f"mcp_{agent_id}" in active_connections:
            del active_connections[f"mcp_{agent_id}"]

# WebSocket endpoint for real-time updates
@app.websocket("/ws/{client_id}")
async def websocket_endpoint(websocket: WebSocket, client_id: str):
    """WebSocket endpoint for real-time system updates"""
    await websocket.accept()
    active_connections[client_id] = websocket
    
    try:
        while True:
            # Send periodic system updates
            analytics = await orchestrator.get_system_analytics()
            await websocket.send_text(json.dumps({
                "type": "system_update",
                "data": analytics,
                "timestamp": datetime.now().isoformat()
            }))
            await asyncio.sleep(30)  # Update every 30 seconds
            
    except WebSocketDisconnect:
        logger.info(f"WebSocket client {client_id} disconnected")
    except Exception as e:
        logger.error(f"WebSocket error for {client_id}: {e}")
    finally:
        if client_id in active_connections:
            del active_connections[client_id]

# Utility endpoints
@app.get("/agents/status")
async def get_agent_status():
    """Get current agent status"""
    try:
        return {
            "success": True,
            "agents": {
                "lead_triage": len(orchestrator.lead_triage_agents),
                "engagement": len(orchestrator.engagement_agents),
                "optimizer": len(orchestrator.optimizer_agents)
            },
            "total": len(orchestrator.lead_triage_agents) + len(orchestrator.engagement_agents) + len(orchestrator.optimizer_agents),
            "timestamp": datetime.now().isoformat()
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error getting agent status: {e}")

@app.post("/system/restart")
async def restart_system():
    """Restart the entire system (admin only)"""
    try:
        logger.info("🔄 Restarting system...")
        
        # Close current system
        await orchestrator.close()
        
        # Reinitialize
        await orchestrator.initialize()
        
        return {
            "success": True,
            "message": "System restarted successfully",
            "timestamp": datetime.now().isoformat()
        }
    except Exception as e:
        logger.error(f"Error restarting system: {e}")
        raise HTTPException(status_code=500, detail=f"Error restarting system: {e}")

if __name__ == "__main__":
    uvicorn.run(
        "api_server:app",
        host=settings.MCP_SERVER_HOST,
        port=settings.MCP_SERVER_PORT,
        log_level=settings.LOG_LEVEL.lower(),
        reload=False
    )
