#!/usr/bin/env python3
"""
Marketing Multi-Agent System Demo
Demonstrates the three-agent system (Lead Triage, Engagement, Campaign Optimizer)
with AI memory system and MCP communication.
"""

import asyncio
import logging
import json
from datetime import datetime, timedelta
from typing import Dict, List, Any
import random

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from src.agents import orchestrator
from src.memory import memory_system
from src.mcp import mcp_server
from src.config import settings

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class MarketingSystemDemo:
    """Demo class for the marketing multi-agent system"""
    
    def __init__(self):
        self.demo_leads = []
        self.demo_interactions = []
        self.demo_campaigns = []
        
    async def initialize_system(self):
        """Initialize the entire system"""
        logger.info("🚀 Initializing Marketing Multi-Agent System...")
        
        # Initialize memory system
        await memory_system.initialize()
        logger.info("✅ Memory system initialized")
        
        # Initialize MCP server
        await mcp_server.initialize()
        logger.info("✅ MCP server initialized")
        
        # Initialize agent orchestrator
        await orchestrator.initialize()
        logger.info("✅ Agent orchestrator initialized")
        
        logger.info("🎉 System initialization complete!")
    
    def generate_demo_data(self):
        """Generate sample data for the demo"""
        logger.info("📊 Generating demo data...")
        
        # Generate sample leads
        self.demo_leads = [
            {
                "lead_id": "LEAD-001",
                "created_at": datetime.now(),
                "source": "website_form",
                "campaign_id": "CAMP-001",
                "triage_category": "Campaign Qualified",
                "lead_status": "New",
                "lead_score": 85,
                "company_size": "Enterprise",
                "industry": "Technology",
                "persona": "Decision Maker",
                "region": "North America",
                "preferred_channel": "email",
                "gdpr_consent": True,
                "email": "john.doe@techcorp.com",
                "phone": "+1-555-0123",
                "conversation_id": "CONV-001"
            },
            {
                "lead_id": "LEAD-002",
                "created_at": datetime.now(),
                "source": "social_media",
                "campaign_id": "CAMP-002",
                "triage_category": "Cold Lead",
                "lead_status": "New",
                "lead_score": 45,
                "company_size": "SMB",
                "industry": "Healthcare",
                "persona": "Influencer",
                "region": "Europe",
                "preferred_channel": "social",
                "gdpr_consent": True,
                "email": "sarah.smith@healthcare.com",
                "phone": "+44-20-1234-5678",
                "conversation_id": "CONV-002"
            },
            {
                "lead_id": "LEAD-003",
                "created_at": datetime.now(),
                "source": "email_campaign",
                "campaign_id": "CAMP-001",
                "triage_category": "General Inquiry",
                "lead_status": "New",
                "lead_score": 65,
                "company_size": "Mid-Market",
                "industry": "Finance",
                "persona": "End User",
                "region": "Asia Pacific",
                "preferred_channel": "phone",
                "gdpr_consent": True,
                "email": "mike.chen@finance.com",
                "phone": "+65-6789-0123",
                "conversation_id": "CONV-003"
            }
        ]
        
        # Generate sample interactions
        self.demo_interactions = [
            {
                "interaction_id": "INT-001",
                "lead_id": "LEAD-001",
                "conversation_id": "CONV-001",
                "interaction_type": "email_open",
                "channel": "email",
                "timestamp": datetime.now(),
                "content": "Welcome email opened",
                "metadata": {"email_subject": "Welcome to Our Platform", "open_time": "2 minutes"}
            },
            {
                "interaction_id": "INT-002",
                "lead_id": "LEAD-001",
                "conversation_id": "CONV-001",
                "interaction_type": "demo_request",
                "channel": "website",
                "timestamp": datetime.now() + timedelta(minutes=5),
                "content": "Requested product demo",
                "metadata": {"page": "/demo-request", "time_on_page": "3 minutes"}
            },
            {
                "interaction_id": "INT-003",
                "lead_id": "LEAD-002",
                "conversation_id": "CONV-002",
                "interaction_type": "social_engagement",
                "channel": "social",
                "timestamp": datetime.now() + timedelta(minutes=10),
                "content": "Liked our social media post",
                "metadata": {"platform": "LinkedIn", "post_type": "case_study"}
            }
        ]
        
        # Generate sample campaigns
        self.demo_campaigns = [
            {
                "campaign_id": "CAMP-001",
                "name": "Q4 Enterprise Outreach",
                "status": "active",
                "budget": 50000,
                "spent": 25000,
                "impressions": 100000,
                "clicks": 5000,
                "conversions": 250,
                "roas": 2.5
            },
            {
                "campaign_id": "CAMP-002",
                "name": "SMB Awareness Campaign",
                "status": "active",
                "budget": 25000,
                "spent": 15000,
                "impressions": 75000,
                "clicks": 3000,
                "conversions": 150,
                "roas": 1.8
            }
        ]
        
        logger.info(f"✅ Generated {len(self.demo_leads)} leads, {len(self.demo_interactions)} interactions, {len(self.demo_campaigns)} campaigns")
    
    async def demo_lead_processing(self):
        """Demonstrate lead processing through the agent pipeline"""
        logger.info("\n🎯 Demo: Lead Processing Pipeline")
        logger.info("=" * 50)
        
        for i, lead in enumerate(self.demo_leads, 1):
            logger.info(f"\n📋 Processing Lead {i}: {lead['lead_id']}")
            logger.info(f"   Company: {lead['company_size']} in {lead['industry']}")
            logger.info(f"   Initial Score: {lead['lead_score']}")
            
            try:
                # Process lead through orchestrator
                result = await orchestrator.process_new_lead(lead)
                
                logger.info(f"   ✅ Processing Result:")
                logger.info(f"      Status: {result.get('status')}")
                
                if 'triage_result' in result:
                    triage = result['triage_result']
                    logger.info(f"      Triage Category: {triage.get('triage_category')}")
                    logger.info(f"      Final Score: {triage.get('lead_score')}")
                    logger.info(f"      Status: {triage.get('lead_status')}")
                
                if 'next_action' in result:
                    action = result['next_action']
                    logger.info(f"      Next Action: {action.get('action')}")
                    if action.get('target_agent_type'):
                        logger.info(f"      Target Agent: {action.get('target_agent_type')}")
                
                # Simulate interaction if lead was handed off to engagement
                if result.get('status') == 'handoff_completed' and result.get('to_agent') == 'Engagement':
                    await self.demo_interaction_handling(lead['lead_id'], lead['conversation_id'])
                
            except Exception as e:
                logger.error(f"   ❌ Error processing lead: {e}")
    
    async def demo_interaction_handling(self, lead_id: str, conversation_id: str):
        """Demonstrate interaction handling"""
        logger.info(f"\n💬 Demo: Interaction Handling for {lead_id}")
        
        # Find interactions for this lead
        lead_interactions = [i for i in self.demo_interactions if i['lead_id'] == lead_id]
        
        for interaction in lead_interactions:
            logger.info(f"   📨 Processing {interaction['interaction_type']} via {interaction['channel']}")
            
            try:
                result = await orchestrator.handle_interaction(interaction)
                
                logger.info(f"   ✅ Interaction Result:")
                logger.info(f"      Response Type: {result.get('response_type')}")
                logger.info(f"      Handoff Needed: {result.get('handoff_needed', False)}")
                
                if 'response_content' in result:
                    logger.info(f"      Response: {result['response_content'][:100]}...")
                
            except Exception as e:
                logger.error(f"   ❌ Error handling interaction: {e}")
    
    async def demo_campaign_optimization(self):
        """Demonstrate campaign optimization"""
        logger.info("\n📈 Demo: Campaign Optimization")
        logger.info("=" * 50)
        
        for campaign in self.demo_campaigns:
            logger.info(f"\n🎯 Optimizing Campaign: {campaign['name']} ({campaign['campaign_id']})")
            logger.info(f"   Current ROAS: {campaign['roas']}")
            logger.info(f"   Budget Spent: ${campaign['spent']:,} / ${campaign['budget']:,}")
            
            try:
                # Optimize campaign
                result = await orchestrator.optimize_campaign(campaign['campaign_id'], "general")
                
                logger.info(f"   ✅ Optimization Result:")
                logger.info(f"      Optimizer Agent: {result.get('optimizer_agent')}")
                
                if 'result' in result:
                    opt_result = result['result']
                    logger.info(f"      Recommendations: {len(opt_result.get('recommendations', []))}")
                    logger.info(f"      Expected ROAS Improvement: {opt_result.get('expected_roas_improvement', 0):.2f}")
                    
                    # Show top recommendations
                    recommendations = opt_result.get('recommendations', [])
                    for i, rec in enumerate(recommendations[:3], 1):
                        logger.info(f"         {i}. {rec.get('type')}: {rec.get('description', '')[:50]}...")
                
                # Create A/B test
                ab_result = await orchestrator.create_ab_test(campaign['campaign_id'], "creative_test")
                logger.info(f"   🧪 A/B Test Created: {ab_result.get('result', {}).get('test_id', 'N/A')}")
                
            except Exception as e:
                logger.error(f"   ❌ Error optimizing campaign: {e}")
    
    async def demo_memory_system(self):
        """Demonstrate the AI memory system"""
        logger.info("\n🧠 Demo: AI Memory System")
        logger.info("=" * 50)
        
        # Store some short-term memories
        logger.info("\n📝 Storing Short-term Memories...")
        for lead in self.demo_leads[:2]:
            from models import ShortTermMemory
            
            memory_data = ShortTermMemory(
                conversation_id=lead['conversation_id'],
                lead_id=lead['lead_id'],
                last_utterance_summary=f"Lead {lead['lead_id']} from {lead['industry']} industry",
                active_intent="information_gathering",
                slots_json={
                    "company_size": lead['company_size'],
                    "industry": lead['industry'],
                    "preferred_channel": lead['preferred_channel']
                },
                expires_at=datetime.now() + timedelta(hours=1)
            )
            
            success = await memory_system.store_short_term_memory(memory_data)
            logger.info(f"   ✅ Stored STM for {lead['lead_id']}: {success}")
        
        # Retrieve and search memories
        logger.info("\n🔍 Retrieving and Searching Memories...")
        for lead in self.demo_leads[:2]:
            stm = await memory_system.retrieve_short_term_memory(lead['conversation_id'])
            if stm:
                logger.info(f"   📖 Retrieved STM for {lead['lead_id']}: {stm.last_utterance_summary}")
        
        # Add knowledge graph triples
        logger.info("\n🕸️ Adding Knowledge Graph Triples...")
        triples = [
            ("Enterprise", "prefers", "email_channel"),
            ("Technology", "industry", "high_value"),
            ("Healthcare", "requires", "compliance"),
            ("Finance", "needs", "security_features")
        ]
        
        for subject, predicate, obj in triples:
            from models import KnowledgeGraphTriple
            triple = KnowledgeGraphTriple(
                subject=subject,
                predicate=predicate,
                object=obj,
                weight=0.5,
                source="demo"
            )
            memory_system.add_knowledge_triple(triple)
            logger.info(f"   ✅ Added triple: {subject} {predicate} {obj}")
        
        # Query knowledge graph
        logger.info("\n🔎 Querying Knowledge Graph...")
        related = memory_system.find_related_concepts("Enterprise")
        logger.info(f"   🔗 Concepts related to 'Enterprise': {related}")
    
    async def demo_system_analytics(self):
        """Demonstrate system analytics"""
        logger.info("\n📊 Demo: System Analytics")
        logger.info("=" * 50)
        
        try:
            analytics = await orchestrator.get_system_analytics()
            
            logger.info(f"\n🏢 Agent Distribution:")
            total_agents = analytics['total_agents']
            logger.info(f"   Lead Triage: {total_agents['lead_triage']}")
            logger.info(f"   Engagement: {total_agents['engagement']}")
            logger.info(f"   Optimizer: {total_agents['optimizer']}")
            
            logger.info(f"\n📈 Agent Performance:")
            performance = analytics['agent_performance']
            for agent_type, metrics in performance.items():
                logger.info(f"   {agent_type}:")
                logger.info(f"     Actions: {metrics['total_actions']}")
                logger.info(f"     Handoffs: {metrics['total_handoffs']}")
                logger.info(f"     Escalations: {metrics['total_escalations']}")
                logger.info(f"     Avg Workload: {metrics['average_workload']:.1f}")
            
            logger.info(f"\n💚 System Health:")
            health = analytics['system_health']
            available = health['available_agents']
            logger.info(f"   Available Lead Triage: {available['lead_triage']}")
            logger.info(f"   Available Engagement: {available['engagement']}")
            logger.info(f"   Available Optimizer: {available['optimizer']}")
            logger.info(f"   Work Queue Size: {health['work_queue_size']}")
            
        except Exception as e:
            logger.error(f"❌ Error getting analytics: {e}")
    
    async def run_full_demo(self):
        """Run the complete demo"""
        logger.info("🎬 Starting Marketing Multi-Agent System Demo")
        logger.info("=" * 60)
        
        try:
            # Initialize system
            await self.initialize_system()
            
            # Generate demo data
            self.generate_demo_data()
            
            # Run demos
            await self.demo_lead_processing()
            await self.demo_campaign_optimization()
            await self.demo_memory_system()
            await self.demo_system_analytics()
            
            logger.info("\n🎉 Demo completed successfully!")
            logger.info("=" * 60)
            
        except Exception as e:
            logger.error(f"❌ Demo failed: {e}")
            raise
        finally:
            # Cleanup
            await orchestrator.close()
            logger.info("🧹 System cleanup completed")

async def main():
    """Main demo function"""
    demo = MarketingSystemDemo()
    await demo.run_full_demo()

if __name__ == "__main__":
    asyncio.run(main())
