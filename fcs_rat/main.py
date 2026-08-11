"""
Main Entry Point for FCS-RAT
Family Cybersecurity Threat Simulation and Risk Assessment Tool
"""

import argparse
import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent / "src"))

from src.modules import (
    ThreatSimulationModule,
    RiskAssessmentModule,
    EvaluationModule,
    FamilyContextModule,
    GCCAdaptationModule
)
from src.modules.competitive_solutions import CompetitiveSolutionsModule


def run_simulation(
    scenario_id: str = None,
    family_id: str = "family_001",
    framework_enabled: bool = True,
    run_all: bool = False,
    compare_approaches: bool = True
):
    """
    Run threat simulation
    
    Args:
        scenario_id: Specific scenario ID to run
        family_id: Family identifier
        framework_enabled: Whether framework is enabled
        run_all: Run all scenarios
    """
    print("=" * 60)
    print("Family Cybersecurity Threat Simulation and Risk Assessment Tool")
    print("=" * 60)
    print()
    
    # Initialize modules
    print("Initializing modules...")
    family_context = FamilyContextModule()
    threat_simulation = ThreatSimulationModule(family_context=family_context)
    risk_assessment = RiskAssessmentModule(family_context=family_context)
    evaluation = EvaluationModule()
    gcc_adaptation = GCCAdaptationModule()
    competitive_solutions = CompetitiveSolutionsModule()
    
    # Get family
    family = family_context.get_family(family_id)
    if not family:
        print(f"Error: Family {family_id} not found")
        return
    
    print(f"Family: {family.family_name} ({family_id})")
    print(f"Framework Enabled: {framework_enabled}")
    print()
    
    # Get scenarios to run
    if run_all:
        scenarios_to_run = threat_simulation.get_available_scenarios()
    elif scenario_id:
        if scenario_id in threat_simulation.get_available_scenarios():
            scenarios_to_run = [scenario_id]
        else:
            print(f"Error: Scenario {scenario_id} not found")
            return
    else:
        # Default: run all scenarios
        scenarios_to_run = threat_simulation.get_available_scenarios()
    
    print(f"Running {len(scenarios_to_run)} scenario(s)...")
    print()
    
    # Run simulations with different approaches
    approaches = {
        "baseline": {"enabled": False, "mode": "none", "name": "Baseline (No Framework)"},
        "koala_hero": {"enabled": True, "mode": "koala_hero", "name": "KOALA Hero Toolkit (Wang et al., 2024)"},
        "maqsood_game": {"enabled": True, "mode": "maqsood_game", "name": "Maqsood & Chiasson Game (2021)"},
        "security_tools": {"enabled": True, "mode": "security_tools", "name": "Security Tools Only"},
        "full_framework": {"enabled": True, "mode": "full", "name": "IFCF Framework (Full Integration)"}
    }
    
    # Add generic approaches if compare_approaches includes them
    if compare_approaches:
        approaches.update({
            "security_only": {"enabled": True, "mode": "security_only", "name": "Security-Only (Generic)"},
            "privacy_only": {"enabled": True, "mode": "privacy_only", "name": "Privacy-Only (Generic)"},
            "education_only": {"enabled": True, "mode": "education_only", "name": "Education-Only (Generic)"}
        })
    
    all_results = {}
    
    for approach_key, approach_config in approaches.items():
        all_results[approach_key] = []
        
        if not compare_approaches and approach_key != "baseline" and approach_key != "full_framework":
            continue  # Skip if not comparing all approaches
        
        print(f"\n{'='*60}")
        print(f"Running: {approach_config['name']}")
        print(f"{'='*60}")
        
        for scenario_id in scenarios_to_run:
            print(f"\nScenario: {scenario_id}")
            print("-" * 60)
            
            # Run scenario with this approach
            result = threat_simulation.run_scenario(
                scenario_id=scenario_id,
                family_id=family_id,
                framework_enabled=approach_config['enabled'],
                framework_mode=approach_config['mode']
            )
            
            # Apply GCC adaptations if applicable
            if gcc_adaptation.is_gcc_context(family.gcc_context):
                result = gcc_adaptation.apply_gcc_adaptations(result, family.gcc_context)
            
            all_results[approach_key].append(result)
            
            # Print results
            threat_successful = (
                result.get('attack_successful') or 
                result.get('infection_successful') or 
                result.get('breach_occurred', False)
            )
            print(f"  Threat Successful: {threat_successful}")
            print(f"  Impact Score: {result.get('impact_score', 0)}")
    
    # Use results for comparison
    results_with_framework = all_results.get('full_framework', [])
    results_without_framework = all_results.get('baseline', [])
    
    # Calculate effectiveness metrics
    print("=" * 60)
    print("Effectiveness Evaluation")
    print("=" * 60)
    print()
    
    metrics_with = evaluation.calculate_effectiveness_metrics(
        scenario_results=results_with_framework,
        baseline_results=results_without_framework
    )
    
    metrics_without = evaluation.calculate_effectiveness_metrics(
        scenario_results=results_without_framework
    )
    
    # Print metrics
    print("Metrics (With Framework):")
    for key, value in metrics_with.items():
        print(f"  {key}: {value}")
    print()
    
    # Calculate metrics for all approaches
    all_metrics = {}
    for approach_key, results in all_results.items():
        if results:
            metrics = evaluation.calculate_effectiveness_metrics(
                scenario_results=results,
                baseline_results=all_results.get('baseline', [])
            )
            all_metrics[approach_key] = metrics
    
    # Comparison with all approaches
    comparison = {}
    if compare_approaches and all_metrics:
        framework_metrics = all_metrics.get('full_framework', {})
        baseline_metrics = all_metrics.get('baseline', {})
        
        comparison['framework_vs_baseline'] = {
            'risk_reduction': framework_metrics.get('average_impact_score', 0) - baseline_metrics.get('average_impact_score', 0),
            'detection_improvement': framework_metrics.get('threat_detection_rate', 0) - baseline_metrics.get('threat_detection_rate', 0)
        }
        
        # Compare with competitive solutions
        if 'koala_hero' in all_metrics:
            koala_metrics = all_metrics['koala_hero']
            comparison['framework_vs_koala_hero'] = {
                'risk_reduction': framework_metrics.get('average_impact_score', 0) - koala_metrics.get('average_impact_score', 0),
                'detection_improvement': framework_metrics.get('threat_detection_rate', 0) - koala_metrics.get('threat_detection_rate', 0)
            }
        
        if 'maqsood_game' in all_metrics:
            maqsood_metrics = all_metrics['maqsood_game']
            comparison['framework_vs_maqsood_game'] = {
                'risk_reduction': framework_metrics.get('average_impact_score', 0) - maqsood_metrics.get('average_impact_score', 0),
                'detection_improvement': framework_metrics.get('threat_detection_rate', 0) - maqsood_metrics.get('threat_detection_rate', 0)
            }
        
        if 'security_tools' in all_metrics:
            security_metrics = all_metrics['security_tools']
            comparison['framework_vs_security_tools'] = {
                'risk_reduction': framework_metrics.get('average_impact_score', 0) - security_metrics.get('average_impact_score', 0),
                'detection_improvement': framework_metrics.get('threat_detection_rate', 0) - security_metrics.get('threat_detection_rate', 0)
            }
        
        # Generic approaches (if included)
        if 'security_only' in all_metrics:
            security_metrics = all_metrics['security_only']
            comparison['framework_vs_security_only'] = {
                'risk_reduction': framework_metrics.get('average_impact_score', 0) - security_metrics.get('average_impact_score', 0),
                'detection_improvement': framework_metrics.get('threat_detection_rate', 0) - security_metrics.get('threat_detection_rate', 0)
            }
        
        if 'privacy_only' in all_metrics:
            privacy_metrics = all_metrics['privacy_only']
            comparison['framework_vs_privacy_only'] = {
                'risk_reduction': framework_metrics.get('average_impact_score', 0) - privacy_metrics.get('average_impact_score', 0),
                'detection_improvement': framework_metrics.get('threat_detection_rate', 0) - privacy_metrics.get('threat_detection_rate', 0)
            }
        
        if 'education_only' in all_metrics:
            education_metrics = all_metrics['education_only']
            comparison['framework_vs_education_only'] = {
                'risk_reduction': framework_metrics.get('average_impact_score', 0) - education_metrics.get('average_impact_score', 0),
                'detection_improvement': framework_metrics.get('threat_detection_rate', 0) - education_metrics.get('threat_detection_rate', 0)
            }
    
    print("\n" + "=" * 60)
    print("Comparison Results")
    print("=" * 60)
    print()
    
    if compare_approaches and all_metrics:
        print("Metrics Comparison:")
        print(f"{'Approach':<40} {'Detection Rate':<18} {'Avg Impact':<15} {'Risk Reduction':<15}")
        print("-" * 88)
        
        # Sort by detection rate (best first)
        sorted_approaches = sorted(
            all_metrics.items(),
            key=lambda x: x[1].get('threat_detection_rate', 0),
            reverse=True
        )
        
        for approach_key, metrics in sorted_approaches:
            approach_name = approaches[approach_key]['name']
            detection = metrics.get('threat_detection_rate', 0)
            impact = metrics.get('average_impact_score', 0)
            reduction = metrics.get('risk_reduction_percentage', 0)
            marker = " ⭐" if approach_key == "full_framework" else ""
            print(f"{approach_name:<40} {detection:>15.2f}% {impact:>12.2f} {reduction:>12.2f}%{marker}")
        
        print("\n" + "=" * 60)
        print("Comparison with Existing Solutions from Literature")
        print("=" * 60)
        print()
        
        framework_metrics = all_metrics.get('full_framework', {})
        
        # Compare with KOALA Hero
        if 'koala_hero' in all_metrics:
            koala_metrics = all_metrics['koala_hero']
            print("IFCF vs KOALA Hero Toolkit:")
            print(f"  Detection Improvement: {framework_metrics.get('threat_detection_rate', 0) - koala_metrics.get('threat_detection_rate', 0):.2f}%")
            print(f"  Risk Reduction Improvement: {framework_metrics.get('risk_reduction_percentage', 0) - koala_metrics.get('risk_reduction_percentage', 0):.2f}%")
            print(f"  Privacy Protection Improvement: {framework_metrics.get('privacy_protection_rate', 0) - koala_metrics.get('privacy_protection_rate', 0):.2f}%")
            print()
        
        # Compare with Maqsood Game
        if 'maqsood_game' in all_metrics:
            maqsood_metrics = all_metrics['maqsood_game']
            print("IFCF vs Maqsood & Chiasson Game:")
            print(f"  Detection Improvement: {framework_metrics.get('threat_detection_rate', 0) - maqsood_metrics.get('threat_detection_rate', 0):.2f}%")
            print(f"  Risk Reduction Improvement: {framework_metrics.get('risk_reduction_percentage', 0) - maqsood_metrics.get('risk_reduction_percentage', 0):.2f}%")
            print(f"  Privacy Protection Improvement: {framework_metrics.get('privacy_protection_rate', 0) - maqsood_metrics.get('privacy_protection_rate', 0):.2f}%")
            print()
        
        # Compare with Security Tools
        if 'security_tools' in all_metrics:
            security_metrics = all_metrics['security_tools']
            print("IFCF vs Security Tools Only:")
            print(f"  Detection Improvement: {framework_metrics.get('threat_detection_rate', 0) - security_metrics.get('threat_detection_rate', 0):.2f}%")
            print(f"  Risk Reduction Improvement: {framework_metrics.get('risk_reduction_percentage', 0) - security_metrics.get('risk_reduction_percentage', 0):.2f}%")
            print(f"  Privacy Protection Improvement: {framework_metrics.get('privacy_protection_rate', 0) - security_metrics.get('privacy_protection_rate', 0):.2f}%")
            print()
        
        print("\nDetailed Comparisons:")
        for comp_key, comp_data in comparison.items():
            print(f"\n  {comp_key.replace('_', ' ').title()}:")
            print(f"    Risk Reduction: {comp_data.get('risk_reduction', 0):.2f} points")
            print(f"    Detection Improvement: {comp_data.get('detection_improvement', 0):.2f}%")
    else:
        # Original comparison
        if 'framework_vs_baseline' in comparison:
            vs_baseline = comparison['framework_vs_baseline']
            print(f"  Risk Reduction: {vs_baseline.get('risk_reduction', 0):.2f}")
            print(f"  Detection Improvement: {vs_baseline.get('detection_improvement', 0):.2f}%")
    print()
    
    # Generate and save report
    report = evaluation.generate_report(metrics_with, comparison)
    print(report)
    
    # Save results
    results_data = {
        'family_id': family_id,
        'framework_enabled': framework_enabled,
        'scenarios_run': scenarios_to_run,
        'compare_approaches': compare_approaches,
        'results_by_approach': all_results,
        'metrics_by_approach': all_metrics if compare_approaches else {},
        'results_with_framework': results_with_framework,
        'results_without_framework': results_without_framework,
        'metrics': metrics_with,
        'comparison': comparison
    }
    
    evaluation.save_results(results_data, 'simulation_results.json')
    
    # Generate visualizations
    print("=" * 60)
    print("Generating Visualizations")
    print("=" * 60)
    print()
    
    try:
        from src.utils.visualization import ResultsVisualizer
        visualizer = ResultsVisualizer()
        visualizer.create_all_visualizations('results/simulation_results.json')
    except ImportError:
        print("Visualization module not available. Install matplotlib and seaborn.")
    except Exception as e:
        print(f"Error generating visualizations: {e}")
    
    print("\nSimulation completed successfully!")
    print(f"Results saved to: results/simulation_results.json")


def main():
    """Main entry point"""
    parser = argparse.ArgumentParser(
        description='Family Cybersecurity Threat Simulation and Risk Assessment Tool'
    )
    parser.add_argument(
        '--scenario',
        type=str,
        help='Specific scenario ID to run'
    )
    parser.add_argument(
        '--family',
        type=str,
        default='family_001',
        help='Family ID (default: family_001)'
    )
    parser.add_argument(
        '--no-framework',
        action='store_true',
        help='Run without framework (baseline only)'
    )
    parser.add_argument(
        '--all',
        action='store_true',
        help='Run all scenarios'
    )
    parser.add_argument(
        '--compare',
        action='store_true',
        default=True,
        help='Compare with competitive approaches (default: True)'
    )
    parser.add_argument(
        '--no-compare',
        action='store_false',
        dest='compare',
        help='Skip comparison with competitive approaches'
    )
    
    args = parser.parse_args()
    
    run_simulation(
        scenario_id=args.scenario,
        family_id=args.family,
        framework_enabled=not args.no_framework,
        run_all=args.all or not args.scenario,
        compare_approaches=args.compare
    )


if __name__ == "__main__":
    main()
