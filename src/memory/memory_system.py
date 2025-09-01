import asyncio
import json
import uuid
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Tuple
import networkx as nx
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
import numpy as np

logger = logging.getLogger(__name__)

from ..models import (
    ShortTermMemory, LongTermMemory, EpisodicMemory, 
    KnowledgeGraphTriple, Lead, Interaction
)
from ..config import settings

class MemorySystem:
    """AI Memory System with short-term, long-term, and episodic memory"""
    
    def __init__(self):
        self.redis = None
        self.knowledge_graph = nx.DiGraph()
        self.vectorizer = TfidfVectorizer(max_features=1000, stop_words='english')
        self.memory_vectors = {}
        self._in_memory_storage = {}  # Fallback storage when Redis is unavailable
        
    async def initialize(self):
        """Initialize memory system and load knowledge graph"""
        logger.info("Initializing memory system with in-memory storage")
        self.redis = None  # Use in-memory storage for demo
        await self._load_knowledge_graph()
        
    async def _load_knowledge_graph(self):
        """Load knowledge graph from database/storage"""
        # In a real implementation, this would load from the semantic_kg_triples.csv
        # For now, we'll create a sample knowledge graph
        sample_triples = [
            ("FeatureY", "preferred_channel", "Lead", 0.598),
            ("ROI", "preferred_channel", "Lead", 0.104),
            ("ProductA", "located_in", "Security", 0.232),
            ("Social", "requires", "ProductB", 0.364),
            ("CaseStudy2", "related_to", "FeatureY", 0.643),
            ("Onboarding", "located_in", "Integration", 0.661),
            ("Security", "requires", "Campaign", 0.132),
            ("ProductA", "targets", "Enterprise", 0.681),
            ("SMS", "located_in", "Lead", 0.544),
            ("Onboarding", "targets", "SMB", 0.881),
        ]
        
        for subject, predicate, obj, weight in sample_triples:
            self.knowledge_graph.add_edge(
                subject, obj, 
                predicate=predicate, 
                weight=weight
            )
    
    # Short-term Memory Operations
    async def store_short_term_memory(self, memory: ShortTermMemory) -> bool:
        """Store short-term memory with TTL"""
        try:
            key = f"stm:{memory.conversation_id}"
            memory_data = memory.dict()
            memory_data['expires_at'] = memory.expires_at.isoformat()
            
            if self.redis is None:
                # Use in-memory storage as fallback
                self._in_memory_storage[key] = {
                    'data': json.dumps(memory_data),
                    'expires_at': memory.expires_at
                }
                return True
            
            await self.redis.setex(
                key,
                settings.SHORT_TERM_TTL,
                json.dumps(memory_data)
            )
            return True
        except Exception as e:
            print(f"Error storing short-term memory: {e}")
            return False
    
    async def retrieve_short_term_memory(self, conversation_id: str) -> Optional[ShortTermMemory]:
        """Retrieve short-term memory for a conversation"""
        try:
            key = f"stm:{conversation_id}"
            
            if self.redis is None:
                # Use in-memory storage as fallback
                if key in self._in_memory_storage:
                    stored_data = self._in_memory_storage[key]
                    # Check if expired
                    if stored_data['expires_at'] < datetime.now():
                        del self._in_memory_storage[key]
                        return None
                    memory_dict = json.loads(stored_data['data'])
                    memory_dict['expires_at'] = datetime.fromisoformat(memory_dict['expires_at'])
                    return ShortTermMemory(**memory_dict)
                return None
            
            data = await self.redis.get(key)
            if data:
                memory_dict = json.loads(data)
                memory_dict['expires_at'] = datetime.fromisoformat(memory_dict['expires_at'])
                return ShortTermMemory(**memory_dict)
            return None
        except Exception as e:
            print(f"Error retrieving short-term memory: {e}")
            return None
    
    async def update_short_term_memory(self, conversation_id: str, updates: Dict[str, Any]) -> bool:
        """Update existing short-term memory"""
        try:
            existing = await self.retrieve_short_term_memory(conversation_id)
            if existing:
                for key, value in updates.items():
                    if hasattr(existing, key):
                        setattr(existing, key, value)
                return await self.store_short_term_memory(existing)
            return False
        except Exception as e:
            print(f"Error updating short-term memory: {e}")
            return False
    
    # Long-term Memory Operations
    async def store_long_term_memory(self, memory: LongTermMemory) -> bool:
        """Store long-term memory"""
        try:
            key = f"ltm:{memory.lead_id}"
            memory_data = memory.dict()
            memory_data['last_updated_at'] = memory.last_updated_at.isoformat()
            
            await self.redis.setex(
                key,
                settings.LONG_TERM_TTL,
                json.dumps(memory_data)
            )
            return True
        except Exception as e:
            print(f"Error storing long-term memory: {e}")
            return False
    
    async def retrieve_long_term_memory(self, lead_id: str) -> Optional[LongTermMemory]:
        """Retrieve long-term memory for a lead"""
        try:
            key = f"ltm:{lead_id}"
            data = await self.redis.get(key)
            if data:
                memory_dict = json.loads(data)
                memory_dict['last_updated_at'] = datetime.fromisoformat(memory_dict['last_updated_at'])
                return LongTermMemory(**memory_dict)
            return None
        except Exception as e:
            print(f"Error retrieving long-term memory: {e}")
            return None
    
    async def update_long_term_memory(self, lead_id: str, updates: Dict[str, Any]) -> bool:
        """Update existing long-term memory"""
        try:
            existing = await self.retrieve_long_term_memory(lead_id)
            if existing:
                for key, value in updates.items():
                    if hasattr(existing, key):
                        setattr(existing, key, value)
                existing.last_updated_at = datetime.now()
                return await self.store_long_term_memory(existing)
            return False
        except Exception as e:
            print(f"Error updating long-term memory: {e}")
            return False
    
    # Episodic Memory Operations
    async def store_episodic_memory(self, memory: EpisodicMemory) -> bool:
        """Store episodic memory"""
        try:
            key = f"em:{memory.episode_id}"
            memory_data = memory.dict()
            
            await self.redis.setex(
                key,
                settings.EPISODIC_TTL,
                json.dumps(memory_data)
            )
            return True
        except Exception as e:
            print(f"Error storing episodic memory: {e}")
            return False
    
    async def retrieve_episodic_memory(self, episode_id: str) -> Optional[EpisodicMemory]:
        """Retrieve episodic memory"""
        try:
            key = f"em:{episode_id}"
            data = await self.redis.get(key)
            if data:
                memory_dict = json.loads(data)
                return EpisodicMemory(**memory_dict)
            return None
        except Exception as e:
            print(f"Error retrieving episodic memory: {e}")
            return None
    
    async def search_episodic_memory(self, scenario: str, min_score: float = 0.7) -> List[EpisodicMemory]:
        """Search episodic memory by scenario similarity"""
        try:
            # Get all episodic memory keys
            pattern = "em:*"
            keys = await self.redis.keys(pattern)
            
            relevant_episodes = []
            for key in keys:
                data = await self.redis.get(key)
                if data:
                    memory_dict = json.loads(data)
                    episode = EpisodicMemory(**memory_dict)
                    
                    # Calculate similarity score
                    similarity = self._calculate_text_similarity(scenario, episode.scenario)
                    if similarity >= min_score:
                        relevant_episodes.append(episode)
            
            # Sort by outcome score and similarity
            relevant_episodes.sort(key=lambda x: (x.outcome_score, similarity), reverse=True)
            return relevant_episodes[:10]  # Return top 10
        except Exception as e:
            print(f"Error searching episodic memory: {e}")
            return []
    
    # Knowledge Graph Operations
    def add_knowledge_triple(self, triple: KnowledgeGraphTriple):
        """Add a triple to the knowledge graph"""
        self.knowledge_graph.add_edge(
            triple.subject, triple.object,
            predicate=triple.predicate,
            weight=triple.weight
        )
    
    def query_knowledge_graph(self, subject: str, predicate: str = None) -> List[Tuple[str, str, float]]:
        """Query the knowledge graph"""
        results = []
        if subject in self.knowledge_graph:
            for neighbor in self.knowledge_graph.neighbors(subject):
                edge_data = self.knowledge_graph.get_edge_data(subject, neighbor)
                if predicate is None or edge_data.get('predicate') == predicate:
                    results.append((subject, neighbor, edge_data.get('weight', 0.0)))
        return results
    
    def find_related_concepts(self, concept: str, max_depth: int = 2) -> List[str]:
        """Find related concepts in the knowledge graph"""
        related = set()
        if concept in self.knowledge_graph:
            # BFS to find related concepts
            queue = [(concept, 0)]
            visited = {concept}
            
            while queue:
                current, depth = queue.pop(0)
                if depth > max_depth:
                    continue
                    
                for neighbor in self.knowledge_graph.neighbors(current):
                    if neighbor not in visited:
                        visited.add(neighbor)
                        related.add(neighbor)
                        queue.append((neighbor, depth + 1))
                        
                # Also check incoming edges
                for predecessor in self.knowledge_graph.predecessors(current):
                    if predecessor not in visited:
                        visited.add(predecessor)
                        related.add(predecessor)
                        queue.append((predecessor, depth + 1))
        
        return list(related)
    
    # Memory Consolidation
    async def consolidate_memory(self, lead_id: str, conversation_id: str) -> bool:
        """Consolidate short-term memory into long-term memory"""
        try:
            # Get short-term memory
            stm = await self.retrieve_short_term_memory(conversation_id)
            if not stm:
                return False
            
            # Get or create long-term memory
            ltm = await self.retrieve_long_term_memory(lead_id)
            if not ltm:
                # Create new long-term memory from lead data
                # In a real implementation, you'd fetch lead data from database
                ltm = LongTermMemory(
                    lead_id=lead_id,
                    region="Unknown",
                    industry="Unknown",
                    rfm_score=0.5,
                    preferences_json={},
                    last_updated_at=datetime.now()
                )
            
            # Update long-term memory with insights from short-term memory
            if 'preferences' not in ltm.preferences_json:
                ltm.preferences_json['preferences'] = {}
            
            # Extract preferences from conversation
            if stm.active_intent:
                ltm.preferences_json['preferences']['last_intent'] = stm.active_intent
            
            if stm.slots_json:
                ltm.preferences_json['preferences']['extracted_info'] = stm.slots_json
            
            # Update RFM score based on engagement
            if stm.last_utterance_summary:
                engagement_score = self._calculate_engagement_score(stm.last_utterance_summary)
                ltm.rfm_score = min(1.0, ltm.rfm_score + engagement_score * 0.1)
            
            ltm.last_updated_at = datetime.now()
            
            # Store updated long-term memory
            success = await self.store_long_term_memory(ltm)
            
            # Create episodic memory if conversation was successful
            if success and self._was_conversation_successful(stm):
                episode = EpisodicMemory(
                    episode_id=str(uuid.uuid4()),
                    scenario=f"Successful {stm.active_intent} conversation",
                    action_sequence_json=[
                        {"action": "conversation", "details": stm.last_utterance_summary},
                        {"action": "intent_detected", "details": stm.active_intent},
                        {"action": "slots_filled", "details": stm.slots_json}
                    ],
                    outcome_score=0.8,  # High score for successful conversation
                    notes=f"Successful conversation with lead {lead_id}"
                )
                await self.store_episodic_memory(episode)
            
            return success
        except Exception as e:
            print(f"Error consolidating memory: {e}")
            return False
    
    # Utility Methods
    def _calculate_text_similarity(self, text1: str, text2: str) -> float:
        """Calculate text similarity using TF-IDF and cosine similarity"""
        try:
            if not text1 or not text2:
                return 0.0
            
            # Simple word overlap for now
            words1 = set(text1.lower().split())
            words2 = set(text2.lower().split())
            
            if not words1 or not words2:
                return 0.0
            
            intersection = words1.intersection(words2)
            union = words1.union(words2)
            
            return len(intersection) / len(union) if union else 0.0
        except Exception:
            return 0.0
    
    def _calculate_engagement_score(self, utterance: str) -> float:
        """Calculate engagement score from utterance"""
        positive_indicators = [
            "interested", "yes", "sure", "okay", "good", "great", "demo", "pricing",
            "schedule", "book", "meeting", "call", "contact", "more", "information"
        ]
        
        negative_indicators = [
            "no", "not interested", "unsubscribe", "stop", "remove", "delete",
            "busy", "later", "maybe", "don't", "can't"
        ]
        
        utterance_lower = utterance.lower()
        
        positive_score = sum(1 for indicator in positive_indicators if indicator in utterance_lower)
        negative_score = sum(1 for indicator in negative_indicators if indicator in utterance_lower)
        
        total_score = positive_score - negative_score
        return max(0.0, min(1.0, (total_score + 5) / 10))  # Normalize to 0-1
    
    def _was_conversation_successful(self, stm: ShortTermMemory) -> bool:
        """Determine if conversation was successful"""
        successful_intents = ["book_demo", "download_asset", "request_callback", "negotiate"]
        return stm.active_intent in successful_intents
    
    # Memory Analytics
    async def get_memory_analytics(self, lead_id: str) -> Dict[str, Any]:
        """Get analytics about memory usage for a lead"""
        try:
            ltm = await self.retrieve_long_term_memory(lead_id)
            
            analytics = {
                "lead_id": lead_id,
                "has_long_term_memory": ltm is not None,
                "rfm_score": ltm.rfm_score if ltm else 0.0,
                "last_updated": ltm.last_updated_at.isoformat() if ltm else None,
                "preferences_count": len(ltm.preferences_json) if ltm else 0,
                "related_concepts": self.find_related_concepts(lead_id) if ltm else []
            }
            
            return analytics
        except Exception as e:
            print(f"Error getting memory analytics: {e}")
            return {"lead_id": lead_id, "error": str(e)}
    
    async def cleanup_expired_memory(self):
        """Clean up expired memory entries"""
        try:
            # Redis automatically handles TTL, but we can add custom cleanup logic here
            # For example, archiving old episodic memories
            pass
        except Exception as e:
            print(f"Error cleaning up expired memory: {e}")
    
    async def close(self):
        """Close Redis connection"""
        if self.redis:
            await self.redis.close()

# Global memory system instance
memory_system = MemorySystem()
