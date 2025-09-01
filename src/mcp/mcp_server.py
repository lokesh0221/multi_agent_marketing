import asyncio
import json
import uuid
import logging
from datetime import datetime
from typing import Dict, List, Optional, Any
from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException
from fastapi.middleware.cors import CORSMiddleware
import httpx

from ..models import (
    MCPRequest, MCPResponse, MCPCall, ResourceAccess, 
    AgentType, TransportType, Lead, Campaign, Interaction
)
from ..config import settings, RESOURCE_URIS
from ..memory import memory_system

# Configure logging
logging.basicConfig(level=getattr(logging, settings.LOG_LEVEL))
logger = logging.getLogger(__name__)

class MCPServer:
    """Model Context Protocol Server for secure data access"""
    
    def __init__(self):
        self.app = FastAPI(title="Marketing MCP Server", version="1.0.0")
        self.redis = None
        self.active_connections: Dict[str, WebSocket] = {}
        self.setup_routes()
        self.setup_middleware()
        
    def setup_middleware(self):
        """Setup CORS and other middleware"""
        self.app.add_middleware(
            CORSMiddleware,
            allow_origins=["*"],
            allow_credentials=True,
            allow_methods=["*"],
            allow_headers=["*"],
        )
    
    def setup_routes(self):
        """Setup API routes"""
        
        @self.app.post("/mcp/jsonrpc")
        async def handle_jsonrpc(request: MCPRequest):
            """Handle JSON-RPC 2.0 requests"""
            return await self.process_mcp_request(request)
        
        @self.app.websocket("/mcp/ws/{agent_id}")
        async def websocket_endpoint(websocket: WebSocket, agent_id: str):
            """WebSocket endpoint for real-time communication"""
            await self.handle_websocket_connection(websocket, agent_id)
        
        @self.app.get("/health")
        async def health_check():
            """Health check endpoint"""
            return {"status": "healthy", "timestamp": datetime.now().isoformat()}
        
        @self.app.get("/resources")
        async def list_resources():
            """List available resources"""
            return {"resources": list(RESOURCE_URIS.values())}
    
    async def initialize(self):
        """Initialize MCP server"""
        self.redis = None  # Use in-memory storage for demo
        await memory_system.initialize()
        logger.info("MCP Server initialized with in-memory storage")
    
    async def process_mcp_request(self, request: MCPRequest) -> MCPResponse:
        """Process MCP JSON-RPC request"""
        start_time = datetime.now()
        rpc_id = str(uuid.uuid4())
        
        try:
            # Log the request
            await self.log_mcp_call(
                rpc_id=rpc_id,
                timestamp=start_time,
                transport=TransportType.HTTP,
                method=request.method,
                params_bytes=len(json.dumps(request.params)),
                source_agent_type=request.params.get("agent_type", "Unknown"),
                target_resource=request.params.get("resource", "Unknown")
            )
            
            # Process the request based on method
            result = await self.execute_mcp_method(request.method, request.params)
            
            # Log successful response
            duration_ms = int((datetime.now() - start_time).total_seconds() * 1000)
            await self.log_resource_access(
                resource_uri=request.params.get("resource", "Unknown"),
                timestamp=start_time,
                scope="read",
                operation=request.method,
                success=True,
                actor=request.params.get("agent_type", "Unknown")
            )
            
            return MCPResponse(
                jsonrpc="2.0",
                result=result,
                id=request.id
            )
            
        except Exception as e:
            logger.error(f"Error processing MCP request: {e}")
            
            # Log failed response
            duration_ms = int((datetime.now() - start_time).total_seconds() * 1000)
            await self.log_resource_access(
                resource_uri=request.params.get("resource", "Unknown"),
                timestamp=start_time,
                scope="read",
                operation=request.method,
                success=False,
                actor=request.params.get("agent_type", "Unknown")
            )
            
            return MCPResponse(
                jsonrpc="2.0",
                error={
                    "code": -32603,
                    "message": "Internal error",
                    "data": str(e)
                },
                id=request.id
            )
    
    async def execute_mcp_method(self, method: str, params: Dict[str, Any]) -> Dict[str, Any]:
        """Execute MCP method based on method name"""
        
        if method == "getLead":
            return await self.get_lead(params)
        elif method == "updateLead":
            return await self.update_lead(params)
        elif method == "searchLeads":
            return await self.search_leads(params)
        elif method == "getCampaign":
            return await self.get_campaign(params)
        elif method == "optimizeCampaign":
            return await self.optimize_campaign(params)
        elif method == "trackEvent":
            return await self.track_event(params)
        elif method == "storeMemory":
            return await self.store_memory(params)
        elif method == "fetchMemory":
            return await self.fetch_memory(params)
        elif method == "consolidateMemory":
            return await self.consolidate_memory(params)
        elif method == "searchGraph":
            return await self.search_knowledge_graph(params)
        elif method == "recommendAction":
            return await self.recommend_action(params)
        else:
            raise ValueError(f"Unknown MCP method: {method}")
    
    # Lead Management Methods
    async def get_lead(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Get lead information"""
        lead_id = params.get("lead_id")
        if not lead_id:
            raise ValueError("lead_id is required")
        
        # In a real implementation, this would query the database
        # For now, return mock data
        return {
            "lead_id": lead_id,
            "status": "active",
            "score": 75,
            "preferences": {"channel": "email", "time": "morning"}
        }
    
    async def update_lead(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Update lead information"""
        lead_id = params.get("lead_id")
        updates = params.get("updates", {})
        
        if not lead_id:
            raise ValueError("lead_id is required")
        
        # In a real implementation, this would update the database
        return {
            "lead_id": lead_id,
            "updated": True,
            "changes": updates
        }
    
    async def search_leads(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Search leads based on criteria"""
        criteria = params.get("criteria", {})
        limit = params.get("limit", 10)
        
        # In a real implementation, this would query the database
        return {
            "leads": [],
            "total": 0,
            "criteria": criteria
        }
    
    # Campaign Management Methods
    async def get_campaign(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Get campaign information"""
        campaign_id = params.get("campaign_id")
        if not campaign_id:
            raise ValueError("campaign_id is required")
        
        return {
            "campaign_id": campaign_id,
            "name": "Sample Campaign",
            "status": "active",
            "performance": {"ctr": 0.05, "conversion_rate": 0.02}
        }
    
    async def optimize_campaign(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Optimize campaign based on performance data"""
        campaign_id = params.get("campaign_id")
        optimization_type = params.get("type", "general")
        
        if not campaign_id:
            raise ValueError("campaign_id is required")
        
        # In a real implementation, this would run optimization algorithms
        return {
            "campaign_id": campaign_id,
            "optimizations": [
                {"type": "budget_allocation", "recommendation": "Increase budget by 20%"},
                {"type": "targeting", "recommendation": "Focus on high-value segments"}
            ],
            "expected_improvement": 0.15
        }
    
    # Event Tracking Methods
    async def track_event(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Track marketing event"""
        event_type = params.get("event_type")
        event_data = params.get("event_data", {})
        
        if not event_type:
            raise ValueError("event_type is required")
        
        # Store event in Redis for real-time analytics
        event_id = str(uuid.uuid4())
        event_record = {
            "event_id": event_id,
            "event_type": event_type,
            "event_data": event_data,
            "timestamp": datetime.now().isoformat(),
            "agent_id": params.get("agent_id")
        }
        
        await self.redis.lpush("events", json.dumps(event_record))
        await self.redis.ltrim("events", 0, 9999)  # Keep last 10k events
        
        return {
            "event_id": event_id,
            "tracked": True
        }
    
    # Memory Management Methods
    async def store_memory(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Store memory in the AI memory system"""
        memory_type = params.get("memory_type")
        memory_data = params.get("memory_data", {})
        
        if memory_type == "short_term":
            from models import ShortTermMemory
            memory = ShortTermMemory(**memory_data)
            success = await memory_system.store_short_term_memory(memory)
        elif memory_type == "long_term":
            from models import LongTermMemory
            memory = LongTermMemory(**memory_data)
            success = await memory_system.store_long_term_memory(memory)
        elif memory_type == "episodic":
            from models import EpisodicMemory
            memory = EpisodicMemory(**memory_data)
            success = await memory_system.store_episodic_memory(memory)
        else:
            raise ValueError(f"Unknown memory type: {memory_type}")
        
        return {
            "memory_type": memory_type,
            "stored": success
        }
    
    async def fetch_memory(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Fetch memory from the AI memory system"""
        memory_type = params.get("memory_type")
        identifier = params.get("identifier")
        
        if memory_type == "short_term":
            memory = await memory_system.retrieve_short_term_memory(identifier)
        elif memory_type == "long_term":
            memory = await memory_system.retrieve_long_term_memory(identifier)
        elif memory_type == "episodic":
            memory = await memory_system.retrieve_episodic_memory(identifier)
        else:
            raise ValueError(f"Unknown memory type: {memory_type}")
        
        return {
            "memory_type": memory_type,
            "memory": memory.dict() if memory else None
        }
    
    async def consolidate_memory(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Consolidate short-term memory into long-term memory"""
        lead_id = params.get("lead_id")
        conversation_id = params.get("conversation_id")
        
        if not lead_id or not conversation_id:
            raise ValueError("lead_id and conversation_id are required")
        
        success = await memory_system.consolidate_memory(lead_id, conversation_id)
        
        return {
            "consolidated": success,
            "lead_id": lead_id,
            "conversation_id": conversation_id
        }
    
    # Knowledge Graph Methods
    async def search_knowledge_graph(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Search the knowledge graph"""
        query = params.get("query")
        max_results = params.get("max_results", 10)
        
        if not query:
            raise ValueError("query is required")
        
        # Search knowledge graph
        related_concepts = memory_system.find_related_concepts(query, max_depth=2)
        
        return {
            "query": query,
            "results": related_concepts[:max_results],
            "total_found": len(related_concepts)
        }
    
    # Action Recommendation Methods
    async def recommend_action(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Recommend actions based on context"""
        context = params.get("context", {})
        agent_type = params.get("agent_type")
        
        if not agent_type:
            raise ValueError("agent_type is required")
        
        # In a real implementation, this would use ML models to recommend actions
        recommendations = []
        
        if agent_type == AgentType.LEAD_TRIAGE:
            recommendations = [
                {"action": "assign_engagement", "confidence": 0.85, "reason": "High lead score"},
                {"action": "update_segment", "confidence": 0.72, "reason": "Industry match"}
            ]
        elif agent_type == AgentType.ENGAGEMENT:
            recommendations = [
                {"action": "send_email", "confidence": 0.78, "reason": "Preferred channel"},
                {"action": "schedule_call", "confidence": 0.65, "reason": "High engagement"}
            ]
        elif agent_type == AgentType.OPTIMIZER:
            recommendations = [
                {"action": "adjust_budget", "confidence": 0.82, "reason": "Performance trend"},
                {"action": "update_targeting", "confidence": 0.71, "reason": "Audience insights"}
            ]
        
        return {
            "agent_type": agent_type,
            "recommendations": recommendations,
            "context": context
        }
    
    # WebSocket Management
    async def handle_websocket_connection(self, websocket: WebSocket, agent_id: str):
        """Handle WebSocket connection for real-time communication"""
        await websocket.accept()
        self.active_connections[agent_id] = websocket
        
        try:
            while True:
                # Receive message
                data = await websocket.receive_text()
                message = json.loads(data)
                
                # Process as MCP request
                if message.get("jsonrpc") == "2.0":
                    request = MCPRequest(**message)
                    response = await self.process_mcp_request(request)
                    await websocket.send_text(response.json())
                else:
                    # Handle other message types
                    await self.handle_websocket_message(agent_id, message)
                    
        except WebSocketDisconnect:
            logger.info(f"WebSocket disconnected: {agent_id}")
        except Exception as e:
            logger.error(f"WebSocket error: {e}")
        finally:
            if agent_id in self.active_connections:
                del self.active_connections[agent_id]
    
    async def handle_websocket_message(self, agent_id: str, message: Dict[str, Any]):
        """Handle non-MCP WebSocket messages"""
        message_type = message.get("type")
        
        if message_type == "ping":
            await self.active_connections[agent_id].send_text(json.dumps({"type": "pong"}))
        elif message_type == "broadcast":
            # Broadcast message to all connected agents
            await self.broadcast_message(message)
    
    async def broadcast_message(self, message: Dict[str, Any]):
        """Broadcast message to all connected agents"""
        disconnected = []
        
        for agent_id, websocket in self.active_connections.items():
            try:
                await websocket.send_text(json.dumps(message))
            except Exception as e:
                logger.error(f"Error broadcasting to {agent_id}: {e}")
                disconnected.append(agent_id)
        
        # Remove disconnected connections
        for agent_id in disconnected:
            del self.active_connections[agent_id]
    
    # Logging Methods
    async def log_mcp_call(self, **kwargs):
        """Log MCP call for monitoring"""
        try:
            if self.redis is None:
                logger.info(f"MCP call logged (in-memory): {kwargs.get('method', 'unknown')}")
                return
            call_data = MCPCall(**kwargs)
            await self.redis.lpush("mcp_calls", call_data.json())
            await self.redis.ltrim("mcp_calls", 0, 9999)  # Keep last 10k calls
        except Exception as e:
            logger.error(f"Error logging MCP call: {e}")
    
    async def log_resource_access(self, **kwargs):
        """Log resource access for security monitoring"""
        try:
            if self.redis is None:
                logger.info(f"Resource access logged (in-memory): {kwargs.get('operation', 'unknown')}")
                return
            access_data = ResourceAccess(**kwargs)
            await self.redis.lpush("resource_access", access_data.json())
            await self.redis.ltrim("resource_access", 0, 9999)  # Keep last 10k accesses
        except Exception as e:
            logger.error(f"Error logging resource access: {e}")
    
    async def close(self):
        """Close server connections"""
        if self.redis:
            await self.redis.close()
        await memory_system.close()

# Global MCP server instance
mcp_server = MCPServer()

# FastAPI app instance for running the server
app = mcp_server.app
