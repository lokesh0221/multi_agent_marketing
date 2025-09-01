import asyncio
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any
import random

from .base_agent import BaseAgent
from ..models import AgentType, ActionType, HandoffReason, ShortTermMemory
from ..memory import memory_system

logger = logging.getLogger(__name__)

class EngagementAgent(BaseAgent):
    """Engagement Agent - Handles lead interactions and conversations"""
    
    def __init__(self, agent_id: str):
        super().__init__(agent_id, AgentType.ENGAGEMENT)
        self.max_workload = 8  # Lower capacity for quality engagement
        
        # Engagement templates and strategies
        self.email_templates = {
            "welcome": {
                "subject": "Welcome to {company_name}!",
                "body": "Hi {first_name}, welcome to our community. We're excited to help you succeed."
            },
            "nurture": {
                "subject": "How can we help you grow?",
                "body": "Hi {first_name}, we noticed you're interested in {interest}. Here's how we can help..."
            },
            "demo_request": {
                "subject": "Your personalized demo is ready",
                "body": "Hi {first_name}, we've prepared a demo tailored to your {industry} needs."
            },
            "follow_up": {
                "subject": "Following up on our conversation",
                "body": "Hi {first_name}, I wanted to follow up on our recent conversation about {topic}."
            }
        }
        
        # Conversation flows
        self.conversation_flows = {
            "demo_request": ["greeting", "qualification", "demo_scheduling", "next_steps"],
            "pricing_inquiry": ["greeting", "needs_assessment", "pricing_discussion", "proposal"],
            "general_inquiry": ["greeting", "information_gathering", "solution_presentation", "follow_up"],
            "complaint": ["apology", "issue_understanding", "resolution", "satisfaction_check"]
        }
        
        # Engagement channels
        self.channels = ["email", "sms", "call", "social", "web"]
    
    async def initialize(self):
        """Initialize engagement agent"""
        await super().initialize()
        logger.info(f"Engagement Agent {self.agent_id} initialized")
    
    async def process_lead(self, lead_data: Dict[str, Any]) -> Dict[str, Any]:
        """Process a lead for engagement - create engagement plan"""
        try:
            self.update_workload(1)
            
            lead_id = lead_data.get('lead_id')
            lead_score = lead_data.get('lead_score', 50)
            triage_category = lead_data.get('triage_category', 'Cold Lead')
            
            logger.info(f"Creating engagement plan for lead {lead_id}")
            
            # Get lead memory
            lead_memory = await self.get_lead_memory(lead_id)
            
            # Create engagement plan
            engagement_plan = await self._create_engagement_plan(lead_data, lead_memory)
            
            # Get recommendations
            recommendations = await self.get_recommendations({
                "lead_id": lead_id,
                "lead_score": lead_score,
                "triage_category": triage_category,
                "engagement_plan": engagement_plan
            })
            
            # Take outreach action
            action = await self.take_action(
                ActionType.OUTREACH,
                {
                    "lead_id": lead_id,
                    "conversation_id": lead_data.get('conversation_id', ''),
                    "handoff_context": {
                        "engagement_plan": engagement_plan,
                        "recommendations": recommendations
                    }
                }
            )
            
            # Store engagement context in short-term memory
            await self.store_short_term_memory(
                lead_data.get('conversation_id', ''),
                {
                    "lead_id": lead_id,
                    "last_utterance": f"Engagement plan created: {engagement_plan['strategy']}",
                    "active_intent": "engagement_planning",
                    "slots": {
                        "engagement_plan": engagement_plan,
                        "recommendations": recommendations
                    }
                }
            )
            
            result = {
                "lead_id": lead_id,
                "engagement_plan": engagement_plan,
                "action_taken": action.action_id,
                "recommendations": recommendations
            }
            
            self.update_workload(-1)
            return result
            
        except Exception as e:
            logger.error(f"Error processing lead for engagement: {e}")
            self.update_workload(-1)
            raise
    
    async def _create_engagement_plan(self, lead_data: Dict[str, Any], lead_memory: Optional[Any]) -> Dict[str, Any]:
        """Create personalized engagement plan"""
        
        lead_score = lead_data.get('lead_score', 50)
        triage_category = lead_data.get('triage_category', 'Cold Lead')
        preferred_channel = lead_data.get('preferred_channel', 'email')
        industry = lead_data.get('industry', 'Unknown')
        persona = lead_data.get('persona', 'Unknown')
        
        # Determine engagement strategy
        if lead_score >= 80:
            strategy = "high_touch"
            frequency = "daily"
            channels = [preferred_channel, "call"]
        elif lead_score >= 60:
            strategy = "nurture"
            frequency = "weekly"
            channels = [preferred_channel, "email"]
        else:
            strategy = "awareness"
            frequency = "biweekly"
            channels = ["email"]
        
        # Create personalized content
        content_theme = self._determine_content_theme(industry, persona)
        
        # Set engagement timeline
        timeline = self._create_engagement_timeline(strategy, frequency)
        
        # Define success metrics
        success_metrics = {
            "response_rate": 0.0,
            "meeting_booked": False,
            "demo_requested": False,
            "conversion": False
        }
        
        engagement_plan = {
            "strategy": strategy,
            "frequency": frequency,
            "channels": channels,
            "content_theme": content_theme,
            "timeline": timeline,
            "success_metrics": success_metrics,
            "personalization": {
                "industry": industry,
                "persona": persona,
                "preferred_channel": preferred_channel,
                "lead_score": lead_score
            }
        }
        
        return engagement_plan
    
    def _determine_content_theme(self, industry: str, persona: str) -> str:
        """Determine content theme based on industry and persona"""
        
        industry_themes = {
            "FinTech": "compliance_security",
            "HealthTech": "patient_care",
            "SaaS": "productivity",
            "E-commerce": "customer_experience",
            "Manufacturing": "efficiency",
            "Media": "content_creation"
        }
        
        persona_themes = {
            "Founder": "business_growth",
            "CMO": "marketing_roi",
            "Engineer": "technical_implementation",
            "Marketing Manager": "campaign_optimization",
            "Sales Lead": "revenue_generation"
        }
        
        industry_theme = industry_themes.get(industry, "general")
        persona_theme = persona_themes.get(persona, "business_value")
        
        return f"{industry_theme}_{persona_theme}"
    
    def _create_engagement_timeline(self, strategy: str, frequency: str) -> List[Dict[str, Any]]:
        """Create engagement timeline"""
        
        timeline = []
        current_date = datetime.now()
        
        if strategy == "high_touch":
            steps = [
                {"day": 0, "action": "welcome_email", "channel": "email"},
                {"day": 1, "action": "follow_up_call", "channel": "call"},
                {"day": 3, "action": "personalized_content", "channel": "email"},
                {"day": 5, "action": "demo_offer", "channel": "email"},
                {"day": 7, "action": "final_follow_up", "channel": "call"}
            ]
        elif strategy == "nurture":
            steps = [
                {"day": 0, "action": "welcome_email", "channel": "email"},
                {"day": 7, "action": "educational_content", "channel": "email"},
                {"day": 14, "action": "case_study", "channel": "email"},
                {"day": 21, "action": "demo_offer", "channel": "email"},
                {"day": 28, "action": "final_offer", "channel": "email"}
            ]
        else:  # awareness
            steps = [
                {"day": 0, "action": "welcome_email", "channel": "email"},
                {"day": 14, "action": "educational_content", "channel": "email"},
                {"day": 28, "action": "newsletter", "channel": "email"},
                {"day": 42, "action": "re_engagement", "channel": "email"}
            ]
        
        for step in steps:
            step_date = current_date + timedelta(days=step["day"])
            timeline.append({
                **step,
                "scheduled_date": step_date.isoformat(),
                "status": "pending"
            })
        
        return timeline
    
    async def handle_interaction(self, interaction_data: Dict[str, Any]) -> Dict[str, Any]:
        """Handle lead interaction and respond appropriately"""
        try:
            self.update_workload(1)
            
            lead_id = interaction_data.get('lead_id')
            interaction_type = interaction_data.get('event_type')
            conversation_id = interaction_data.get('conversation_id')
            
            logger.info(f"Handling interaction for lead {lead_id}: {interaction_type}")
            
            # Get current conversation context
            stm = await self.retrieve_short_term_memory(conversation_id)
            
            # Get lead data
            lead_data = await self.mcp_client.get_lead(lead_id)
            
            # Determine response based on interaction type
            response = await self._generate_response(interaction_type, lead_data, stm)
            
            # Update conversation context
            await self._update_conversation_context(conversation_id, interaction_type, response, stm)
            
            # Take engagement action
            action = await self.take_action(
                ActionType.OUTREACH,
                {
                    "lead_id": lead_id,
                    "conversation_id": conversation_id,
                    "handoff_context": {
                        "interaction_type": interaction_type,
                        "response": response,
                        "next_action": response.get("next_action")
                    }
                }
            )
            
            # Track the interaction
            await self.mcp_client.track_event({
                "event_type": "engagement_interaction",
                "event_data": {
                    "lead_id": lead_id,
                    "interaction_type": interaction_type,
                    "response": response,
                    "agent_id": self.agent_id
                }
            })
            
            result = {
                "lead_id": lead_id,
                "interaction_type": interaction_type,
                "response": response,
                "action_taken": action.action_id
            }
            
            self.update_workload(-1)
            return result
            
        except Exception as e:
            logger.error(f"Error handling interaction: {e}")
            self.update_workload(-1)
            raise
    
    async def _generate_response(self, interaction_type: str, lead_data: Dict[str, Any], stm: Optional[ShortTermMemory]) -> Dict[str, Any]:
        """Generate appropriate response based on interaction type"""
        
        lead_score = lead_data.get('score', 50)
        preferred_channel = lead_data.get('preferences', {}).get('channel', 'email')
        
        if interaction_type == "email_open":
            return {
                "action": "send_follow_up",
                "channel": "email",
                "template": "nurture",
                "delay_hours": 24,
                "next_action": "wait_for_response"
            }
        
        elif interaction_type == "email_click":
            return {
                "action": "send_high_value_content",
                "channel": "email",
                "template": "demo_request",
                "delay_hours": 2,
                "next_action": "track_engagement"
            }
        
        elif interaction_type == "demo_request":
            return {
                "action": "schedule_demo",
                "channel": "call",
                "template": "demo_request",
                "delay_hours": 1,
                "next_action": "demo_scheduling"
            }
        
        elif interaction_type == "pricing_request":
            return {
                "action": "send_pricing_proposal",
                "channel": preferred_channel,
                "template": "follow_up",
                "delay_hours": 4,
                "next_action": "proposal_follow_up"
            }
        
        elif interaction_type == "negative_reply":
            return {
                "action": "apologize_and_offer_help",
                "channel": preferred_channel,
                "template": "follow_up",
                "delay_hours": 24,
                "next_action": "re_engagement"
            }
        
        elif interaction_type == "unsubscribe":
            return {
                "action": "respect_unsubscribe",
                "channel": "email",
                "template": "welcome",
                "delay_hours": 0,
                "next_action": "remove_from_campaign"
            }
        
        else:
            # Default response
            return {
                "action": "send_general_follow_up",
                "channel": preferred_channel,
                "template": "follow_up",
                "delay_hours": 48,
                "next_action": "continue_engagement"
            }
    
    async def _update_conversation_context(self, conversation_id: str, interaction_type: str, response: Dict[str, Any], stm: Optional[ShortTermMemory]):
        """Update conversation context in short-term memory"""
        
        if stm:
            # Update existing memory
            stm.last_utterance_summary = f"Interaction: {interaction_type}, Response: {response['action']}"
            stm.slots_json["last_interaction"] = interaction_type
            stm.slots_json["last_response"] = response
            stm.slots_json["next_action"] = response.get("next_action")
            
            await memory_system.store_short_term_memory(stm)
        else:
            # Create new memory
            await self.store_short_term_memory(
                conversation_id,
                {
                    "lead_id": response.get("lead_id", ""),
                    "last_utterance": f"Interaction: {interaction_type}, Response: {response['action']}",
                    "active_intent": "engagement_response",
                    "slots": {
                        "last_interaction": interaction_type,
                        "last_response": response,
                        "next_action": response.get("next_action")
                    }
                }
            )
    
    async def send_outreach_message(self, lead_id: str, template_name: str, personalization: Dict[str, Any]) -> Dict[str, Any]:
        """Send outreach message using template"""
        try:
            template = self.email_templates.get(template_name, self.email_templates["welcome"])
            
            # Personalize template
            subject = template["subject"].format(**personalization)
            body = template["body"].format(**personalization)
            
            # In a real implementation, this would send via email service
            message_data = {
                "lead_id": lead_id,
                "subject": subject,
                "body": body,
                "template": template_name,
                "channel": "email",
                "personalization": personalization
            }
            
            # Track message sent
            await self.mcp_client.track_event({
                "event_type": "outreach_message_sent",
                "event_data": message_data
            })
            
            return {
                "message_sent": True,
                "template": template_name,
                "personalization": personalization
            }
            
        except Exception as e:
            logger.error(f"Error sending outreach message: {e}")
            return {"message_sent": False, "error": str(e)}
    
    async def handle_escalation(self, lead_id: str, reason: str, context: Dict[str, Any]) -> bool:
        """Handle escalation to manager"""
        try:
            escalation_context = {
                "conversation_id": context.get("conversation_id"),
                "lead_id": lead_id,
                "handoff_context": {
                    "escalation_reason": reason,
                    "context": context,
                    "agent_notes": context.get("agent_notes", "")
                }
            }
            
            if reason == "complaint":
                escalation_reason = HandoffReason.COMPLAINT
            elif reason == "high_value":
                escalation_reason = HandoffReason.HIGH_VALUE
            elif reason == "legal":
                escalation_reason = HandoffReason.LEGAL
            else:
                escalation_reason = HandoffReason.COMPLEX_REQUEST
            
            success = await self.escalate_issue(escalation_reason, escalation_context)
            
            if success:
                logger.info(f"Successfully escalated lead {lead_id} for reason: {reason}")
            
            return success
            
        except Exception as e:
            logger.error(f"Error handling escalation: {e}")
            return False
    
    async def consolidate_conversation(self, lead_id: str, conversation_id: str) -> bool:
        """Consolidate conversation memory into long-term memory"""
        try:
            # Consolidate memory
            success = await self.consolidate_memory(lead_id, conversation_id)
            
            if success:
                # Take consolidation action
                await self.take_action(
                    ActionType.CONSOLIDATE_MEMORY,
                    {
                        "lead_id": lead_id,
                        "conversation_id": conversation_id,
                        "handoff_context": {
                            "consolidation_success": True
                        }
                    }
                )
                
                logger.info(f"Successfully consolidated conversation {conversation_id} for lead {lead_id}")
            
            return success
            
        except Exception as e:
            logger.error(f"Error consolidating conversation: {e}")
            return False
    
    async def get_engagement_analytics(self) -> Dict[str, Any]:
        """Get engagement analytics"""
        metrics = await self.get_performance_metrics()
        
        return {
            **metrics,
            "email_templates": list(self.email_templates.keys()),
            "conversation_flows": list(self.conversation_flows.keys()),
            "channels": self.channels
        }
