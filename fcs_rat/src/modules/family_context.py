"""
Family Context Module
Manages family profiles and behavior simulation
"""

import json
from typing import Dict, List, Any
from dataclasses import dataclass


@dataclass
class FamilyMember:
    """Represents a family member"""
    member_id: str
    role: str
    age: int
    tech_savviness: int  # 0-10
    devices: List[str]
    online_behavior: str  # low, moderate, high
    risk_taking: str  # low, moderate, high


@dataclass
class FamilyProfile:
    """Represents a family profile"""
    family_id: str
    family_name: str
    members: List[FamilyMember]
    network_config: Dict[str, Any]
    gcc_context: Dict[str, Any]


class FamilyContextModule:
    """Manages family context and behavior"""
    
    def __init__(self, config_path: str = "config/family_profiles.json"):
        """
        Initialize family context module
        
        Args:
            config_path: Path to family profiles configuration file
        """
        self.config_path = config_path
        self.families: Dict[str, FamilyProfile] = {}
        self.load_family_profiles()
    
    def load_family_profiles(self):
        """Load family profiles from configuration file"""
        try:
            with open(self.config_path, 'r') as f:
                config = json.load(f)
            
            for family_data in config.get('family_profiles', []):
                members = []
                for member_data in family_data['members']:
                    member = FamilyMember(
                        member_id=member_data['member_id'],
                        role=member_data['role'],
                        age=member_data['age'],
                        tech_savviness=member_data['tech_savviness'],
                        devices=member_data['devices'],
                        online_behavior=member_data['online_behavior'],
                        risk_taking=member_data['risk_taking']
                    )
                    members.append(member)
                
                family = FamilyProfile(
                    family_id=family_data['family_id'],
                    family_name=family_data['family_name'],
                    members=members,
                    network_config=family_data['network_config'],
                    gcc_context=family_data['gcc_context']
                )
                
                self.families[family.family_id] = family
                
        except FileNotFoundError:
            print(f"Warning: Configuration file not found: {self.config_path}")
        except json.JSONDecodeError:
            print(f"Error: Invalid JSON in configuration file: {self.config_path}")
    
    def get_family(self, family_id: str) -> FamilyProfile:
        """
        Get family profile by ID
        
        Args:
            family_id: Family identifier
            
        Returns:
            FamilyProfile object
        """
        return self.families.get(family_id)
    
    def get_family_member(self, family_id: str, member_id: str) -> FamilyMember:
        """
        Get family member by IDs
        
        Args:
            family_id: Family identifier
            member_id: Member identifier
            
        Returns:
            FamilyMember object
        """
        family = self.get_family(family_id)
        if family:
            for member in family.members:
                if member.member_id == member_id:
                    return member
        return None
    
    def get_family_risk_level(self, family_id: str) -> float:
        """
        Calculate family-level risk level based on member characteristics
        
        Args:
            family_id: Family identifier
            
        Returns:
            Family risk level (0-100)
        """
        family = self.get_family(family_id)
        if not family:
            return 0.0
        
        total_risk = 0.0
        member_count = 0
        
        for member in family.members:
            # Calculate individual risk factors
            tech_risk = (10 - member.tech_savviness) * 5  # Lower tech = higher risk
            behavior_risk = {"low": 20, "moderate": 50, "high": 80}[member.online_behavior]
            risk_taking_score = {"low": 20, "moderate": 50, "high": 80}[member.risk_taking]
            
            member_risk = (tech_risk + behavior_risk + risk_taking_score) / 3
            total_risk += member_risk
            member_count += 1
        
        return total_risk / member_count if member_count > 0 else 0.0
    
    def get_family_protection_level(self, family_id: str) -> float:
        """
        Calculate family protection level
        
        Args:
            family_id: Family identifier
            
        Returns:
            Protection level (0-100)
        """
        family = self.get_family(family_id)
        if not family:
            return 0.0
        
        # Base protection from network security
        network_security = {"low": 30, "moderate": 60, "high": 90}.get(
            family.network_config.get('security_level', 'moderate'), 60
        )
        
        # Average tech savviness contributes to protection
        avg_tech_savviness = sum(m.tech_savviness for m in family.members) / len(family.members)
        tech_protection = avg_tech_savviness * 10
        
        # Combined protection level
        protection = (network_security + tech_protection) / 2
        
        return min(100, max(0, protection))
    
    def simulate_behavior(self, family_id: str, member_id: str, behavior_type: str) -> Dict[str, Any]:
        """
        Simulate family member behavior
        
        Args:
            family_id: Family identifier
            member_id: Member identifier
            behavior_type: Type of behavior to simulate
            
        Returns:
            Behavior simulation results
        """
        member = self.get_family_member(family_id, member_id)
        if not member:
            return {}
        
        behavior_results = {
            "member_id": member_id,
            "behavior_type": behavior_type,
            "tech_savviness": member.tech_savviness,
            "risk_taking": member.risk_taking,
            "online_behavior": member.online_behavior
        }
        
        # Simulate behavior based on characteristics
        if behavior_type == "email_interaction":
            # Higher tech savviness = lower chance of falling for phishing
            susceptibility = (10 - member.tech_savviness) / 10
            behavior_results["susceptibility"] = susceptibility
        
        elif behavior_type == "download_behavior":
            # Risk-taking affects download behavior
            risk_factor = {"low": 0.2, "moderate": 0.5, "high": 0.8}[member.risk_taking]
            behavior_results["download_probability"] = risk_factor
        
        elif behavior_type == "privacy_sharing":
            # Age and behavior affect privacy sharing
            age_factor = min(member.age / 18, 1.0)  # Older = more cautious
            behavior_factor = {"low": 0.2, "moderate": 0.5, "high": 0.8}[member.online_behavior]
            behavior_results["sharing_probability"] = (1 - age_factor) * behavior_factor
        
        return behavior_results
