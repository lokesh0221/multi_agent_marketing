import asyncio
import logging
from datetime import datetime
from typing import Dict, List, Optional, Any
import numpy as np
from sklearn.ensemble import RandomForestClassifier
from sklearn.preprocessing import LabelEncoder

from .base_agent import BaseAgent
from ..models import AgentType, ActionType, HandoffReason, ShortTermMemory
from ..memory import memory_system

logger = logging.getLogger(__name__)

class LeadTriageAgent(BaseAgent):
    """Lead Triage Agent - Categorizes and scores leads"""
    
    def __init__(self, agent_id: str):
        super().__init__(agent_id, AgentType.LEAD_TRIAGE)
        self.max_workload = 15  # Higher capacity for triage
        
        # ML model for lead scoring
        self.scoring_model = RandomForestClassifier(n_estimators=100, random_state=42)
        self.label_encoders = {}
        self.model_trained = False
        
        # Triage categories
        self.triage_categories = [
            "Campaign Qualified",
            "Cold Lead", 
            "General Inquiry"
        ]
        
        # Lead statuses
        self.lead_statuses = [
            "New",
            "Open", 
            "Qualified",
            "Unqualified",
            "Converted"
        ]
    
    async def initialize(self):
        """Initialize agent and train ML model"""
        await super().initialize()
        await self.train_scoring_model()
        logger.info(f"Lead Triage Agent {self.agent_id} initialized")
    
    async def train_scoring_model(self):
        """Train the lead scoring model with historical data"""
        try:
            # In a real implementation, this would load historical lead data
            # For now, we'll create synthetic training data
            training_data = self._generate_training_data()
            
            # Prepare features
            X = []
            y = []
            
            for lead in training_data:
                features = self._extract_features(lead)
                X.append(features)
                y.append(lead['conversion_outcome'])
            
            # Train model
            self.scoring_model.fit(X, y)
            self.model_trained = True
            
            logger.info("Lead scoring model trained successfully")
            
        except Exception as e:
            logger.error(f"Error training scoring model: {e}")
            self.model_trained = False
    
    def _generate_training_data(self) -> List[Dict[str, Any]]:
        """Generate synthetic training data"""
        training_data = []
        
        # Generate leads with different characteristics
        for i in range(1000):
            lead = {
                'company_size': np.random.choice(['1-10', '11-50', '51-200', '201-1000', '1001-5000', '5000+']),
                'industry': np.random.choice(['SaaS', 'FinTech', 'HealthTech', 'E-commerce', 'Manufacturing', 'Media']),
                'source': np.random.choice(['Website', 'Google Ads', 'LinkedIn', 'Event', 'Referral', 'Outbound']),
                'region': np.random.choice(['US', 'EU', 'APAC', 'LATAM', 'MEA', 'India']),
                'persona': np.random.choice(['Founder', 'CMO', 'Engineer', 'Marketing Manager', 'Sales Lead']),
                'campaign_id': f"CMP{str(i % 30 + 1).zfill(4)}",
                'conversion_outcome': np.random.choice([0, 1], p=[0.7, 0.3])  # 30% conversion rate
            }
            training_data.append(lead)
        
        return training_data
    
    def _extract_features(self, lead: Dict[str, Any]) -> List[float]:
        """Extract features from lead data for ML model"""
        features = []
        
        # Encode categorical features
        categorical_features = ['company_size', 'industry', 'source', 'region', 'persona']
        
        for feature in categorical_features:
            if feature not in self.label_encoders:
                self.label_encoders[feature] = LabelEncoder()
                # Fit on all possible values
                all_values = ['1-10', '11-50', '51-200', '201-1000', '1001-5000', '5000+',
                             'SaaS', 'FinTech', 'HealthTech', 'E-commerce', 'Manufacturing', 'Media',
                             'Website', 'Google Ads', 'LinkedIn', 'Event', 'Referral', 'Outbound',
                             'US', 'EU', 'APAC', 'LATAM', 'MEA', 'India',
                             'Founder', 'CMO', 'Engineer', 'Marketing Manager', 'Sales Lead']
                self.label_encoders[feature].fit(all_values)
            
            try:
                encoded_value = self.label_encoders[feature].transform([lead.get(feature, 'Unknown')])[0]
                features.append(float(encoded_value))
            except:
                features.append(0.0)
        
        # Add numerical features
        features.append(1.0 if lead.get('gdpr_consent') else 0.0)
        
        return features
    
    async def process_lead(self, lead_data: Dict[str, Any]) -> Dict[str, Any]:
        """Process a new lead - categorize and score"""
        try:
            self.update_workload(1)
            
            lead_id = lead_data.get('lead_id')
            logger.info(f"Processing lead {lead_id}")
            
            # Get lead memory if exists
            lead_memory = await self.get_lead_memory(lead_id)
            
            # Categorize lead
            triage_category = await self._categorize_lead(lead_data, lead_memory)
            
            # Score lead
            lead_score = await self._score_lead(lead_data, lead_memory)
            
            # Determine lead status
            lead_status = await self._determine_status(lead_score, triage_category)
            
            # Get recommendations
            recommendations = await self.get_recommendations({
                "lead_id": lead_id,
                "lead_score": lead_score,
                "triage_category": triage_category,
                "lead_status": lead_status
            })
            
            # Take triage action
            action = await self.take_action(
                ActionType.TRIAGE,
                {
                    "lead_id": lead_id,
                    "conversation_id": lead_data.get('conversation_id', ''),
                    "handoff_context": {
                        "triage_category": triage_category,
                        "lead_score": lead_score,
                        "lead_status": lead_status,
                        "recommendations": recommendations
                    }
                }
            )
            
            # Update lead in database
            await self.mcp_client.update_lead(lead_id, {
                "triage_category": triage_category,
                "lead_score": lead_score,
                "lead_status": lead_status,
                "last_updated": datetime.now().isoformat()
            })
            
            # Store short-term memory
            await self.store_short_term_memory(
                lead_data.get('conversation_id', ''),
                {
                    "lead_id": lead_id,
                    "last_utterance": f"Lead triaged as {triage_category} with score {lead_score}",
                    "active_intent": "lead_triage",
                    "slots": {
                        "triage_category": triage_category,
                        "lead_score": lead_score,
                        "lead_status": lead_status
                    }
                }
            )
            
            # Determine next action
            next_action = await self._determine_next_action(lead_score, triage_category, recommendations)
            
            result = {
                "lead_id": lead_id,
                "triage_category": triage_category,
                "lead_score": lead_score,
                "lead_status": lead_status,
                "action_taken": action.action_id,
                "next_action": next_action,
                "recommendations": recommendations
            }
            
            self.update_workload(-1)
            return result
            
        except Exception as e:
            logger.error(f"Error processing lead: {e}")
            self.update_workload(-1)
            raise
    
    async def _categorize_lead(self, lead_data: Dict[str, Any], lead_memory: Optional[Any]) -> str:
        """Categorize lead based on characteristics and memory"""
        
        # Base categorization logic
        source = lead_data.get('source', '')
        industry = lead_data.get('industry', '')
        company_size = lead_data.get('company_size', '')
        
        # Campaign qualified leads
        if source in ['Google Ads', 'LinkedIn'] and lead_data.get('campaign_id'):
            return "Campaign Qualified"
        
        # Cold leads
        if source in ['Website', 'Event'] and company_size in ['1-10', '11-50']:
            return "Cold Lead"
        
        # General inquiries
        if source in ['Referral', 'Outbound']:
            return "General Inquiry"
        
        # Default to cold lead
        return "Cold Lead"
    
    async def _score_lead(self, lead_data: Dict[str, Any], lead_memory: Optional[Any]) -> int:
        """Score lead using ML model and business rules"""
        
        if self.model_trained:
            try:
                # Extract features
                features = self._extract_features(lead_data)
                
                # Get ML prediction
                ml_score = self.scoring_model.predict_proba([features])[0][1]  # Probability of conversion
                ml_score = int(ml_score * 100)
            except Exception as e:
                logger.error(f"Error in ML scoring: {e}")
                ml_score = 50
        else:
            ml_score = 50
        
        # Apply business rules to adjust score
        adjusted_score = ml_score
        
        # Boost score for high-value indicators
        if lead_data.get('company_size') in ['1001-5000', '5000+']:
            adjusted_score += 10
        
        if lead_data.get('industry') in ['FinTech', 'HealthTech']:
            adjusted_score += 5
        
        if lead_data.get('source') in ['Referral', 'Event']:
            adjusted_score += 8
        
        if lead_data.get('gdpr_consent'):
            adjusted_score += 3
        
        # Reduce score for low-value indicators
        if lead_data.get('company_size') == '1-10':
            adjusted_score -= 5
        
        if lead_data.get('source') == 'Website':
            adjusted_score -= 3
        
        # Apply memory-based adjustments
        if lead_memory:
            rfm_score = lead_memory.rfm_score
            adjusted_score += int(rfm_score * 20)  # Add up to 20 points based on RFM
        
        # Ensure score is within bounds
        adjusted_score = max(0, min(100, adjusted_score))
        
        return adjusted_score
    
    async def _determine_status(self, lead_score: int, triage_category: str) -> str:
        """Determine lead status based on score and category"""
        
        if lead_score >= 80:
            return "Qualified"
        elif lead_score >= 60:
            return "Open"
        elif lead_score >= 40:
            return "New"
        else:
            return "Unqualified"
    
    async def _determine_next_action(self, lead_score: int, triage_category: str, recommendations: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Determine the next action for the lead"""
        
        if lead_score >= 70:
            # High-value lead - assign to engagement agent
            return {
                "action": "handoff",
                "target_agent_type": AgentType.ENGAGEMENT,
                "priority": "high",
                "reason": "High-scoring lead ready for engagement"
            }
        
        elif lead_score >= 50:
            # Medium-value lead - nurture
            return {
                "action": "nurture",
                "target_agent_type": AgentType.ENGAGEMENT,
                "priority": "medium",
                "reason": "Medium-scoring lead needs nurturing"
            }
        
        else:
            # Low-value lead - optimize campaign
            return {
                "action": "optimize",
                "target_agent_type": AgentType.OPTIMIZER,
                "priority": "low",
                "reason": "Low-scoring lead - optimize campaign targeting"
            }
    
    async def handle_interaction(self, interaction_data: Dict[str, Any]) -> Dict[str, Any]:
        """Handle lead interaction - update scoring and categorization"""
        try:
            self.update_workload(1)
            
            lead_id = interaction_data.get('lead_id')
            interaction_type = interaction_data.get('event_type')
            
            logger.info(f"Handling interaction for lead {lead_id}: {interaction_type}")
            
            # Get current lead data
            lead_data = await self.mcp_client.get_lead(lead_id)
            
            # Get short-term memory
            conversation_id = interaction_data.get('conversation_id')
            stm = await self.retrieve_short_term_memory(conversation_id)
            
            # Update lead score based on interaction
            score_adjustment = self._calculate_interaction_score_adjustment(interaction_type)
            
            current_score = lead_data.get('score', 50)
            new_score = max(0, min(100, current_score + score_adjustment))
            
            # Update lead status if needed
            new_status = await self._determine_status(new_score, lead_data.get('triage_category', 'Cold Lead'))
            
            # Update lead
            await self.mcp_client.update_lead(lead_id, {
                "lead_score": new_score,
                "lead_status": new_status,
                "last_updated": datetime.now().isoformat()
            })
            
            # Update short-term memory
            if stm:
                stm.last_utterance_summary = f"Interaction: {interaction_type}"
                stm.slots_json["interaction_type"] = interaction_type
                stm.slots_json["score_adjustment"] = score_adjustment
                await memory_system.store_short_term_memory(stm)
            
            # Take action
            action = await self.take_action(
                ActionType.TRIAGE,
                {
                    "lead_id": lead_id,
                    "conversation_id": conversation_id,
                    "handoff_context": {
                        "interaction_type": interaction_type,
                        "score_adjustment": score_adjustment,
                        "new_score": new_score,
                        "new_status": new_status
                    }
                }
            )
            
            result = {
                "lead_id": lead_id,
                "interaction_type": interaction_type,
                "score_adjustment": score_adjustment,
                "new_score": new_score,
                "new_status": new_status,
                "action_taken": action.action_id
            }
            
            self.update_workload(-1)
            return result
            
        except Exception as e:
            logger.error(f"Error handling interaction: {e}")
            self.update_workload(-1)
            raise
    
    def _calculate_interaction_score_adjustment(self, interaction_type: str) -> int:
        """Calculate score adjustment based on interaction type"""
        
        positive_interactions = {
            'email_open': 2,
            'email_click': 5,
            'website_visit': 3,
            'demo_request': 15,
            'pricing_request': 10,
            'positive_reply': 8
        }
        
        negative_interactions = {
            'email_bounce': -5,
            'unsubscribe': -10,
            'negative_reply': -5,
            'spam_report': -15
        }
        
        if interaction_type in positive_interactions:
            return positive_interactions[interaction_type]
        elif interaction_type in negative_interactions:
            return negative_interactions[interaction_type]
        else:
            return 0
    
    async def get_triage_analytics(self) -> Dict[str, Any]:
        """Get triage analytics"""
        metrics = await self.get_performance_metrics()
        
        return {
            **metrics,
            "model_trained": self.model_trained,
            "triage_categories": self.triage_categories,
            "lead_statuses": self.lead_statuses
        }
