"""
Risk Assessment Module
Calculates security and privacy risks
"""

from typing import Dict, Any, List
from ..utils.risk_calculator import (
    calculate_security_risk,
    calculate_privacy_risk,
    calculate_combined_risk,
    calculate_family_aggregated_risk,
    calculate_vulnerability_level,
    calculate_protection_level
)
from .family_context import FamilyContextModule


class RiskAssessmentModule:
    """Assesses security and privacy risks"""
    
    def __init__(self, family_context: FamilyContextModule = None):
        """
        Initialize risk assessment module
        
        Args:
            family_context: Family context module instance
        """
        self.family_context = family_context or FamilyContextModule()
    
    def assess_security_risk(
        self,
        threat_probability: float,
        threat_severity: float,
        family_id: str,
        member_id: str = None,
        framework_enabled: bool = False
    ) -> Dict[str, Any]:
        """
        Assess security risk for family or member
        
        Args:
            threat_probability: Probability of threat (0-1)
            threat_severity: Severity of threat (0-100)
            family_id: Family identifier
            member_id: Member identifier (optional, for family-level if None)
            framework_enabled: Whether framework is enabled
        
        Returns:
            Security risk assessment results
        """
        if member_id:
            # Individual member assessment
            member = self.family_context.get_family_member(family_id, member_id)
            if not member:
                return {'error': 'Member not found'}
            
            vulnerability = calculate_vulnerability_level(
                tech_savviness=member.tech_savviness,
                security_awareness=50.0,  # Default, can be enhanced
                device_security=60.0  # Default, can be enhanced
            )
            
            protection = calculate_protection_level(
                framework_enabled=framework_enabled,
                security_tools=80.0 if framework_enabled else 30.0,
                privacy_tools=70.0 if framework_enabled else 30.0,
                education_level=60.0 if framework_enabled else 30.0
            )
        else:
            # Family-level assessment
            vulnerability = self.family_context.get_family_risk_level(family_id)
            protection = self.family_context.get_family_protection_level(family_id)
            
            if framework_enabled:
                protection = calculate_protection_level(
                    framework_enabled=True,
                    security_tools=80.0,
                    privacy_tools=70.0,
                    education_level=60.0
                )
        
        security_risk = calculate_security_risk(
            threat_probability=threat_probability,
            threat_severity=threat_severity,
            vulnerability_level=vulnerability,
            protection_level=protection
        )
        
        return {
            'security_risk': security_risk,
            'threat_probability': threat_probability,
            'threat_severity': threat_severity,
            'vulnerability_level': vulnerability,
            'protection_level': protection,
            'framework_enabled': framework_enabled
        }
    
    def assess_privacy_risk(
        self,
        data_sensitivity: float,
        exposure_probability: float,
        impact_severity: float,
        family_id: str,
        framework_enabled: bool = False
    ) -> Dict[str, Any]:
        """
        Assess privacy risk
        
        Args:
            data_sensitivity: Data sensitivity level (0-100)
            exposure_probability: Exposure probability (0-1)
            impact_severity: Impact severity (0-100)
            family_id: Family identifier
            framework_enabled: Whether framework is enabled
        
        Returns:
            Privacy risk assessment results
        """
        # Calculate privacy protection level
        if framework_enabled:
            privacy_protection = 75.0  # Framework provides privacy protection
        else:
            privacy_protection = 40.0  # Baseline protection
        
        privacy_risk = calculate_privacy_risk(
            data_sensitivity=data_sensitivity,
            exposure_probability=exposure_probability,
            impact_severity=impact_severity,
            privacy_protection_level=privacy_protection
        )
        
        return {
            'privacy_risk': privacy_risk,
            'data_sensitivity': data_sensitivity,
            'exposure_probability': exposure_probability,
            'impact_severity': impact_severity,
            'privacy_protection_level': privacy_protection,
            'framework_enabled': framework_enabled
        }
    
    def assess_combined_risk(
        self,
        security_risk: float,
        privacy_risk: float,
        security_weight: float = 0.6,
        privacy_weight: float = 0.4
    ) -> Dict[str, Any]:
        """
        Assess combined security-privacy risk
        
        Args:
            security_risk: Security risk score (0-100)
            privacy_risk: Privacy risk score (0-100)
            security_weight: Weight for security risk
            privacy_weight: Weight for privacy risk
        
        Returns:
            Combined risk assessment results
        """
        combined_risk = calculate_combined_risk(
            security_risk=security_risk,
            privacy_risk=privacy_risk,
            security_weight=security_weight,
            privacy_weight=privacy_weight
        )
        
        return {
            'combined_risk': combined_risk,
            'security_risk': security_risk,
            'privacy_risk': privacy_risk,
            'security_weight': security_weight,
            'privacy_weight': privacy_weight
        }
    
    def assess_family_risk(
        self,
        family_id: str,
        individual_risks: List[float],
        framework_enabled: bool = False
    ) -> Dict[str, Any]:
        """
        Assess family-level aggregated risk
        
        Args:
            family_id: Family identifier
            individual_risks: List of individual risk scores
            framework_enabled: Whether framework is enabled
        
        Returns:
            Family risk assessment results
        """
        family_risk = calculate_family_aggregated_risk(individual_risks)
        
        return {
            'family_risk': family_risk,
            'individual_risks': individual_risks,
            'family_id': family_id,
            'framework_enabled': framework_enabled
        }
