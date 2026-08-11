"""
GCC Adaptation Module
Adapts scenarios and risks for GCC/Arab context
"""

import json
from typing import Dict, Any


class GCCAdaptationModule:
    """Adapts framework for GCC/Arab context"""
    
    def __init__(self, gcc_config_path: str = "config/gcc_config.json"):
        """
        Initialize GCC adaptation module
        
        Args:
            gcc_config_path: Path to GCC configuration file
        """
        self.gcc_config_path = gcc_config_path
        self.gcc_config: Dict[str, Any] = {}
        self.load_gcc_config()
    
    def load_gcc_config(self):
        """Load GCC configuration"""
        try:
            with open(self.gcc_config_path, 'r') as f:
                config = json.load(f)
                self.gcc_config = config.get('gcc_adaptation', {})
        except FileNotFoundError:
            print(f"Warning: GCC config not found: {self.gcc_config_path}")
        except json.JSONDecodeError:
            print(f"Error: Invalid JSON in GCC config: {self.gcc_config_path}")
    
    def adapt_threat_probability(
        self,
        base_probability: float,
        threat_type: str
    ) -> float:
        """
        Adapt threat probability for GCC context
        
        Args:
            base_probability: Base threat probability
            threat_type: Type of threat
        
        Returns:
            Adapted threat probability
        """
        adjustments = self.gcc_config.get('regional_threats', {}).get('threat_adjustments', {})
        
        if threat_type in adjustments:
            multiplier = adjustments[threat_type].get('success_probability_multiplier', 1.0)
            adapted_probability = base_probability * multiplier
            return min(1.0, adapted_probability)
        
        return base_probability
    
    def adapt_privacy_risk(
        self,
        base_risk: float
    ) -> float:
        """
        Adapt privacy risk for GCC context
        
        Args:
            base_risk: Base privacy risk score
        
        Returns:
            Adapted privacy risk score
        """
        # GCC context has higher privacy sensitivity
        adjustment = self.gcc_config.get('adaptation_rules', {}).get('privacy_risk_adjustment', 1.15)
        adapted_risk = base_risk * adjustment
        
        return min(100.0, adapted_risk)
    
    def adapt_data_sensitivity(
        self,
        base_sensitivity: float
    ) -> float:
        """
        Adapt data sensitivity for GCC context
        
        Args:
            base_sensitivity: Base data sensitivity
        
        Returns:
            Adapted data sensitivity
        """
        # Higher sensitivity in GCC context
        multiplier = self.gcc_config.get('regional_threats', {}).get('threat_adjustments', {}).get('privacy', {}).get('sensitivity_multiplier', 1.15)
        adapted_sensitivity = base_sensitivity * multiplier
        
        return min(100.0, adapted_sensitivity)
    
    def is_gcc_context(self, family_context: Dict[str, Any]) -> bool:
        """
        Check if family is in GCC context
        
        Args:
            family_context: Family context dictionary
        
        Returns:
            True if GCC context
        """
        gcc_context = family_context.get('gcc_context', {})
        return gcc_context.get('region', '').upper() == 'GCC'
    
    def apply_gcc_adaptations(
        self,
        scenario_result: Dict[str, Any],
        family_context: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Apply GCC adaptations to scenario result
        
        Args:
            scenario_result: Scenario simulation result
            family_context: Family context
        
        Returns:
            Adapted scenario result
        """
        if not self.is_gcc_context(family_context):
            return scenario_result
        
        adapted_result = scenario_result.copy()
        
        # Adapt threat probability if applicable
        if 'threat_probability' in adapted_result:
            threat_type = adapted_result.get('scenario_type', '')
            adapted_result['threat_probability'] = self.adapt_threat_probability(
                adapted_result['threat_probability'],
                threat_type
            )
        
        # Adapt privacy-related metrics
        if adapted_result.get('scenario_type') == 'privacy':
            if 'data_sensitivity' in adapted_result:
                adapted_result['data_sensitivity'] = self.adapt_data_sensitivity(
                    adapted_result['data_sensitivity']
                )
            
            # Adapt privacy risk if calculated
            if 'privacy_risk' in adapted_result:
                adapted_result['privacy_risk'] = self.adapt_privacy_risk(
                    adapted_result['privacy_risk']
                )
        
        return adapted_result
