import asyncio
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any
import numpy as np
from sklearn.linear_model import LinearRegression
from sklearn.ensemble import RandomForestRegressor

from .base_agent import BaseAgent
from ..models import AgentType, ActionType, HandoffReason, ShortTermMemory
from ..memory import memory_system

logger = logging.getLogger(__name__)

class CampaignOptimizerAgent(BaseAgent):
    """Campaign Optimizer Agent - Optimizes campaign performance and A/B testing"""
    
    def __init__(self, agent_id: str):
        super().__init__(agent_id, AgentType.OPTIMIZER)
        self.max_workload = 5  # Lower capacity for complex optimization
        
        # Optimization models
        self.performance_model = RandomForestRegressor(n_estimators=100, random_state=42)
        self.budget_model = LinearRegression()
        self.models_trained = False
        
        # Optimization strategies
        self.optimization_strategies = {
            "budget_allocation": "Optimize budget distribution across channels",
            "targeting": "Improve audience targeting based on performance",
            "creative": "Optimize ad creatives and messaging",
            "timing": "Optimize campaign timing and frequency",
            "bidding": "Optimize bidding strategies"
        }
        
        # A/B test configurations
        self.ab_test_configs = {
            "creative_test": {
                "variants": ["control", "variant_a", "variant_b"],
                "metrics": ["ctr", "conversion_rate", "roas"],
                "duration_days": 14,
                "confidence_level": 0.95
            },
            "audience_test": {
                "variants": ["control", "expanded", "narrowed"],
                "metrics": ["cpl", "quality_score", "conversion_rate"],
                "duration_days": 21,
                "confidence_level": 0.90
            },
            "budget_test": {
                "variants": ["control", "increased_20", "increased_50"],
                "metrics": ["roas", "total_conversions", "cpa"],
                "duration_days": 30,
                "confidence_level": 0.95
            }
        }
    
    async def initialize(self):
        """Initialize optimizer agent and train models"""
        await super().initialize()
        await self.train_optimization_models()
        logger.info(f"Campaign Optimizer Agent {self.agent_id} initialized")
    
    async def train_optimization_models(self):
        """Train optimization models with historical data"""
        try:
            # Generate synthetic training data
            training_data = self._generate_optimization_training_data()
            
            # Prepare features for performance prediction
            X_perf = []
            y_perf = []
            
            for campaign in training_data:
                features = self._extract_campaign_features(campaign)
                X_perf.append(features)
                y_perf.append(campaign['roas'])
            
            # Train performance model
            self.performance_model.fit(X_perf, y_perf)
            
            # Prepare features for budget optimization
            X_budget = []
            y_budget = []
            
            for campaign in training_data:
                budget_features = self._extract_budget_features(campaign)
                X_budget.append(budget_features)
                y_budget.append(campaign['optimal_budget'])
            
            # Train budget model
            self.budget_model.fit(X_budget, y_budget)
            
            self.models_trained = True
            logger.info("Optimization models trained successfully")
            
        except Exception as e:
            logger.error(f"Error training optimization models: {e}")
            self.models_trained = False
    
    def _generate_optimization_training_data(self) -> List[Dict[str, Any]]:
        """Generate synthetic training data for optimization"""
        training_data = []
        
        for i in range(500):
            campaign = {
                'campaign_id': f"CMP{str(i + 1).zfill(4)}",
                'objective': np.random.choice(['Lead Gen', 'Awareness', 'Upsell', 'Retention']),
                'channel_mix': np.random.choice(['Ads', 'Social', 'Email', 'Web'], size=np.random.randint(1, 4)),
                'daily_budget': np.random.uniform(100, 5000),
                'total_budget': np.random.uniform(5000, 50000),
                'target_personas': np.random.choice(['Founder', 'CMO', 'Engineer'], size=np.random.randint(1, 3)),
                'primary_region': np.random.choice(['US', 'EU', 'APAC', 'LATAM']),
                'industry_focus': np.random.choice(['SaaS', 'FinTech', 'HealthTech', 'E-commerce']),
                'ctr': np.random.uniform(0.01, 0.08),
                'conversion_rate': np.random.uniform(0.005, 0.05),
                'cpl': np.random.uniform(10, 200),
                'roas': np.random.uniform(0.5, 5.0),
                'quality_score': np.random.uniform(5, 10),
                'optimal_budget': np.random.uniform(200, 8000)
            }
            training_data.append(campaign)
        
        return training_data
    
    def _extract_campaign_features(self, campaign: Dict[str, Any]) -> List[float]:
        """Extract features for performance prediction"""
        features = []
        
        # Budget features
        features.append(campaign['daily_budget'] / 1000)  # Normalize
        features.append(campaign['total_budget'] / 10000)  # Normalize
        
        # Channel features (one-hot encoding)
        channels = ['Ads', 'Social', 'Email', 'Web']
        for channel in channels:
            features.append(1.0 if channel in campaign['channel_mix'] else 0.0)
        
        # Objective features
        objectives = ['Lead Gen', 'Awareness', 'Upsell', 'Retention']
        for obj in objectives:
            features.append(1.0 if campaign['objective'] == obj else 0.0)
        
        # Region features
        regions = ['US', 'EU', 'APAC', 'LATAM']
        for region in regions:
            features.append(1.0 if campaign['primary_region'] == region else 0.0)
        
        # Industry features
        industries = ['SaaS', 'FinTech', 'HealthTech', 'E-commerce']
        for industry in industries:
            features.append(1.0 if campaign['industry_focus'] == industry else 0.0)
        
        return features
    
    def _extract_budget_features(self, campaign: Dict[str, Any]) -> List[float]:
        """Extract features for budget optimization"""
        features = []
        
        # Performance metrics
        features.append(campaign['ctr'])
        features.append(campaign['conversion_rate'])
        features.append(campaign['roas'])
        features.append(campaign['quality_score'])
        
        # Campaign characteristics
        features.append(len(campaign['channel_mix']))
        features.append(len(campaign['target_personas']))
        
        # Objective weight
        objective_weights = {'Lead Gen': 1.0, 'Awareness': 0.8, 'Upsell': 1.2, 'Retention': 1.1}
        features.append(objective_weights.get(campaign['objective'], 1.0))
        
        return features
    
    async def process_lead(self, lead_data: Dict[str, Any]) -> Dict[str, Any]:
        """Process lead for campaign optimization insights"""
        try:
            self.update_workload(1)
            
            lead_id = lead_data.get('lead_id')
            campaign_id = lead_data.get('campaign_id')
            
            logger.info(f"Processing lead {lead_id} for campaign optimization")
            
            # Get campaign data
            campaign_data = await self.mcp_client.get_campaign(campaign_id)
            
            # Analyze lead for optimization insights
            optimization_insights = await self._analyze_lead_for_optimization(lead_data, campaign_data)
            
            # Get recommendations
            recommendations = await self.get_recommendations({
                "lead_id": lead_id,
                "campaign_id": campaign_id,
                "optimization_insights": optimization_insights
            })
            
            # Take optimization action
            action = await self.take_action(
                ActionType.OPTIMIZE,
                {
                    "lead_id": lead_id,
                    "campaign_id": campaign_id,
                    "handoff_context": {
                        "optimization_insights": optimization_insights,
                        "recommendations": recommendations
                    }
                }
            )
            
            result = {
                "lead_id": lead_id,
                "campaign_id": campaign_id,
                "optimization_insights": optimization_insights,
                "action_taken": action.action_id,
                "recommendations": recommendations
            }
            
            self.update_workload(-1)
            return result
            
        except Exception as e:
            logger.error(f"Error processing lead for optimization: {e}")
            self.update_workload(-1)
            raise
    
    async def _analyze_lead_for_optimization(self, lead_data: Dict[str, Any], campaign_data: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze lead to generate optimization insights"""
        
        lead_score = lead_data.get('lead_score', 50)
        triage_category = lead_data.get('triage_category', 'Cold Lead')
        industry = lead_data.get('industry', 'Unknown')
        persona = lead_data.get('persona', 'Unknown')
        
        insights = {
            "lead_quality": "high" if lead_score >= 70 else "medium" if lead_score >= 50 else "low",
            "targeting_accuracy": self._assess_targeting_accuracy(lead_data, campaign_data),
            "channel_effectiveness": self._assess_channel_effectiveness(lead_data, campaign_data),
            "optimization_opportunities": []
        }
        
        # Identify optimization opportunities
        if lead_score < 40:
            insights["optimization_opportunities"].append({
                "type": "targeting",
                "priority": "high",
                "description": "Low lead score indicates poor targeting",
                "suggested_action": "Refine audience targeting criteria"
            })
        
        if triage_category == "Cold Lead":
            insights["optimization_opportunities"].append({
                "type": "messaging",
                "priority": "medium",
                "description": "Cold lead suggests messaging needs improvement",
                "suggested_action": "Update ad creatives and messaging"
            })
        
        # Industry-specific insights
        if industry in ['FinTech', 'HealthTech']:
            insights["optimization_opportunities"].append({
                "type": "budget",
                "priority": "high",
                "description": "High-value industry detected",
                "suggested_action": "Increase budget allocation for this segment"
            })
        
        return insights
    
    def _assess_targeting_accuracy(self, lead_data: Dict[str, Any], campaign_data: Dict[str, Any]) -> float:
        """Assess how well the campaign targeting matches the lead"""
        accuracy_score = 0.5  # Base score
        
        # Check persona match
        target_personas = campaign_data.get('target_personas', [])
        lead_persona = lead_data.get('persona', '')
        if lead_persona in target_personas:
            accuracy_score += 0.3
        
        # Check industry match
        if lead_data.get('industry') in ['SaaS', 'FinTech', 'HealthTech']:
            accuracy_score += 0.2
        
        return min(1.0, accuracy_score)
    
    def _assess_channel_effectiveness(self, lead_data: Dict[str, Any], campaign_data: Dict[str, Any]) -> Dict[str, float]:
        """Assess effectiveness of different channels"""
        return {
            "email": 0.7,
            "ads": 0.8,
            "social": 0.6,
            "web": 0.9
        }
    
    async def handle_interaction(self, interaction_data: Dict[str, Any]) -> Dict[str, Any]:
        """Handle interaction for campaign optimization"""
        try:
            self.update_workload(1)
            
            lead_id = interaction_data.get('lead_id')
            campaign_id = interaction_data.get('campaign_id')
            interaction_type = interaction_data.get('event_type')
            
            logger.info(f"Handling interaction for campaign optimization: {interaction_type}")
            
            # Get campaign data
            campaign_data = await self.mcp_client.get_campaign(campaign_id)
            
            # Analyze interaction impact
            impact_analysis = await self._analyze_interaction_impact(interaction_data, campaign_data)
            
            # Generate optimization recommendations
            recommendations = await self._generate_optimization_recommendations(impact_analysis)
            
            # Take optimization action
            action = await self.take_action(
                ActionType.OPTIMIZE,
                {
                    "lead_id": lead_id,
                    "campaign_id": campaign_id,
                    "handoff_context": {
                        "interaction_type": interaction_type,
                        "impact_analysis": impact_analysis,
                        "recommendations": recommendations
                    }
                }
            )
            
            result = {
                "lead_id": lead_id,
                "campaign_id": campaign_id,
                "interaction_type": interaction_type,
                "impact_analysis": impact_analysis,
                "recommendations": recommendations,
                "action_taken": action.action_id
            }
            
            self.update_workload(-1)
            return result
            
        except Exception as e:
            logger.error(f"Error handling interaction for optimization: {e}")
            self.update_workload(-1)
            raise
    
    async def _analyze_interaction_impact(self, interaction_data: Dict[str, Any], campaign_data: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze the impact of an interaction on campaign performance"""
        
        interaction_type = interaction_data.get('event_type')
        
        impact = {
            "performance_impact": "neutral",
            "channel_performance": {},
            "optimization_insights": []
        }
        
        # Assess performance impact
        positive_interactions = ['email_click', 'demo_request', 'pricing_request']
        negative_interactions = ['unsubscribe', 'spam_report', 'negative_reply']
        
        if interaction_type in positive_interactions:
            impact["performance_impact"] = "positive"
            impact["optimization_insights"].append({
                "type": "channel_optimization",
                "description": "Positive interaction indicates effective channel",
                "action": "Increase budget for this channel"
            })
        elif interaction_type in negative_interactions:
            impact["performance_impact"] = "negative"
            impact["optimization_insights"].append({
                "type": "messaging_optimization",
                "description": "Negative interaction indicates messaging issues",
                "action": "Review and update messaging strategy"
            })
        
        return impact
    
    async def _generate_optimization_recommendations(self, impact_analysis: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Generate optimization recommendations based on impact analysis"""
        
        recommendations = []
        
        if impact_analysis["performance_impact"] == "positive":
            recommendations.append({
                "type": "budget_allocation",
                "priority": "medium",
                "description": "Increase budget for performing channels",
                "expected_improvement": 0.15
            })
        elif impact_analysis["performance_impact"] == "negative":
            recommendations.append({
                "type": "targeting",
                "priority": "high",
                "description": "Refine audience targeting to reduce negative interactions",
                "expected_improvement": 0.25
            })
        
        return recommendations
    
    async def optimize_campaign(self, campaign_id: str, optimization_type: str = "general") -> Dict[str, Any]:
        """Optimize a campaign based on performance data"""
        try:
            self.update_workload(1)
            
            logger.info(f"Optimizing campaign {campaign_id} with type: {optimization_type}")
            
            # Get campaign data
            campaign_data = await self.mcp_client.get_campaign(campaign_id)
            
            # Generate optimization plan
            optimization_plan = await self._generate_optimization_plan(campaign_data, optimization_type)
            
            # Execute optimizations
            optimizations_applied = await self._apply_optimizations(campaign_id, optimization_plan)
            
            # Take optimization action
            action = await self.take_action(
                ActionType.OPTIMIZE,
                {
                    "campaign_id": campaign_id,
                    "handoff_context": {
                        "optimization_type": optimization_type,
                        "optimization_plan": optimization_plan,
                        "optimizations_applied": optimizations_applied
                    }
                }
            )
            
            result = {
                "campaign_id": campaign_id,
                "optimization_type": optimization_type,
                "optimization_plan": optimization_plan,
                "optimizations_applied": optimizations_applied,
                "action_taken": action.action_id
            }
            
            self.update_workload(-1)
            return result
            
        except Exception as e:
            logger.error(f"Error optimizing campaign: {e}")
            self.update_workload(-1)
            raise
    
    async def _generate_optimization_plan(self, campaign_data: Dict[str, Any], optimization_type: str) -> Dict[str, Any]:
        """Generate optimization plan for a campaign"""
        
        plan = {
            "campaign_id": campaign_data.get('campaign_id'),
            "optimization_type": optimization_type,
            "current_performance": {},
            "recommendations": [],
            "expected_improvements": {}
        }
        
        # Analyze current performance
        performance = campaign_data.get('performance', {})
        plan["current_performance"] = performance
        
        # Generate recommendations based on optimization type
        if optimization_type == "budget_allocation":
            plan["recommendations"] = await self._generate_budget_recommendations(campaign_data)
        elif optimization_type == "targeting":
            plan["recommendations"] = await self._generate_targeting_recommendations(campaign_data)
        elif optimization_type == "creative":
            plan["recommendations"] = await self._generate_creative_recommendations(campaign_data)
        else:
            plan["recommendations"] = await self._generate_general_recommendations(campaign_data)
        
        # Calculate expected improvements
        plan["expected_improvements"] = self._calculate_expected_improvements(plan["recommendations"])
        
        return plan
    
    async def _generate_budget_recommendations(self, campaign_data: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Generate budget optimization recommendations"""
        recommendations = []
        
        current_budget = campaign_data.get('daily_budget_usd', 1000)
        performance = campaign_data.get('performance', {})
        
        # Analyze performance vs budget
        if performance.get('roas', 0) > 3.0:
            recommendations.append({
                "type": "increase_budget",
                "description": "High ROAS indicates opportunity to scale",
                "action": f"Increase daily budget from ${current_budget} to ${current_budget * 1.5}",
                "expected_improvement": 0.20
            })
        elif performance.get('roas', 0) < 1.0:
            recommendations.append({
                "type": "decrease_budget",
                "description": "Low ROAS indicates budget inefficiency",
                "action": f"Decrease daily budget from ${current_budget} to ${current_budget * 0.7}",
                "expected_improvement": 0.15
            })
        
        return recommendations
    
    async def _generate_targeting_recommendations(self, campaign_data: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Generate targeting optimization recommendations"""
        recommendations = []
        
        target_personas = campaign_data.get('target_personas', [])
        
        # Add new high-value personas
        recommendations.append({
            "type": "expand_targeting",
            "description": "Expand targeting to include high-value personas",
            "action": "Add 'CMO' and 'VP Sales' to target personas",
            "expected_improvement": 0.25
        })
        
        # Refine geographic targeting
        recommendations.append({
            "type": "geographic_optimization",
            "description": "Focus on high-performing regions",
            "action": "Increase budget allocation to US and EU regions",
            "expected_improvement": 0.15
        })
        
        return recommendations
    
    async def _generate_creative_recommendations(self, campaign_data: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Generate creative optimization recommendations"""
        recommendations = []
        
        # A/B test recommendations
        recommendations.append({
            "type": "ab_test",
            "description": "Test new ad creatives to improve CTR",
            "action": "Create A/B test with 3 new ad variants",
            "expected_improvement": 0.30
        })
        
        # Messaging optimization
        recommendations.append({
            "type": "messaging_update",
            "description": "Update messaging based on performance data",
            "action": "Update ad copy to focus on ROI and efficiency",
            "expected_improvement": 0.20
        })
        
        return recommendations
    
    async def _generate_general_recommendations(self, campaign_data: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Generate general optimization recommendations"""
        recommendations = []
        
        # Channel mix optimization
        recommendations.append({
            "type": "channel_optimization",
            "description": "Optimize channel mix based on performance",
            "action": "Increase budget allocation to best-performing channels",
            "expected_improvement": 0.18
        })
        
        # Timing optimization
        recommendations.append({
            "type": "timing_optimization",
            "description": "Optimize campaign timing",
            "action": "Adjust campaign schedule to target peak engagement hours",
            "expected_improvement": 0.12
        })
        
        return recommendations
    
    def _calculate_expected_improvements(self, recommendations: List[Dict[str, Any]]) -> Dict[str, float]:
        """Calculate expected improvements from recommendations"""
        improvements = {
            "roas": 0.0,
            "ctr": 0.0,
            "conversion_rate": 0.0,
            "cpl": 0.0
        }
        
        for rec in recommendations:
            improvement = rec.get('expected_improvement', 0.0)
            if rec['type'] in ['increase_budget', 'expand_targeting']:
                improvements['roas'] += improvement * 0.3
                improvements['conversion_rate'] += improvement * 0.2
            elif rec['type'] in ['ab_test', 'messaging_update']:
                improvements['ctr'] += improvement * 0.4
                improvements['conversion_rate'] += improvement * 0.3
        
        return improvements
    
    async def _apply_optimizations(self, campaign_id: str, optimization_plan: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Apply optimizations to a campaign"""
        applied_optimizations = []
        
        for recommendation in optimization_plan.get('recommendations', []):
            try:
                # In a real implementation, this would apply changes to the campaign
                applied_optimizations.append({
                    "recommendation": recommendation,
                    "applied": True,
                    "timestamp": datetime.now().isoformat()
                })
                
                # Track optimization event
                await self.mcp_client.track_event({
                    "event_type": "campaign_optimization",
                    "event_data": {
                        "campaign_id": campaign_id,
                        "optimization_type": recommendation['type'],
                        "description": recommendation['description']
                    }
                })
                
            except Exception as e:
                logger.error(f"Error applying optimization: {e}")
                applied_optimizations.append({
                    "recommendation": recommendation,
                    "applied": False,
                    "error": str(e),
                    "timestamp": datetime.now().isoformat()
                })
        
        return applied_optimizations
    
    async def create_ab_test(self, campaign_id: str, test_type: str) -> Dict[str, Any]:
        """Create an A/B test for a campaign"""
        try:
            test_config = self.ab_test_configs.get(test_type)
            if not test_config:
                raise ValueError(f"Unknown test type: {test_type}")
            
            test_id = f"ABT{str(hash(campaign_id + test_type))[:8].upper()}"
            
            ab_test = {
                "test_id": test_id,
                "campaign_id": campaign_id,
                "test_type": test_type,
                "variants": test_config["variants"],
                "metrics": test_config["metrics"],
                "start_date": datetime.now().isoformat(),
                "end_date": (datetime.now() + timedelta(days=test_config["duration_days"])).isoformat(),
                "confidence_level": test_config["confidence_level"],
                "status": "active"
            }
            
            # Take action
            action = await self.take_action(
                ActionType.UPDATE_SEGMENT,
                {
                    "campaign_id": campaign_id,
                    "handoff_context": {
                        "ab_test": ab_test
                    }
                }
            )
            
            return {
                "test_id": test_id,
                "ab_test": ab_test,
                "action_taken": action.action_id
            }
            
        except Exception as e:
            logger.error(f"Error creating A/B test: {e}")
            raise
    
    async def get_optimization_analytics(self) -> Dict[str, Any]:
        """Get optimization analytics"""
        metrics = await self.get_performance_metrics()
        
        return {
            **metrics,
            "models_trained": self.models_trained,
            "optimization_strategies": list(self.optimization_strategies.keys()),
            "ab_test_configs": list(self.ab_test_configs.keys())
        }
