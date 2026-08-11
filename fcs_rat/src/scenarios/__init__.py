"""
Threat scenario implementations
"""

from .phishing_scenario import PhishingScenario
from .malware_scenario import MalwareScenario
from .privacy_breach_scenario import PrivacyBreachScenario

__all__ = [
    'PhishingScenario',
    'MalwareScenario',
    'PrivacyBreachScenario'
]
