import asyncio
import json
import uuid
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any
from abc import ABC, abstractmethod
import httpx
import websockets

from ..models import (
    AgentType, ActionType, HandoffReason, AgentAction, HandoffContext,
    AgentMessage, MCPRequest, MCPResponse, ShortTermMemory, LongTermMemory
)
from ..config import settings, AGENT_TYPES
from ..memory import memory_system

logger = logging.getLogger(__name__)

class BaseAgent(ABC):
    """Base class for all marketing agents"""
    
    def __init__(self, agent_id: str, agent_type: AgentType):
        self.agent_id = agent_id
        self.agent_type = agent_type
        self.status = "active"
        self.created_at = datetime.now()
        self.last_active = datetime.now()
        
        # MCP client
        self.mcp_client = MCPClient()
        
        # Memory and context
        self.current_conversations: Dict[str, Dict[str, Any]] = {}
        self.workload = 0
        self.max_workload = 10
        
        # Performance metrics
        self.actions_completed = 0
        self.successful_handoffs = 0
        self.escalations = 0
        
    async def initialize(self):
        """Initialize agent connections and resources"""
        await self.mcp_client.initialize()
        logger.info(f"Agent {self.agent_id} ({self.agent_type}) initialized")
    
    @abstractmethod
    async def process_lead(self, lead_data: Dict[str, Any]) -> Dict[str, Any]:
        """Process a lead - to be implemented by subclasses"""
        pass
    
    @abstractmethod
    async def handle_interaction(self, interaction_data: Dict[str, Any]) -> Dict[str, Any]:
        """Handle an interaction - to be implemented by subclasses"""
        pass
    
    async def take_action(self, action_type: ActionType, context: Dict[str, Any]) -> AgentAction:
        """Take an action and log it"""
        action_id = f"ACT{str(uuid.uuid4()).replace('-', '')[:8].upper()}"
        
        action = AgentAction(
            action_id=action_id,
            timestamp=datetime.now(),
            conversation_id=context.get("conversation_id", ""),
            lead_id=context.get("lead_id", ""),
            action_type=action_type,
            source_agent=self.agent_id,
            source_agent_type=self.agent_type,
            dest_agent_type=context.get("dest_agent_type"),
            handoff_context_json=context.get("handoff_context", {}),
            escalation_reason=context.get("escalation_reason", HandoffReason.NONE)
        )
        
        # Log action via MCP
        await self.mcp_client.track_event({
            "event_type": "agent_action",
            "event_data": action.dict(),
            "agent_id": self.agent_id
        })
        
        self.actions_completed += 1
        self.last_active = datetime.now()
        
        return action
    
    async def handoff_to_agent(self, dest_agent_type: AgentType, context: Dict[str, Any]) -> bool:
        """Handoff to another agent type"""
        try:
            handoff_context = HandoffContext(
                summary=context.get("summary", "Agent handoff"),
                confidence=context.get("confidence", 0.8),
                conversation_state=context.get("conversation_state", {}),
                campaign_context=context.get("campaign_context", {}),
                lead_preferences=context.get("lead_preferences", {})
            )
            
            # Create handoff action
            action = await self.take_action(
                ActionType.HANDOFF,
                {
                    "conversation_id": context.get("conversation_id"),
                    "lead_id": context.get("lead_id"),
                    "dest_agent_type": dest_agent_type,
                    "handoff_context": handoff_context.dict(),
                    "escalation_reason": context.get("escalation_reason", HandoffReason.NONE)
                }
            )
            
            # Send handoff message via MCP
            await self.mcp_client.send_message({
                "message_type": "handoff",
                "sender_agent": self.agent_id,
                "sender_type": self.agent_type,
                "recipient_type": dest_agent_type,
                "payload": {
                    "action_id": action.action_id,
                    "context": handoff_context.dict(),
                    "priority": context.get("priority", 3)
                }
            })
            
            self.successful_handoffs += 1
            return True
            
        except Exception as e:
            logger.error(f"Error in handoff: {e}")
            return False
    
    async def escalate_issue(self, reason: HandoffReason, context: Dict[str, Any]) -> bool:
        """Escalate issue to manager"""
        try:
            action = await self.take_action(
                ActionType.ESCALATE,
                {
                    "conversation_id": context.get("conversation_id"),
                    "lead_id": context.get("lead_id"),
                    "dest_agent_type": AgentType.MANAGER,
                    "handoff_context": context.get("handoff_context", {}),
                    "escalation_reason": reason
                }
            )
            
            self.escalations += 1
            return True
            
        except Exception as e:
            logger.error(f"Error in escalation: {e}")
            return False
    
    async def store_short_term_memory(self, conversation_id: str, memory_data: Dict[str, Any]) -> bool:
        """Store short-term memory for a conversation"""
        try:
            memory = ShortTermMemory(
                conversation_id=conversation_id,
                lead_id=memory_data.get("lead_id", ""),
                last_utterance_summary=memory_data.get("last_utterance", ""),
                active_intent=memory_data.get("active_intent", ""),
                slots_json=memory_data.get("slots", {}),
                expires_at=datetime.now() + timedelta(hours=1)
            )
            
            return await memory_system.store_short_term_memory(memory)
            
        except Exception as e:
            logger.error(f"Error storing short-term memory: {e}")
            return False
    
    async def retrieve_short_term_memory(self, conversation_id: str) -> Optional[ShortTermMemory]:
        """Retrieve short-term memory for a conversation"""
        return await memory_system.retrieve_short_term_memory(conversation_id)
    
    async def get_lead_memory(self, lead_id: str) -> Optional[LongTermMemory]:
        """Get long-term memory for a lead"""
        return await memory_system.retrieve_long_term_memory(lead_id)
    
    async def consolidate_memory(self, lead_id: str, conversation_id: str) -> bool:
        """Consolidate short-term memory into long-term memory"""
        return await memory_system.consolidate_memory(lead_id, conversation_id)
    
    async def get_recommendations(self, context: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Get action recommendations from MCP"""
        try:
            response = await self.mcp_client.recommend_action({
                "agent_type": self.agent_type,
                "context": context
            })
            
            return response.get("recommendations", [])
            
        except Exception as e:
            logger.error(f"Error getting recommendations: {e}")
            return []
    
    def can_handle_workload(self) -> bool:
        """Check if agent can handle more workload"""
        return self.workload < self.max_workload
    
    def update_workload(self, change: int):
        """Update agent workload"""
        self.workload = max(0, min(self.max_workload, self.workload + change))
    
    async def get_performance_metrics(self) -> Dict[str, Any]:
        """Get agent performance metrics"""
        return {
            "agent_id": self.agent_id,
            "agent_type": self.agent_type,
            "status": self.status,
            "workload": self.workload,
            "max_workload": self.max_workload,
            "actions_completed": self.actions_completed,
            "successful_handoffs": self.successful_handoffs,
            "escalations": self.escalations,
            "last_active": self.last_active.isoformat(),
            "active_conversations": len(self.current_conversations)
        }
    
    async def close(self):
        """Close agent connections"""
        await self.mcp_client.close()
        logger.info(f"Agent {self.agent_id} closed")

class MCPClient:
    """MCP Client for agent communication"""
    
    def __init__(self):
        self.base_url = f"http://{settings.MCP_SERVER_HOST}:{settings.MCP_SERVER_PORT}"
        self.websocket_url = f"ws://{settings.MCP_SERVER_HOST}:{settings.MCP_WEBSOCKET_PORT}"
        self.http_client = None
        self.websocket = None
        
    async def initialize(self):
        """Initialize HTTP client"""
        self.http_client = httpx.AsyncClient(timeout=30.0)
    
    async def make_request(self, method: str, params: Dict[str, Any]) -> Dict[str, Any]:
        """Make MCP JSON-RPC request"""
        try:
            request = MCPRequest(
                jsonrpc="2.0",
                method=method,
                params=params,
                id=str(uuid.uuid4())
            )
            
            response = await self.http_client.post(
                f"{self.base_url}/mcp/jsonrpc",
                json=request.dict()
            )
            
            if response.status_code == 200:
                result = response.json()
                if "result" in result:
                    return result["result"]
                elif "error" in result:
                    raise Exception(f"MCP Error: {result['error']}")
                else:
                    raise Exception("Invalid MCP response")
            else:
                raise Exception(f"HTTP Error: {response.status_code}")
                
        except Exception as e:
            logger.error(f"Error making MCP request: {e}")
            # Return mock responses for demo purposes
            return self._get_mock_response(method, params)
    
    def _get_mock_response(self, method: str, params: Dict[str, Any]) -> Dict[str, Any]:
        """Return mock responses for MCP methods"""
        if method == "getLead":
            return {
                "lead_id": params.get("lead_id", "UNKNOWN"),
                "status": "active",
                "score": 75,
                "company_size": "Enterprise",
                "industry": "Technology"
            }
        elif method == "optimizeCampaign":
            return {
                "campaign_id": params.get("campaign_id", "UNKNOWN"),
                "optimization_type": params.get("type", "general"),
                "recommendations": [
                    "Increase budget allocation to high-performing segments",
                    "Adjust targeting parameters for better engagement",
                    "Optimize ad creative based on performance data"
                ],
                "expected_improvement": 0.15
            }
        elif method == "recommendAction":
            return {
                "recommended_action": "continue_engagement",
                "confidence": 0.85,
                "reasoning": "Lead shows positive engagement signals"
            }
        elif method == "trackEvent":
            return {"success": True, "event_id": f"EVT-{uuid.uuid4().hex[:8]}"}
        else:
            return {"success": True, "method": method}
    
    async def get_lead(self, lead_id: str) -> Dict[str, Any]:
        """Get lead information"""
        return await self.make_request("getLead", {"lead_id": lead_id})
    
    async def update_lead(self, lead_id: str, updates: Dict[str, Any]) -> Dict[str, Any]:
        """Update lead information"""
        return await self.make_request("updateLead", {
            "lead_id": lead_id,
            "updates": updates
        })
    
    async def get_campaign(self, campaign_id: str) -> Dict[str, Any]:
        """Get campaign information"""
        return await self.make_request("getCampaign", {"campaign_id": campaign_id})
    
    async def optimize_campaign(self, campaign_id: str, optimization_type: str = "general") -> Dict[str, Any]:
        """Optimize campaign"""
        return await self.make_request("optimizeCampaign", {
            "campaign_id": campaign_id,
            "type": optimization_type
        })
    
    async def track_event(self, event_data: Dict[str, Any]) -> Dict[str, Any]:
        """Track event"""
        return await self.make_request("trackEvent", event_data)
    
    async def store_memory(self, memory_type: str, memory_data: Dict[str, Any]) -> Dict[str, Any]:
        """Store memory"""
        return await self.make_request("storeMemory", {
            "memory_type": memory_type,
            "memory_data": memory_data
        })
    
    async def fetch_memory(self, memory_type: str, identifier: str) -> Dict[str, Any]:
        """Fetch memory"""
        return await self.make_request("fetchMemory", {
            "memory_type": memory_type,
            "identifier": identifier
        })
    
    async def consolidate_memory(self, lead_id: str, conversation_id: str) -> Dict[str, Any]:
        """Consolidate memory"""
        return await self.make_request("consolidateMemory", {
            "lead_id": lead_id,
            "conversation_id": conversation_id
        })
    
    async def search_knowledge_graph(self, query: str, max_results: int = 10) -> Dict[str, Any]:
        """Search knowledge graph"""
        return await self.make_request("searchGraph", {
            "query": query,
            "max_results": max_results
        })
    
    async def recommend_action(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """Get action recommendations"""
        return await self.make_request("recommendAction", context)
    
    async def send_message(self, message_data: Dict[str, Any]) -> bool:
        """Send message via WebSocket"""
        try:
            if not self.websocket:
                self.websocket = await websockets.connect(self.websocket_url)
            
            message = {
                "type": "agent_message",
                "data": message_data,
                "timestamp": datetime.now().isoformat()
            }
            
            await self.websocket.send(json.dumps(message))
            return True
            
        except Exception as e:
            logger.error(f"Error sending WebSocket message: {e}")
            return False
    
    async def close(self):
        """Close connections"""
        if self.http_client:
            await self.http_client.aclose()
        if self.websocket:
            await self.websocket.close()
