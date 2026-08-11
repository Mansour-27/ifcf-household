"""
Competitive Solutions Module
Models existing solutions from literature for comparison
"""

import json
from typing import Dict, Any, Optional
from dataclasses import dataclass


@dataclass
class CompetitiveSolution:
    """Represents a competitive solution"""
    solution_id: str
    name: str
    authors: str
    description: str
    components: Dict[str, bool]
    characteristics: Dict[str, Any]
    effectiveness: Dict[str, float]
    limitations: list[str]


class CompetitiveSolutionsModule:
    """Manages competitive solutions for comparison"""
    
    def __init__(self, config_path: str = "config/competitive_solutions.json"):
        """
        Initialize competitive solutions module
        
        Args:
            config_path: Path to competitive solutions configuration
        """
        self.config_path = config_path
        self.solutions: Dict[str, CompetitiveSolution] = {}
        self.load_solutions()
    
    def load_solutions(self):
        """Load competitive solutions from configuration"""
        try:
            with open(self.config_path, 'r') as f:
                config = json.load(f)
            
            for solution_data in config.get('competitive_solutions', []):
                solution = CompetitiveSolution(
                    solution_id=solution_data['solution_id'],
                    name=solution_data['name'],
                    authors=solution_data['authors'],
                    description=solution_data['description'],
                    components=solution_data['components'],
                    characteristics=solution_data['characteristics'],
                    effectiveness=solution_data['effectiveness'],
                    limitations=solution_data['limitations']
                )
                self.solutions[solution.solution_id] = solution
                
        except FileNotFoundError:
            print(f"Warning: Competitive solutions config not found: {self.config_path}")
        except json.JSONDecodeError:
            print(f"Error: Invalid JSON in competitive solutions config: {self.config_path}")
    
    def get_solution(self, solution_id: str) -> Optional[CompetitiveSolution]:
        """Get solution by ID"""
        return self.solutions.get(solution_id)
    
    def get_protection_factor(
        self,
        solution_id: str,
        threat_type: str
    ) -> float:
        """
        Get protection factor for a solution against a threat type
        
        Args:
            solution_id: Solution identifier
            threat_type: Type of threat (phishing, malware, privacy)
        
        Returns:
            Protection factor (0-1, lower = better protection)
        """
        solution = self.get_solution(solution_id)
        if not solution:
            return 1.0  # No protection
        
        effectiveness = solution.effectiveness
        
        if threat_type == "phishing":
            # Phishing protection depends on security and education
            security_factor = effectiveness.get('security_protection', 0.5) if solution.components['security'] else 0.0
            education_factor = effectiveness.get('education_effectiveness', 0.5) if solution.components['education'] else 0.0
            # Combine factors
            protection = (security_factor * 0.6) + (education_factor * 0.4)
            return 1.0 - protection  # Convert to factor (lower = better)
        
        elif threat_type == "malware":
            # Malware protection depends on security
            security_factor = effectiveness.get('security_protection', 0.5) if solution.components['security'] else 0.0
            malware_factor = effectiveness.get('malware_protection', 0.5)
            protection = (security_factor * 0.7) + (malware_factor * 0.3)
            return 1.0 - protection
        
        elif threat_type == "privacy":
            # Privacy protection depends on privacy component
            privacy_factor = effectiveness.get('privacy_protection', 0.5) if solution.components['privacy'] else 0.0
            return 1.0 - privacy_factor
        
        return 1.0  # Default: no protection
    
    def get_framework_mode(self, solution_id: str) -> str:
        """
        Get framework mode equivalent for a solution
        
        Args:
            solution_id: Solution identifier
        
        Returns:
            Framework mode string
        """
        solution = self.get_solution(solution_id)
        if not solution:
            return "none"
        
        # Determine mode based on components
        if solution.components['security'] and solution.components['privacy'] and solution.components['education']:
            if solution.solution_id == "maqsood_game":
                return "maqsood_game"  # Special mode for game
            return "full"
        elif solution.components['security']:
            return "security_only"
        elif solution.components['privacy']:
            return "privacy_only"
        elif solution.components['education']:
            return "education_only"
        
        return "none"
    
    def get_solution_info(self, solution_id: str) -> Dict[str, Any]:
        """Get information about a solution"""
        solution = self.get_solution(solution_id)
        if not solution:
            return {}
        
        return {
            'solution_id': solution.solution_id,
            'name': solution.name,
            'authors': solution.authors,
            'description': solution.description,
            'components': solution.components,
            'effectiveness': solution.effectiveness,
            'limitations': solution.limitations
        }
    
    def list_solutions(self) -> list[str]:
        """Get list of available solution IDs"""
        return list(self.solutions.keys())
