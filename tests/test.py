#!/usr/bin/env python3
"""
Quick API Test for Marketing Multi-Agent System
"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

import requests
import json

def test_api():
    """Test the API endpoints"""
    base_url = "http://localhost:8000"
    
    print("🚀 Testing Marketing Multi-Agent System API")
    print("=" * 60)
    
    try:
        # 1. Test root endpoint
        print("\n1️⃣ Root Endpoint:")
        response = requests.get(f"{base_url}/")
        print(f"   Status: {response.status_code}")
        print(f"   Response: {response.json()}")
        
        # 2. Test health endpoint
        print("\n2️⃣ Health Check:")
        response = requests.get(f"{base_url}/health")
        print(f"   Status: {response.status_code}")
        print(f"   Response: {response.json()}")
        
        # 3. Test agent status
        print("\n3️⃣ Agent Status:")
        response = requests.get(f"{base_url}/agents/status")
        print(f"   Status: {response.status_code}")
        print(f"   Response: {response.json()}")
        
        # 4. Test system analytics
        print("\n4️⃣ System Analytics:")
        response = requests.get(f"{base_url}/analytics/system")
        print(f"   Status: {response.status_code}")
        analytics = response.json()
        print(f"   Success: {analytics['success']}")
        if analytics['success']:
            agents = analytics['analytics']['total_agents']
            total = agents['lead_triage'] + agents['engagement'] + agents['optimizer']
            print(f"   Total Agents: {total}")
            print(f"   Lead Triage: {agents['lead_triage']}")
            print(f"   Engagement: {agents['engagement']}")
            print(f"   Optimizer: {agents['optimizer']}")
        
        # 5. Test memory storage
        print("\n5️⃣ Memory Storage:")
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
        response = requests.post(f"{base_url}/memory/short-term", json=memory_data)
        print(f"   Status: {response.status_code}")
        print(f"   Response: {response.json()}")
        
        # 6. Test memory retrieval
        print("\n6️⃣ Memory Retrieval:")
        response = requests.get(f"{base_url}/memory/short-term/CONV-TEST-001")
        print(f"   Status: {response.status_code}")
        print(f"   Response: {response.json()}")
        
        # 7. Test knowledge graph
        print("\n7️⃣ Knowledge Graph:")
        triple_data = {
            "subject": "Enterprise",
            "predicate": "prefers",
            "object": "email_channel",
            "weight": 0.8,
            "source": "api_test"
        }
        response = requests.post(f"{base_url}/memory/knowledge-graph", json=triple_data)
        print(f"   Status: {response.status_code}")
        print(f"   Response: {response.json()}")
        
        print("\n✅ All API tests completed successfully!")
        print("=" * 60)
        
    except requests.exceptions.ConnectionError:
        print("❌ Could not connect to the API server. Make sure it's running on port 8000.")
    except Exception as e:
        print(f"❌ Error during testing: {e}")

if __name__ == "__main__":
    test_api()