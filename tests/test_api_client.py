#!/usr/bin/env python3
"""
Test Client for Marketing Multi-Agent System API
Demonstrates how to use all the APIs
"""

import asyncio
import aiohttp
import json
from datetime import datetime
from typing import Dict, Any

class MarketingAPIClient:
    """Client for the Marketing Multi-Agent System API"""
    
    def __init__(self, base_url: str = "http://localhost:8000"):
        self.base_url = base_url
        self.session = None
    
    async def __aenter__(self):
        self.session = aiohttp.ClientSession()
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        if self.session:
            await self.session.close()
    
    async def _make_request(self, method: str, endpoint: str, data: Dict[str, Any] = None) -> Dict[str, Any]:
        """Make HTTP request to the API"""
        url = f"{self.base_url}{endpoint}"
        
        if method.upper() == "GET":
            async with self.session.get(url) as response:
                return await response.json()
        elif method.upper() == "POST":
            async with self.session.post(url, json=data) as response:
                return await response.json()
        else:
            raise ValueError(f"Unsupported method: {method}")
    
    async def check_health(self) -> Dict[str, Any]:
        """Check system health"""
        return await self._make_request("GET", "/health")
    
    async def get_system_status(self) -> Dict[str, Any]:
        """Get system status"""
        return await self._make_request("GET", "/status")
    
    async def process_lead(self, lead_data: Dict[str, Any]) -> Dict[str, Any]:
        """Process a new lead"""
        return await self._make_request("POST", "/leads/process", lead_data)
    
    async def handle_interaction(self, lead_id: str, interaction_data: Dict[str, Any]) -> Dict[str, Any]:
        """Handle lead interaction"""
        return await self._make_request("POST", f"/leads/{lead_id}/interactions", interaction_data)
    
    async def optimize_campaign(self, campaign_data: Dict[str, Any]) -> Dict[str, Any]:
        """Optimize a campaign"""
        return await self._make_request("POST", "/campaigns/optimize", campaign_data)
    
    async def create_ab_test(self, campaign_id: str, test_type: str = "creative_test") -> Dict[str, Any]:
        """Create A/B test"""
        return await self._make_request("POST", f"/campaigns/{campaign_id}/ab-test?test_type={test_type}")
    
    async def store_memory(self, memory_data: Dict[str, Any]) -> Dict[str, Any]:
        """Store short-term memory"""
        return await self._make_request("POST", "/memory/short-term", memory_data)
    
    async def get_memory(self, conversation_id: str) -> Dict[str, Any]:
        """Get short-term memory"""
        return await self._make_request("GET", f"/memory/short-term/{conversation_id}")
    
    async def add_knowledge_triple(self, triple_data: Dict[str, Any]) -> Dict[str, Any]:
        """Add knowledge graph triple"""
        return await self._make_request("POST", "/memory/knowledge-graph", triple_data)
    
    async def query_knowledge_graph(self, concept: str, max_depth: int = 2) -> Dict[str, Any]:
        """Query knowledge graph"""
        return await self._make_request("GET", f"/memory/knowledge-graph/{concept}?max_depth={max_depth}")
    
    async def get_analytics(self) -> Dict[str, Any]:
        """Get system analytics"""
        return await self._make_request("GET", "/analytics/system")
    
    async def get_agent_status(self) -> Dict[str, Any]:
        """Get agent status"""
        return await self._make_request("GET", "/agents/status")

