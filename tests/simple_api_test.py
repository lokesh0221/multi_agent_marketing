#!/usr/bin/env python3
"""
Simple API Test for Marketing Multi-Agent System
Tests basic API functionality
"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

import requests
import json
import time

def test_api():
    """Test the API endpoints"""
    base_url = "http://localhost:8000"
    
    print("🚀 Testing Marketing Multi-Agent System API")
    print("=" * 50)
    
    try:
        # 1. Test root endpoint
        print("\n1️⃣ Testing root endpoint...")
        response = requests.get(f"{base_url}/")
        print(f"   Status: {response.status_code}")
        print(f"   Response: {response.json()}")
        
        # 2. Test health endpoint
        print("\n2️⃣ Testing health endpoint...")
        response = requests.get(f"{base_url}/health")
        print(f"   Status: {response.status_code}")
        print(f"   Response: {response.json()}")
        
        # 3. Test agent status
        print("\n3️⃣ Testing agent status...")
        response = requests.get(f"{base_url}/agents/status")
        print(f"   Status: {response.status_code}")
        print(f"   Response: {response.json()}")
        
        # 4. Test lead processing
        print("\n4️⃣ Testing lead processing...")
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
        response = requests.post(f"{base_url}/leads/process", json=lead_data)
        print(f"   Status: {response.status_code}")
        print(f"   Response: {response.json()}")
        
        # 5. Test memory storage
        print("\n5️⃣ Testing memory storage...")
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
        print("\n6️⃣ Testing memory retrieval...")
        response = requests.get(f"{base_url}/memory/short-term/CONV-TEST-001")
        print(f"   Status: {response.status_code}")
        print(f"   Response: {response.json()}")
        
        # 7. Test knowledge graph
        print("\n7️⃣ Testing knowledge graph...")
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
        
        # 8. Test campaign optimization
        print("\n8️⃣ Testing campaign optimization...")
        campaign_data = {
            "campaign_id": "TEST-CAMP-001",
            "name": "Test Campaign",
            "budget": 10000.0,
            "target_audience": {"industry": "Technology", "size": "Enterprise"},
            "optimization_type": "general"
        }
        response = requests.post(f"{base_url}/campaigns/optimize", json=campaign_data)
        print(f"   Status: {response.status_code}")
        print(f"   Response: {response.json()}")
        
        print("\n✅ All API tests completed successfully!")
        print("=" * 50)
        
    except requests.exceptions.ConnectionError:
        print("❌ Could not connect to the API server. Make sure it's running on port 8000.")
    except Exception as e:
        print(f"❌ Error during testing: {e}")

if __name__ == "__main__":
    # Wait a bit for the server to start
    print("Waiting for server to start...")
    time.sleep(3)
    test_api()
