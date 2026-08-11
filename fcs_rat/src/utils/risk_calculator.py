"""
Risk Calculator Utilities
Basic risk calculation algorithms for Stage 1 (Conference Paper)
"""

import numpy as np
from typing import Dict, Any


def calculate_security_risk(
    threat_probability: float,
    threat_severity: float,
    vulnerability_level: float,
    protection_level: float
) -> float:
    """
    Calculate security risk score
    
    Args:
        threat_probability: Probability of threat occurring (0-1)
        threat_severity: Severity of threat (0-100)
        vulnerability_level: System vulnerability level (0-100)
        protection_level: Protection level (0-100)
    
    Returns:
        Security risk score (0-100)
    """
    if protection_level == 0:
        protection_level = 1  # Avoid division by zero
    
    # Basic risk calculation formula
    risk_score = (threat_probability * threat_severity * vulnerability_level) / protection_level
    
    # Normalize to 0-100
    risk_score = min(100, max(0, risk_score))
    
    return round(risk_score, 2)


def calculate_privacy_risk(
    data_sensitivity: float,
    exposure_probability: float,
    impact_severity: float,
    privacy_protection_level: float
) -> float:
    """
    Calculate privacy risk score
    
    Args:
        data_sensitivity: Data sensitivity level (0-100)
        exposure_probability: Probability of exposure (0-1)
        impact_severity: Impact severity (0-100)
        privacy_protection_level: Privacy protection level (0-100)
    
    Returns:
        Privacy risk score (0-100)
    """
    if privacy_protection_level == 0:
        privacy_protection_level = 1  # Avoid division by zero
    
    # Basic privacy risk calculation
    risk_score = (data_sensitivity * exposure_probability * impact_severity) / privacy_protection_level
    
    # Normalize to 0-100
    risk_score = min(100, max(0, risk_score))
    
    return round(risk_score, 2)


def calculate_combined_risk(
    security_risk: float,
    privacy_risk: float,
    security_weight: float = 0.6,
    privacy_weight: float = 0.4
) -> float:
    """
    Calculate combined security-privacy risk
    
    Args:
        security_risk: Security risk score (0-100)
        privacy_risk: Privacy risk score (0-100)
        security_weight: Weight for security risk (default 0.6)
        privacy_weight: Weight for privacy risk (default 0.4)
    
    Returns:
        Combined risk score (0-100)
    """
    # Ensure weights sum to 1
    total_weight = security_weight + privacy_weight
    if total_weight > 0:
        security_weight = security_weight / total_weight
        privacy_weight = privacy_weight / total_weight
    else:
        security_weight = 0.5
        privacy_weight = 0.5
    
    combined_risk = (security_weight * security_risk) + (privacy_weight * privacy_risk)
    
    return round(combined_risk, 2)


def calculate_family_aggregated_risk(individual_risks: list[float]) -> float:
    """
    Aggregate individual risks to family-level risk
    
    Args:
        individual_risks: List of individual risk scores
    
    Returns:
        Family-level aggregated risk (0-100)
    """
    if not individual_risks:
        return 0.0
    
    # Simple average aggregation (can be enhanced in journal version)
    family_risk = np.mean(individual_risks)
    
    # Consider shared risk factors (basic version)
    # In journal version: more sophisticated aggregation
    shared_risk_factor = 1.1  # 10% increase due to shared network/resources
    
    aggregated_risk = family_risk * shared_risk_factor
    
    return round(min(100, aggregated_risk), 2)


def calculate_vulnerability_level(
    tech_savviness: float,
    security_awareness: float,
    device_security: float
) -> float:
    """
    Calculate vulnerability level based on multiple factors
    
    Args:
        tech_savviness: Tech savviness level (0-10)
        security_awareness: Security awareness level (0-100)
        device_security: Device security level (0-100)
    
    Returns:
        Vulnerability level (0-100, higher = more vulnerable)
    """
    # Convert tech savviness to vulnerability (inverse)
    tech_vulnerability = (10 - tech_savviness) * 10
    
    # Combine factors
    vulnerability = (tech_vulnerability + (100 - security_awareness) + (100 - device_security)) / 3
    
    return round(min(100, max(0, vulnerability)), 2)


def calculate_protection_level(
    framework_enabled: bool,
    security_tools: float,
    privacy_tools: float,
    education_level: float
) -> float:
    """
    Calculate overall protection level with framework
    
    Args:
        framework_enabled: Whether framework is enabled
        security_tools: Security tools effectiveness (0-100)
        privacy_tools: Privacy tools effectiveness (0-100)
        education_level: Education level (0-100)
    
    Returns:
        Protection level (0-100)
    """
    if not framework_enabled:
        # Baseline protection without framework
        return 30.0
    
    # Weighted combination of framework components
    security_weight = 0.4
    privacy_weight = 0.3
    education_weight = 0.3
    
    protection = (
        security_weight * security_tools +
        privacy_weight * privacy_tools +
        education_weight * education_level
    )
    
    return round(min(100, max(0, protection)), 2)
