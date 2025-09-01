import asyncio
import logging
from datetime import datetime
from typing import Dict, List, Optional, Any
import uuid

from .lead_triage_agent import LeadTriageAgent
from .engagement_agent import EngagementAgent
from .campaign_optimizer_agent import CampaignOptimizerAgent
from ..models import AgentType, ActionType, HandoffReason
from ..config import settings

logger = logging.getLogger(__name__)

class AgentOrchestrator:
    """Orchestrates the three marketing agents and manages their interactions"""
    
    def __init__(self):
        self.lead_triage_agents: List[LeadTriageAgent] = []
        self.engagement_agents: List[EngagementAgent] = []
        self.optimizer_agents: List[CampaignOptimizerAgent] = []
        
        self.agent_pools = {
            AgentType.LEAD_TRIAGE: [],
            AgentType.ENGAGEMENT: [],
            AgentType.OPTIMIZER: []
        }
        
        self.work_queue = asyncio.Queue()
        self.active_conversations: Dict[str, Dict[str, Any]] = {}
        
    async def initialize(self):
        """Initialize all agents"""
        logger.info("Initializing Agent Orchestrator")
        
        # Create Lead Triage Agents
        for i in range(settings.LEAD_TRIAGE_AGENTS):
            agent_id = f"LT-{str(i+1).zfill(3)}"
            agent = LeadTriageAgent(agent_id)
            await agent.initialize()
            self.lead_triage_agents.append(agent)
            self.agent_pools[AgentType.LEAD_TRIAGE].append(agent)
        
        # Create Engagement Agents
        for i in range(settings.ENGAGEMENT_AGENTS):
            agent_id = f"EN-{str(i+1).zfill(3)}"
            agent = EngagementAgent(agent_id)
            await agent.initialize()
            self.engagement_agents.append(agent)
            self.agent_pools[AgentType.ENGAGEMENT].append(agent)
        
        # Create Optimizer Agents
        for i in range(settings.OPTIMIZER_AGENTS):
            agent_id = f"OP-{str(i+1).zfill(3)}"
            agent = CampaignOptimizerAgent(agent_id)
            await agent.initialize()
            self.optimizer_agents.append(agent)
            self.agent_pools[AgentType.OPTIMIZER].append(agent)
        
        logger.info(f"Initialized {len(self.lead_triage_agents)} Lead Triage agents")
        logger.info(f"Initialized {len(self.engagement_agents)} Engagement agents")
        logger.info(f"Initialized {len(self.optimizer_agents)} Optimizer agents")
    
    async def process_new_lead(self, lead_data: Dict[str, Any]) -> Dict[str, Any]:
        """Process a new lead through the agent pipeline"""
        try:
            lead_id = lead_data.get('lead_id')
            logger.info(f"Processing new lead: {lead_id}")
            
            # Assign to available Lead Triage agent
            triage_agent = await self._get_available_agent(AgentType.LEAD_TRIAGE)
            if not triage_agent:
                raise Exception("No available Lead Triage agents")
            
            # Process lead through triage
            triage_result = await triage_agent.process_lead(lead_data)
            
            # Determine next action based on triage result
            next_action = triage_result.get('next_action', {})
            
            if next_action.get('action') == 'handoff':
                # Handoff to appropriate agent type
                target_agent_type = next_action.get('target_agent_type')
                if target_agent_type == AgentType.ENGAGEMENT:
                    return await self._handoff_to_engagement(lead_data, triage_result)
                elif target_agent_type == AgentType.OPTIMIZER:
                    return await self._handoff_to_optimizer(lead_data, triage_result)
            
            return {
                "lead_id": lead_id,
                "status": "processed",
                "triage_result": triage_result,
                "next_action": next_action
            }
            
        except Exception as e:
            logger.error(f"Error processing new lead: {e}")
            raise
    
    async def handle_interaction(self, interaction_data: Dict[str, Any]) -> Dict[str, Any]:
        """Handle lead interaction through appropriate agent"""
        try:
            lead_id = interaction_data.get('lead_id')
            conversation_id = interaction_data.get('conversation_id')
            
            logger.info(f"Handling interaction for lead: {lead_id}")
            
            # Get conversation context
            conversation = self.active_conversations.get(conversation_id, {})
            current_agent_type = conversation.get('current_agent_type')
            
            if current_agent_type:
                # Handle with current agent
                agent = await self._get_agent_by_type_and_id(current_agent_type, conversation.get('agent_id'))
                if agent:
                    result = await agent.handle_interaction(interaction_data)
                    
                    # Check if handoff is needed
                    if result.get('handoff_needed'):
                        return await self._handle_agent_handoff(interaction_data, result)
                    
                    return result
            
            # Default to triage agent if no current agent
            triage_agent = await self._get_available_agent(AgentType.LEAD_TRIAGE)
            if triage_agent:
                return await triage_agent.handle_interaction(interaction_data)
            
            raise Exception("No available agents to handle interaction")
            
        except Exception as e:
            logger.error(f"Error handling interaction: {e}")
            raise
    
    async def _handoff_to_engagement(self, lead_data: Dict[str, Any], triage_result: Dict[str, Any]) -> Dict[str, Any]:
        """Handoff lead to engagement agent"""
        try:
            engagement_agent = await self._get_available_agent(AgentType.ENGAGEMENT)
            if not engagement_agent:
                raise Exception("No available Engagement agents")
            
            # Prepare handoff data
            handoff_data = {
                **lead_data,
                'triage_result': triage_result,
                'handoff_context': triage_result.get('handoff_context', {})
            }
            
            # Process with engagement agent
            engagement_result = await engagement_agent.process_lead(handoff_data)
            
            # Update conversation tracking
            conversation_id = lead_data.get('conversation_id')
            if conversation_id:
                self.active_conversations[conversation_id] = {
                    'current_agent_type': AgentType.ENGAGEMENT,
                    'agent_id': engagement_agent.agent_id,
                    'lead_id': lead_data.get('lead_id'),
                    'last_updated': datetime.now()
                }
            
            return {
                "lead_id": lead_data.get('lead_id'),
                "status": "handoff_completed",
                "from_agent": "LeadTriage",
                "to_agent": "Engagement",
                "triage_result": triage_result,
                "engagement_result": engagement_result
            }
            
        except Exception as e:
            logger.error(f"Error in handoff to engagement: {e}")
            raise
    
    async def _handoff_to_optimizer(self, lead_data: Dict[str, Any], triage_result: Dict[str, Any]) -> Dict[str, Any]:
        """Handoff lead to optimizer agent"""
        try:
            optimizer_agent = await self._get_available_agent(AgentType.OPTIMIZER)
            if not optimizer_agent:
                raise Exception("No available Optimizer agents")
            
            # Prepare handoff data
            handoff_data = {
                **lead_data,
                'triage_result': triage_result,
                'handoff_context': triage_result.get('handoff_context', {})
            }
            
            # Process with optimizer agent
            optimizer_result = await optimizer_agent.process_lead(handoff_data)
            
            # Update conversation tracking
            conversation_id = lead_data.get('conversation_id')
            if conversation_id:
                self.active_conversations[conversation_id] = {
                    'current_agent_type': AgentType.OPTIMIZER,
                    'agent_id': optimizer_agent.agent_id,
                    'lead_id': lead_data.get('lead_id'),
                    'last_updated': datetime.now()
                }
            
            return {
                "lead_id": lead_data.get('lead_id'),
                "status": "handoff_completed",
                "from_agent": "LeadTriage",
                "to_agent": "Optimizer",
                "triage_result": triage_result,
                "optimizer_result": optimizer_result
            }
            
        except Exception as e:
            logger.error(f"Error in handoff to optimizer: {e}")
            raise
    
    async def _handle_agent_handoff(self, interaction_data: Dict[str, Any], current_result: Dict[str, Any]) -> Dict[str, Any]:
        """Handle handoff between agents during interaction"""
        try:
            handoff_info = current_result.get('handoff_info', {})
            target_agent_type = handoff_info.get('target_agent_type')
            
            if target_agent_type == AgentType.ENGAGEMENT:
                return await self._handoff_to_engagement(interaction_data, current_result)
            elif target_agent_type == AgentType.OPTIMIZER:
                return await self._handoff_to_optimizer(interaction_data, current_result)
            else:
                raise Exception(f"Unknown target agent type: {target_agent_type}")
                
        except Exception as e:
            logger.error(f"Error handling agent handoff: {e}")
            raise
    
    async def _get_available_agent(self, agent_type: AgentType):
        """Get an available agent of the specified type"""
        agents = self.agent_pools.get(agent_type, [])
        
        for agent in agents:
            if agent.can_handle_workload():
                return agent
        
        return None
    
    async def _get_agent_by_type_and_id(self, agent_type: AgentType, agent_id: str):
        """Get agent by type and ID"""
        agents = self.agent_pools.get(agent_type, [])
        
        for agent in agents:
            if agent.agent_id == agent_id:
                return agent
        
        return None
    
    async def optimize_campaign(self, campaign_id: str, optimization_type: str = "general") -> Dict[str, Any]:
        """Optimize a campaign using optimizer agents"""
        try:
            optimizer_agent = await self._get_available_agent(AgentType.OPTIMIZER)
            if not optimizer_agent:
                raise Exception("No available Optimizer agents")
            
            result = await optimizer_agent.optimize_campaign(campaign_id, optimization_type)
            
            return {
                "campaign_id": campaign_id,
                "status": "optimized",
                "optimizer_agent": optimizer_agent.agent_id,
                "result": result
            }
            
        except Exception as e:
            logger.error(f"Error optimizing campaign: {e}")
            raise
    
    async def create_ab_test(self, campaign_id: str, test_type: str) -> Dict[str, Any]:
        """Create A/B test using optimizer agent"""
        try:
            optimizer_agent = await self._get_available_agent(AgentType.OPTIMIZER)
            if not optimizer_agent:
                raise Exception("No available Optimizer agents")
            
            result = await optimizer_agent.create_ab_test(campaign_id, test_type)
            
            return {
                "campaign_id": campaign_id,
                "status": "ab_test_created",
                "optimizer_agent": optimizer_agent.agent_id,
                "result": result
            }
            
        except Exception as e:
            logger.error(f"Error creating A/B test: {e}")
            raise
    
    async def get_system_analytics(self) -> Dict[str, Any]:
        """Get analytics for the entire agent system"""
        try:
            analytics = {
                "total_agents": {
                    "lead_triage": len(self.lead_triage_agents),
                    "engagement": len(self.engagement_agents),
                    "optimizer": len(self.optimizer_agents)
                },
                "active_conversations": len(self.active_conversations),
                "agent_performance": {},
                "system_health": {}
            }
            
            # Get performance metrics for each agent type
            for agent_type, agents in self.agent_pools.items():
                total_actions = 0
                total_handoffs = 0
                total_escalations = 0
                active_workload = 0
                
                for agent in agents:
                    metrics = await agent.get_performance_metrics()
                    total_actions += metrics.get('actions_completed', 0)
                    total_handoffs += metrics.get('successful_handoffs', 0)
                    total_escalations += metrics.get('escalations', 0)
                    active_workload += metrics.get('workload', 0)
                
                analytics["agent_performance"][agent_type.value] = {
                    "total_actions": total_actions,
                    "total_handoffs": total_handoffs,
                    "total_escalations": total_escalations,
                    "active_workload": active_workload,
                    "average_workload": active_workload / len(agents) if agents else 0
                }
            
            # System health metrics
            analytics["system_health"] = {
                "available_agents": {
                    "lead_triage": len([a for a in self.lead_triage_agents if a.can_handle_workload()]),
                    "engagement": len([a for a in self.engagement_agents if a.can_handle_workload()]),
                    "optimizer": len([a for a in self.optimizer_agents if a.can_handle_workload()])
                },
                "work_queue_size": self.work_queue.qsize(),
                "timestamp": datetime.now().isoformat()
            }
            
            return analytics
            
        except Exception as e:
            logger.error(f"Error getting system analytics: {e}")
            raise
    
    async def close(self):
        """Close all agents and cleanup"""
        logger.info("Closing Agent Orchestrator")
        
        # Close all agents
        for agent in self.lead_triage_agents:
            await agent.close()
        
        for agent in self.engagement_agents:
            await agent.close()
        
        for agent in self.optimizer_agents:
            await agent.close()
        
        logger.info("Agent Orchestrator closed")

# Global orchestrator instance
orchestrator = AgentOrchestrator()
