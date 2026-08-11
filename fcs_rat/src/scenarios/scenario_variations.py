"""
Scenario Variations Module
Creates multiple variations of each scenario for more extensive evaluation
"""

import random
from typing import Dict, Any, List
from .phishing_scenario import PhishingScenario
from .malware_scenario import MalwareScenario
from .privacy_breach_scenario import PrivacyBreachScenario


class ScenarioVariations:
    """Creates variations of scenarios for more extensive evaluation"""
    
    def __init__(self, base_scenario_config: Dict[str, Any]):
        """
        Initialize scenario variations
        
        Args:
            base_scenario_config: Base scenario configuration
        """
        self.base_config = base_scenario_config
        self.scenario_id = base_scenario_config.get('scenario_id')
        self.scenario_type = base_scenario_config.get('type')
        self.variations = []
        self.create_variations()
    
    def create_variations(self):
        """Create multiple variations of the scenario"""
        threats = self.base_config.get('threats', [])
        num_variations = self.base_config.get('parameters', {}).get('variations_per_scenario', 3)
        
        # Create variations by selecting different threats and adjusting parameters
        for i in range(num_variations):
            variation_config = self.base_config.copy()
            
            # Select threat(s) for this variation
            if len(threats) > 1:
                # Use different threat combinations
                selected_threats = random.sample(threats, min(2, len(threats)))
            else:
                selected_threats = threats
            
            variation_config['threats'] = selected_threats
            variation_config['variation_id'] = f"{self.scenario_id}_var_{i+1}"
            
            # Adjust probabilities slightly for variation
            for threat in variation_config['threats']:
                base_prob = threat.get('success_probability', 0.5)
                # Add small random variation (±10%)
                variation = random.uniform(-0.1, 0.1)
                threat['success_probability'] = max(0.1, min(0.9, base_prob + variation))
            
            self.variations.append(variation_config)
    
    def run_variations(
        self,
        target_member: Dict[str, Any],
        family_context: Dict[str, Any],
        framework_enabled: bool = False,
        framework_mode: str = "full"
    ) -> List[Dict[str, Any]]:
        """
        Run all variations of the scenario
        
        Args:
            target_member: Target family member
            family_context: Family context
            framework_enabled: Whether framework is enabled
            framework_mode: Framework mode
        
        Returns:
            List of results from all variations
        """
        results = []
        
        for variation_config in self.variations:
            if self.scenario_type == 'phishing':
                scenario = PhishingScenario(variation_config)
                result = scenario.simulate_attack(target_member, family_context, framework_enabled, framework_mode)
                results.append({
                    'variation_id': variation_config['variation_id'],
                    'attack_successful': result.attack_successful,
                    'impact_score': result.impact_score,
                    'threat_severity': result.threat_severity,
                    'data_exposed': result.data_exposed
                })
            elif self.scenario_type == 'malware':
                scenario = MalwareScenario(variation_config)
                result = scenario.simulate_infection(target_member, family_context, framework_enabled, framework_mode)
                results.append({
                    'variation_id': variation_config['variation_id'],
                    'infection_successful': result.infection_successful,
                    'impact_score': result.impact_score,
                    'threat_severity': result.threat_severity,
                    'spread_to_network': result.spread_to_network,
                    'data_compromised': result.data_compromised
                })
            elif self.scenario_type == 'privacy':
                scenario = PrivacyBreachScenario(variation_config)
                result = scenario.simulate_breach(target_member, family_context, framework_enabled, framework_mode)
                results.append({
                    'variation_id': variation_config['variation_id'],
                    'breach_occurred': result.breach_occurred,
                    'impact_score': result.impact_score,
                    'impact_severity': result.impact_severity,
                    'data_exposed': result.data_exposed
                })
        
        return results
    
    def aggregate_results(self, variation_results: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Aggregate results from all variations
        
        Args:
            variation_results: Results from all variations
        
        Returns:
            Aggregated results
        """
        total_variations = len(variation_results)
        successful_attacks = sum(1 for r in variation_results if (
            r.get('attack_successful') or 
            r.get('infection_successful') or 
            r.get('breach_occurred', False)
        ))
        
        avg_impact = sum(r.get('impact_score', 0) for r in variation_results) / total_variations if total_variations > 0 else 0
        max_impact = max((r.get('impact_score', 0) for r in variation_results), default=0)
        
        return {
            'scenario_id': self.scenario_id,
            'total_variations': total_variations,
            'successful_attacks': successful_attacks,
            'success_rate': successful_attacks / total_variations if total_variations > 0 else 0,
            'average_impact': avg_impact,
            'max_impact': max_impact,
            'variation_results': variation_results
        }