async def test_api_endpoints():
    """Test all API endpoints"""
    print("🚀 Testing Marketing Multi-Agent System API")
    print("=" * 60)
    
    async with MarketingAPIClient() as client:
        try:
            # 1. Health Check
            print("\n1️⃣ Health Check")
            health = await client.check_health()
            print(f"   Status: {health['status']}")
            print(f"   Components: {health['components']}")
            
            # 2. System Status
            print("\n2️⃣ System Status")
            status = await client.get_system_status()
            print(f"   Status: {status['status']}")
            print(f"   Agents: {status['agents']}")
            
            # 3. Process Lead
            print("\n3️⃣ Process Lead")
            lead_data = {
                "lead_id": "TEST-LEAD-001",
                "company_size": "Enterprise",
                "industry": "Technology",
                "persona": "Decision Maker",
                "region": "North America",
                "preferred_channel": "email",
                "email": "test@example.com",
                "phone": "+1-555-0123",
                "source": "api_test",
                "campaign_id": "TEST-CAMP-001"
            }
            lead_result = await client.process_lead(lead_data)
            print(f"   Success: {lead_result['success']}")
            print(f"   Lead ID: {lead_result['lead_id']}")
            
            # 4. Handle Interaction
            print("\n4️⃣ Handle Interaction")
            interaction_data = {
                "interaction_type": "email_open",
                "channel": "email",
                "content": "Welcome email opened",
                "metadata": {"email_subject": "Welcome", "open_time": "2 minutes"}
            }
            interaction_result = await client.handle_interaction("TEST-LEAD-001", interaction_data)
            print(f"   Success: {interaction_result['success']}")
            print(f"   Interaction ID: {interaction_result['interaction_id']}")
            
            # 5. Optimize Campaign
            print("\n5️⃣ Optimize Campaign")
            campaign_data = {
                "campaign_id": "TEST-CAMP-001",
                "name": "Test Campaign",
                "budget": 10000.0,
                "target_audience": {"industry": "Technology", "size": "Enterprise"},
                "optimization_type": "general"
            }
            campaign_result = await client.optimize_campaign(campaign_data)
            print(f"   Success: {campaign_result['success']}")
            print(f"   Campaign ID: {campaign_result['campaign_id']}")
            
            # 6. Create A/B Test
            print("\n6️⃣ Create A/B Test")
            ab_test_result = await client.create_ab_test("TEST-CAMP-001", "creative_test")
            print(f"   Success: {ab_test_result['success']}")
            print(f"   Test Type: {ab_test_result['test_type']}")
            
            # 7. Store Memory
            print("\n7️⃣ Store Memory")
            memory_data = {
                "conversation_id": "CONV-TEST-001",
                "lead_id": "TEST-LEAD-001",
                "last_utterance_summary": "Lead interested in product demo",
                "active_intent": "demo_request",
                "slots_json": {
                    "company_size": "Enterprise",
                    "industry": "Technology",
                    "preferred_channel": "email"
                }
            }
            memory_result = await client.store_memory(memory_data)
            print(f"   Success: {memory_result['success']}")
            print(f"   Stored: {memory_result['stored']}")
            
            # 8. Get Memory
            print("\n8️⃣ Get Memory")
            get_memory_result = await client.get_memory("CONV-TEST-001")
            print(f"   Success: {get_memory_result['success']}")
            if get_memory_result['success']:
                print(f"   Intent: {get_memory_result['memory']['active_intent']}")
            
            # 9. Add Knowledge Triple
            print("\n9️⃣ Add Knowledge Triple")
            triple_data = {
                "subject": "Enterprise",
                "predicate": "prefers",
                "object": "email_channel",
                "weight": 0.8,
                "source": "api_test"
            }
            triple_result = await client.add_knowledge_triple(triple_data)
            print(f"   Success: {triple_result['success']}")
            print(f"   Triple: {triple_result['triple']}")
            
            # 10. Query Knowledge Graph
            print("\n🔟 Query Knowledge Graph")
            kg_result = await client.query_knowledge_graph("Enterprise", 2)
            print(f"   Success: {kg_result['success']}")
            print(f"   Related Concepts: {kg_result['related_concepts']}")
            print(f"   Count: {kg_result['count']}")
            
            # 11. Get Analytics
            print("\n1️⃣1️⃣ Get Analytics")
            analytics_result = await client.get_analytics()
            print(f"   Success: {analytics_result['success']}")
            if analytics_result['success']:
                agents = analytics_result['analytics']['total_agents']
                print(f"   Total Agents: {agents['lead_triage'] + agents['engagement'] + agents['optimizer']}")
            
            # 12. Get Agent Status
            print("\n1️⃣2️⃣ Get Agent Status")
            agent_status = await client.get_agent_status()
            print(f"   Success: {agent_status['success']}")
            print(f"   Agent Distribution: {agent_status['agents']}")
            print(f"   Total: {agent_status['total']}")
            
            print("\n✅ All API tests completed successfully!")
            print("=" * 60)
            
        except Exception as e:
            print(f"❌ Error during API testing: {e}")
            raise

async def test_websocket():
    """Test WebSocket connection for real-time updates"""
    print("\n🔌 Testing WebSocket Connection")
    print("=" * 40)
    
    try:
        async with aiohttp.ClientSession() as session:
            async with session.ws_connect("ws://localhost:8001/ws/test-client") as ws:
                print("   ✅ WebSocket connected")
                
                # Wait for a few updates
                for i in range(3):
                    msg = await ws.receive_json()
                    print(f"   📊 Update {i+1}: {msg['type']}")
                    if 'data' in msg and 'total_agents' in msg['data']:
                        agents = msg['data']['total_agents']
                        total = agents['lead_triage'] + agents['engagement'] + agents['optimizer']
                        print(f"      Total Agents: {total}")
                
                print("   ✅ WebSocket test completed")
                
    except Exception as e:
        print(f"   ❌ WebSocket error: {e}")

async def main():
    """Main test function"""
    print("🎬 Marketing Multi-Agent System API Test Suite")
    print("=" * 60)
    
    # Test REST APIs
    await test_api_endpoints()
    
    # Test WebSocket
    await test_websocket()
    
    print("\n🎉 All tests completed!")

if __name__ == "__main__":
    asyncio.run(main())
