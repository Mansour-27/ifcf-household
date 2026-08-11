"""
Phishing Attack Scenario
Scenario 1 for Conference Paper
"""

import random
from typing import Dict, Any, List
from dataclasses import dataclass


@dataclass
class PhishingAttackResult:
    """Result of phishing attack simulation"""
    attack_successful: bool
    target_member: str
    data_exposed: List[str]
    threat_severity: float
    impact_score: float


class PhishingScenario:
    """Simulates phishing attack scenarios"""
    
    def __init__(self, scenario_config: Dict[str, Any]):
        """
        Initialize phishing scenario
        
        Args:
            scenario_config: Scenario configuration from JSON
        """
        self.scenario_id = scenario_config.get('scenario_id')
        self.name = scenario_config.get('name')
        self.description = scenario_config.get('description')
        self.threats = scenario_config.get('threats', [])
        self.parameters = scenario_config.get('parameters', {})
    
    def simulate_attack(
        self,
        target_member: Dict[str, Any],
        family_context: Dict[str, Any],
        framework_enabled: bool = False,
        framework_mode: str = "full"
    ) -> PhishingAttackResult:
        """
        Simulate phishing attack
        
        Args:
            target_member: Target family member information
            family_context: Family context information
            framework_enabled: Whether framework is enabled
        
        Returns:
            PhishingAttackResult object
        """
        # Select threat based on target
        threat = self._select_threat(target_member)
        
        if not threat:
            return PhishingAttackResult(
                attack_successful=False,
                target_member=target_member.get('member_id', 'unknown'),
                data_exposed=[],
                threat_severity=0,
                impact_score=0
            )
        
        # Calculate attack success probability
        base_probability = threat.get('success_probability', 0.5)
        
        # Adjust based on target characteristics
        tech_savviness = target_member.get('tech_savviness', 5)
        tech_factor = (10 - tech_savviness) / 10  # Lower tech = higher susceptibility
        
        # Add more realistic variation based on age
        age = target_member.get('age', 10)
        age_factor = 1.0
        if age < 13:
            age_factor = 1.2  # Younger children more vulnerable
        elif age < 18:
            age_factor = 1.1  # Teens moderately vulnerable
        else:
            age_factor = 0.9  # Adults less vulnerable
        
        base_probability = base_probability * tech_factor * age_factor
        
        # Framework reduces success probability based on mode
        # More realistic factors - no approach provides 100% protection
        if not framework_enabled:
            framework_factor = 1.0  # No framework
        elif framework_mode == "security_only":
            framework_factor = 0.65  # Security component reduces by 35% (realistic)
        elif framework_mode == "privacy_only":
            framework_factor = 0.92  # Privacy component reduces by 8% (less effective for phishing)
        elif framework_mode == "education_only":
            framework_factor = 0.75  # Education component reduces by 25% (moderate)
        elif framework_mode == "koala_hero":
            # KOALA Hero: Privacy-focused, less effective for phishing
            framework_factor = 0.88  # Privacy helps somewhat (12% reduction)
        elif framework_mode == "maqsood_game":
            # Maqsood Game: Education game, moderate effectiveness
            framework_factor = 0.70  # Education + awareness helps (30% reduction)
        elif framework_mode == "security_tools":
            # Security Tools: Traditional security, moderate effectiveness
            framework_factor = 0.55  # Security tools help (45% reduction)
        else:  # full framework (IFCF)
            framework_factor = 0.45  # Full framework reduces by 55% (best, but not perfect)
        
        # Calculate final success probability
        success_probability = base_probability * tech_factor * framework_factor
        
        # Simulate attack
        attack_successful = random.random() < success_probability
        
        # Determine data exposed
        data_exposed = []
        if attack_successful:
            data_exposed = threat.get('data_exposed', [])
        
        # Calculate impact
        threat_severity = threat.get('severity', 70)
        impact_score = threat_severity if attack_successful else 0
        
        return PhishingAttackResult(
            attack_successful=attack_successful,
            target_member=target_member.get('member_id', 'unknown'),
            data_exposed=data_exposed,
            threat_severity=threat_severity,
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
        
        # Select threat based on role
        for threat in self.threats:
            if threat.get('target') == role:
                return threat
        
        # Default to first threat if no match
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
            'threat_types': [t.get('threat_id') for t in self.threats]
        }
