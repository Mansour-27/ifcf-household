"""
Evaluation Module
Evaluates framework effectiveness and calculates metrics
"""

from typing import Dict, Any, List
import json
from pathlib import Path


class EvaluationModule:
    """Evaluates framework effectiveness"""
    
    def __init__(self, results_dir: str = "results"):
        """
        Initialize evaluation module
        
        Args:
            results_dir: Directory for storing results
        """
        self.results_dir = Path(results_dir)
        self.results_dir.mkdir(parents=True, exist_ok=True)
        self.scenario_results: List[Dict[str, Any]] = []
        self.comparison_results: List[Dict[str, Any]] = []
    
    def calculate_effectiveness_metrics(
        self,
        scenario_results: List[Dict[str, Any]],
        baseline_results: List[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Calculate framework effectiveness metrics
        
        Args:
            scenario_results: Results with framework enabled
            baseline_results: Baseline results (without framework)
        
        Returns:
            Effectiveness metrics dictionary
        """
        if not scenario_results:
            return {}
        
        # Calculate threat detection rate
        total_threats = len(scenario_results)
        detected_threats = sum(1 for r in scenario_results if not self._is_threat_successful(r))
        threat_detection_rate = (detected_threats / total_threats * 100) if total_threats > 0 else 0
        
        # Calculate average impact reduction
        avg_impact = sum(self._get_impact_score(r) for r in scenario_results) / total_threats
        
        # Compare with baseline if available
        risk_reduction = 0.0
        if baseline_results:
            baseline_avg_impact = sum(self._get_impact_score(r) for r in baseline_results) / len(baseline_results)
            if baseline_avg_impact > 0:
                risk_reduction = ((baseline_avg_impact - avg_impact) / baseline_avg_impact) * 100
        
        # Calculate privacy protection rate
        privacy_violations = sum(1 for r in scenario_results if self._is_privacy_violation(r))
        privacy_protection_rate = ((total_threats - privacy_violations) / total_threats * 100) if total_threats > 0 else 0
        
        return {
            'threat_detection_rate': round(threat_detection_rate, 2),
            'risk_reduction_percentage': round(risk_reduction, 2),
            'privacy_protection_rate': round(privacy_protection_rate, 2),
            'average_impact_score': round(avg_impact, 2),
            'total_scenarios': total_threats,
            'detected_threats': detected_threats
        }
    
    def compare_with_baselines(
        self,
        framework_results: Dict[str, Any],
        baseline_results: Dict[str, Any],
        security_only_results: Dict[str, Any] = None,
        education_only_results: Dict[str, Any] = None
    ) -> Dict[str, Any]:
        """
        Compare framework results with baselines
        
        Args:
            framework_results: Results with full framework
            baseline_results: Baseline results (no framework)
            security_only_results: Results with security only
            education_only_results: Results with education only
        
        Returns:
            Comparison results dictionary
        """
        comparison = {
            'framework_vs_baseline': {
                'risk_reduction': framework_results.get('average_impact_score', 0) - baseline_results.get('average_impact_score', 0),
                'detection_improvement': framework_results.get('threat_detection_rate', 0) - baseline_results.get('threat_detection_rate', 0)
            }
        }
        
        if security_only_results:
            comparison['framework_vs_security_only'] = {
                'risk_reduction': framework_results.get('average_impact_score', 0) - security_only_results.get('average_impact_score', 0),
                'detection_improvement': framework_results.get('threat_detection_rate', 0) - security_only_results.get('threat_detection_rate', 0)
            }
        
        if education_only_results:
            comparison['framework_vs_education_only'] = {
                'risk_reduction': framework_results.get('average_impact_score', 0) - education_only_results.get('average_impact_score', 0),
                'detection_improvement': framework_results.get('threat_detection_rate', 0) - education_only_results.get('threat_detection_rate', 0)
            }
        
        return comparison
    
    def _is_threat_successful(self, result: Dict[str, Any]) -> bool:
        """Check if threat was successful"""
        if 'attack_successful' in result:
            return result['attack_successful']
        if 'infection_successful' in result:
            return result['infection_successful']
        if 'breach_occurred' in result:
            return result['breach_occurred']
        return False
    
    def _get_impact_score(self, result: Dict[str, Any]) -> float:
        """Get impact score from result"""
        return result.get('impact_score', 0.0)
    
    def _is_privacy_violation(self, result: Dict[str, Any]) -> bool:
        """Check if result represents privacy violation"""
        if result.get('scenario_type') == 'privacy':
            return result.get('breach_occurred', False)
        return False
    
    def save_results(self, results: Dict[str, Any], filename: str):
        """
        Save results to file
        
        Args:
            results: Results dictionary
            filename: Output filename
        """
        output_path = self.results_dir / filename
        with open(output_path, 'w') as f:
            json.dump(results, f, indent=2)
        print(f"Results saved to: {output_path}")
    
    def generate_report(self, metrics: Dict[str, Any], comparison: Dict[str, Any] = None) -> str:
        """
        Generate text report from metrics
        
        Args:
            metrics: Effectiveness metrics
            comparison: Comparison results (optional)
        
        Returns:
            Report string
        """
        report = "=" * 60 + "\n"
        report += "Framework Effectiveness Evaluation Report\n"
        report += "=" * 60 + "\n\n"
        
        report += "Effectiveness Metrics:\n"
        report += f"  Threat Detection Rate: {metrics.get('threat_detection_rate', 0)}%\n"
        report += f"  Risk Reduction: {metrics.get('risk_reduction_percentage', 0)}%\n"
        report += f"  Privacy Protection Rate: {metrics.get('privacy_protection_rate', 0)}%\n"
        report += f"  Average Impact Score: {metrics.get('average_impact_score', 0)}\n"
        report += f"  Total Scenarios: {metrics.get('total_scenarios', 0)}\n"
        report += f"  Detected Threats: {metrics.get('detected_threats', 0)}\n\n"
        
        if comparison:
            report += "Comparison Results:\n"
            if 'framework_vs_baseline' in comparison:
                vs_baseline = comparison['framework_vs_baseline']
                report += f"  vs Baseline - Risk Reduction: {vs_baseline.get('risk_reduction', 0):.2f}\n"
                report += f"  vs Baseline - Detection Improvement: {vs_baseline.get('detection_improvement', 0):.2f}%\n"
        
        report += "=" * 60 + "\n"
        
        return report
