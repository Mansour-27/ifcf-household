"""
Privacy Data Breach Scenario
Scenario 3 for Conference Paper
"""

import random
from typing import Dict, Any, List
from dataclasses import dataclass


@dataclass
class PrivacyBreachResult:
    """Result of privacy breach simulation"""
    breach_occurred: bool
    breach_type: str
    data_exposed: List[str]
    data_sensitivity: float
    exposure_probability: float
    impact_severity: float
    impact_score: float


class PrivacyBreachScenario:
    """Simulates privacy data breach scenarios"""
    
    def __init__(self, scenario_config: Dict[str, Any]):
        """
        Initialize privacy breach scenario
        
        Args:
            scenario_config: Scenario configuration from JSON
        """
        self.scenario_id = scenario_config.get('scenario_id')
        self.name = scenario_config.get('name')
        self.description = scenario_config.get('description')
        self.threats = scenario_config.get('threats', [])
        self.parameters = scenario_config.get('parameters', {})
    
    def simulate_breach(
        self,
        target_member: Dict[str, Any],
        family_context: Dict[str, Any],
        framework_enabled: bool = False,
        framework_mode: str = "full"
    ) -> PrivacyBreachResult:
        """
        Simulate privacy data breach
        
        Args:
            target_member: Target family member information
            family_context: Family context information
            framework_enabled: Whether framework is enabled
        
        Returns:
            PrivacyBreachResult object
        """
        # Select threat
        threat = self._select_threat(target_member)
        
        if not threat:
            return PrivacyBreachResult(
                breach_occurred=False,
                breach_type='unknown',
                data_exposed=[],
                data_sensitivity=0,
                exposure_probability=0,
                impact_severity=0,
                impact_score=0
            )
        
        # Get threat parameters
        data_sensitivity = threat.get('data_sensitivity', 80)
        base_exposure_probability = threat.get('exposure_probability', 0.4)
        impact_severity = threat.get('impact_severity', 75)
        
        # Adjust based on member characteristics
        online_behavior = target_member.get('online_behavior', 'moderate')
        behavior_factor = {'low': 0.3, 'moderate': 0.6, 'high': 0.9}[online_behavior]
        
        # Add age-based privacy risk
        age = target_member.get('age', 10)
        if age < 13:
            behavior_factor *= 1.2  # Younger children share more
        elif age < 18:
            behavior_factor *= 1.1  # Teens share moderately
        
        base_exposure_probability = base_exposure_probability * behavior_factor
        
        # Framework reduces exposure probability based on mode
        # More realistic factors
        if not framework_enabled:
            framework_factor = 1.0  # No framework
        elif framework_mode == "security_only":
            framework_factor = 0.88  # Security component reduces by 12% (less effective)
        elif framework_mode == "privacy_only":
            framework_factor = 0.55  # Privacy component reduces by 45% (its strength)
        elif framework_mode == "education_only":
            framework_factor = 0.72  # Education component reduces by 28%
        elif framework_mode == "koala_hero":
            # KOALA Hero: Privacy-focused, very effective for privacy
            framework_factor = 0.30  # KOALA Hero is excellent for privacy (70% reduction)
        elif framework_mode == "maqsood_game":
            # Maqsood Game: Education helps with privacy awareness
            framework_factor = 0.65  # Education helps with privacy (35% reduction)
        elif framework_mode == "security_tools":
            # Security Tools: Less effective for privacy
            framework_factor = 0.85  # Security tools don't help much (15% reduction)
        else:  # full framework (IFCF)
            framework_factor = 0.35  # Full framework reduces by 65% (best overall, realistic)
        
        # Calculate final exposure probability
        exposure_probability = base_exposure_probability * behavior_factor * framework_factor
        
        # Simulate breach
        breach_occurred = random.random() < exposure_probability
        
        # Determine data exposed
        data_exposed = []
        if breach_occurred:
            data_exposed = threat.get('data_exposed', [])
        
        # Calculate impact
        impact_score = impact_severity * (data_sensitivity / 100) if breach_occurred else 0
        
        return PrivacyBreachResult(
            breach_occurred=breach_occurred,
            breach_type=threat.get('threat_id', 'unknown'),
            data_exposed=data_exposed,
            data_sensitivity=data_sensitivity,
            exposure_probability=exposure_probability,
            impact_severity=impact_severity,
            impact_score=impact_score
        )
    
    def _select_threat(self, target_member: Dict[str, Any]) -> Dict[str, Any]:
        """
        Select appropriate threat for target member
        
        Args:
            target_member: Target member information
        
        Returns:
            Selected threat configuration
        """
        role = target_member.get('role', 'unknown')
        
        # Prefer child-specific threats for children
        if role == 'child':
            for threat in self.threats:
                if 'child' in threat.get('target', '').lower():
                    return threat
        
        # Default to first threat
        return self.threats[0] if self.threats else {}
    
    def get_scenario_info(self) -> Dict[str, Any]:
        """
        Get scenario information
        
        Returns:
            Scenario information dictionary
        """
        return {
            'scenario_id': self.scenario_id,
            'name': self.name,
            'description': self.description,
            'threat_count': len(self.threats),
            'breach_types': [t.get('threat_id') for t in self.threats]
        }
