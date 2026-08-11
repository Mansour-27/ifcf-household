"""
Threat Simulation Module
Main module for simulating cybersecurity threats
"""

import json
from typing import Dict, Any, List
from ..scenarios import PhishingScenario, MalwareScenario, PrivacyBreachScenario
from .family_context import FamilyContextModule


class ThreatSimulationModule:
    """Manages threat simulation scenarios"""
    
    def __init__(
        self,
        scenarios_config_path: str = "config/threat_scenarios.json",
        family_context: FamilyContextModule = None,
        use_variations: bool = True
    ):
        """
        Initialize threat simulation module
        
        Args:
            scenarios_config_path: Path to scenarios configuration
            family_context: Family context module instance
            use_variations: Whether to use scenario variations for more extensive evaluation
        """
        self.scenarios_config_path = scenarios_config_path
        self.family_context = family_context or FamilyContextModule()
        self.scenarios: Dict[str, Any] = {}
        self.scenario_configs: Dict[str, Any] = {}  # Store raw configs for variations
        self.use_variations = use_variations
        self.load_scenarios()
    
    def load_scenarios(self):
        """Load threat scenarios from configuration"""
        try:
            with open(self.scenarios_config_path, 'r') as f:
                config = json.load(f)
            
            for scenario_data in config.get('scenarios', []):
                scenario_type = scenario_data.get('type', '')
                scenario_id = scenario_data.get('scenario_id', '')
                
                if scenario_type == 'phishing':
                    self.scenarios[scenario_id] = PhishingScenario(scenario_data)
                elif scenario_type == 'malware':
                    self.scenarios[scenario_id] = MalwareScenario(scenario_data)
                elif scenario_type == 'privacy':
                    self.scenarios[scenario_id] = PrivacyBreachScenario(scenario_data)
                    
        except FileNotFoundError:
            print(f"Warning: Scenarios config not found: {self.scenarios_config_path}")
        except json.JSONDecodeError:
            print(f"Error: Invalid JSON in scenarios config: {self.scenarios_config_path}")
    
    def run_scenario(
        self,
        scenario_id: str,
        family_id: str,
        member_id: str = None,
        framework_enabled: bool = False,
        framework_mode: str = "full",
        run_variations: bool = True
    ) -> Dict[str, Any]:
        """
        Run a threat scenario simulation
        
        Args:
            scenario_id: Scenario identifier
            family_id: Family identifier
            member_id: Specific member ID (optional, random if not provided)
            framework_enabled: Whether framework is enabled
        
        Returns:
            Simulation results dictionary
        """
        scenario = self.scenarios.get(scenario_id)
        if not scenario:
            return {'error': f'Scenario {scenario_id} not found'}
        
        # Get family and member
        family = self.family_context.get_family(family_id)
        if not family:
            return {'error': f'Family {family_id} not found'}
        
        # Select member if not specified
        if not member_id:
            member = self._select_random_member(family)
        else:
            member = self.family_context.get_family_member(family_id, member_id)
        
        if not member:
            return {'error': 'No suitable member found'}
        
        # Convert member to dict for scenario
        member_dict = {
            'member_id': member.member_id,
            'role': member.role,
            'age': member.age,
            'tech_savviness': member.tech_savviness,
            'devices': member.devices,
            'online_behavior': member.online_behavior,
            'risk_taking': member.risk_taking
        }
        
        # Get family context
        family_context_dict = {
            'family_id': family.family_id,
            'network_config': family.network_config,
            'gcc_context': family.gcc_context
        }
        
        # Get scenario config for variations
        scenario_config = self.scenario_configs.get(scenario_id, {})
        
        # Run scenario simulation (with variations if enabled)
        if run_variations and self.use_variations and scenario_config:
            try:
                from ..scenarios.scenario_variations import ScenarioVariations
                variations = ScenarioVariations(scenario_config)
                variation_results = variations.run_variations(
                    member_dict, family_context_dict, framework_enabled, framework_mode
                )
                aggregated = variations.aggregate_results(variation_results)
                
                return {
                    'scenario_id': scenario_id,
                    'scenario_type': scenario_config.get('type', 'unknown'),
                    'total_variations': aggregated['total_variations'],
                    'successful_attacks': aggregated['successful_attacks'],
                    'success_rate': aggregated['success_rate'],
                    'average_impact': aggregated['average_impact'],
                    'max_impact': aggregated['max_impact'],
                    'attack_successful': aggregated['success_rate'] > 0.5,  # Success if >50% variations succeed
                    'impact_score': aggregated['average_impact'],
                    'variation_results': aggregated['variation_results']
                }
            except Exception as e:
                print(f"Warning: Variations failed, using single scenario: {e}")
                # Fall through to single scenario
        
        # Run single scenario (original behavior)
        if isinstance(scenario, PhishingScenario):
            result = scenario.simulate_attack(member_dict, family_context_dict, framework_enabled, framework_mode)
            return {
                'scenario_id': scenario_id,
                'scenario_type': 'phishing',
                'attack_successful': result.attack_successful,
                'target_member': result.target_member,
                'data_exposed': result.data_exposed,
                'threat_severity': result.threat_severity,
                'impact_score': result.impact_score
            }
        
        elif isinstance(scenario, MalwareScenario):
            result = scenario.simulate_infection(member_dict, family_context_dict, framework_enabled, framework_mode)
            return {
                'scenario_id': scenario_id,
                'scenario_type': 'malware',
                'infection_successful': result.infection_successful,
                'target_device': result.target_device,
                'malware_type': result.malware_type,
                'spread_to_network': result.spread_to_network,
                'data_compromised': result.data_compromised,
                'threat_severity': result.threat_severity,
                'impact_score': result.impact_score
            }
        
        elif isinstance(scenario, PrivacyBreachScenario):
            result = scenario.simulate_breach(member_dict, family_context_dict, framework_enabled, framework_mode)
            return {
                'scenario_id': scenario_id,
                'scenario_type': 'privacy',
                'breach_occurred': result.breach_occurred,
                'breach_type': result.breach_type,
                'data_exposed': result.data_exposed,
                'data_sensitivity': result.data_sensitivity,
                'exposure_probability': result.exposure_probability,
                'impact_severity': result.impact_severity,
                'impact_score': result.impact_score
            }
        
        return {'error': 'Unknown scenario type'}
    
    def _select_random_member(self, family) -> Any:
        """Select random member from family"""
        import random
        if family.members:
            return random.choice(family.members)
        return None
    
    def get_available_scenarios(self) -> List[str]:
        """Get list of available scenario IDs"""
        return list(self.scenarios.keys())
    
    def get_scenario_info(self, scenario_id: str) -> Dict[str, Any]:
        """Get information about a scenario"""
        scenario = self.scenarios.get(scenario_id)
        if scenario:
            return scenario.get_scenario_info()
        return {}
