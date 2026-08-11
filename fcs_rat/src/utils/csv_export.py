"""
CSV Export Module
Export simulation results to CSV format
"""

import csv
import json
from pathlib import Path
from typing import Dict, Any, List


class CSVExporter:
    """Export simulation results to CSV format"""
    
    def __init__(self):
        """Initialize CSV exporter"""
        pass
    
    def export_averaged_results(self, json_file_path: str, output_csv_path: str = None):
        """
        Export averaged results to CSV
        
        Args:
            json_file_path: Path to JSON results file
            output_csv_path: Output CSV file path (optional)
        """
        # Load JSON data
        with open(json_file_path, 'r') as f:
            data = json.load(f)
        
        if output_csv_path is None:
            output_csv_path = json_file_path.replace('.json', '.csv')
        
        # Extract averaged metrics
        averaged_metrics = data.get('averaged_metrics', {})
        
        # Prepare CSV data
        csv_rows = []
        
        # Header
        csv_rows.append([
            'Approach',
            'Detection Rate (%)',
            'Privacy Protection Rate (%)',
            'Average Impact Score',
            'Risk Reduction (%)',
            'Total Scenarios',
            'Detected Threats (avg)'
        ])
        
        # Data rows
        approach_names = {
            'baseline': 'Baseline (No Framework)',
            'koala_hero': 'KOALA Hero Toolkit',
            'maqsood_game': 'Maqsood & Chiasson Game',
            'security_tools': 'Security Tools Only',
            'full_framework': 'IFCF Framework (Full Integration)',
            'security_only': 'Security-Only (Generic)',
            'privacy_only': 'Privacy-Only (Generic)',
            'education_only': 'Education-Only (Generic)'
        }
        
        for approach_key, metrics in averaged_metrics.items():
            approach_name = approach_names.get(approach_key, approach_key)
            csv_rows.append([
                approach_name,
                f"{metrics.get('threat_detection_rate', 0):.2f}",
                f"{metrics.get('privacy_protection_rate', 0):.2f}",
                f"{metrics.get('average_impact_score', 0):.2f}",
                f"{metrics.get('risk_reduction_percentage', 0):.2f}",
                metrics.get('total_scenarios', 0),
                f"{metrics.get('detected_threats', 0):.2f}"
            ])
        
        # Write CSV
        with open(output_csv_path, 'w', newline='') as f:
            writer = csv.writer(f)
            writer.writerows(csv_rows)
        
        print(f"CSV exported to: {output_csv_path}")
        return output_csv_path
    
    def export_comparison_results(self, json_file_path: str, output_csv_path: str = None):
        """
        Export comparison results to CSV
        
        Args:
            json_file_path: Path to JSON results file
            output_csv_path: Output CSV file path (optional)
        """
        # Load JSON data
        with open(json_file_path, 'r') as f:
            data = json.load(f)
        
        if output_csv_path is None:
            output_csv_path = json_file_path.replace('.json', '_comparison.csv')
        
        # Extract comparison data
        comparison = data.get('comparison', {})
        averaged_metrics = data.get('averaged_metrics', {})
        
        # Prepare CSV data
        csv_rows = []
        
        # Header
        csv_rows.append([
            'Comparison',
            'Detection Improvement (%)',
            'Risk Reduction Improvement (%)',
            'Privacy Protection Improvement (%)'
        ])
        
        # Get IFCF metrics
        ifcf_metrics = averaged_metrics.get('full_framework', {})
        
        # Comparison rows
        comparisons = {
            'koala_hero': 'IFCF vs KOALA Hero',
            'maqsood_game': 'IFCF vs Maqsood Game',
            'security_tools': 'IFCF vs Security Tools',
            'baseline': 'IFCF vs Baseline'
        }
        
        for approach_key, comparison_name in comparisons.items():
            if approach_key in averaged_metrics:
                other_metrics = averaged_metrics[approach_key]
                
                detection_improvement = ifcf_metrics.get('threat_detection_rate', 0) - other_metrics.get('threat_detection_rate', 0)
                risk_improvement = ifcf_metrics.get('risk_reduction_percentage', 0) - other_metrics.get('risk_reduction_percentage', 0)
                privacy_improvement = ifcf_metrics.get('privacy_protection_rate', 0) - other_metrics.get('privacy_protection_rate', 0)
                
                csv_rows.append([
                    comparison_name,
                    f"{detection_improvement:.2f}",
                    f"{risk_improvement:.2f}",
                    f"{privacy_improvement:.2f}"
                ])
        
        # Write CSV
        with open(output_csv_path, 'w', newline='') as f:
            writer = csv.writer(f)
            writer.writerows(csv_rows)
        
        print(f"Comparison CSV exported to: {output_csv_path}")
        return output_csv_path
    
    def export_detailed_results(self, json_file_path: str, output_csv_path: str = None):
        """
        Export detailed scenario-by-scenario results to CSV
        
        Args:
            json_file_path: Path to JSON results file
            output_csv_path: Output CSV file path (optional)
        """
        # Load JSON data
        with open(json_file_path, 'r') as f:
            data = json.load(f)
        
        if output_csv_path is None:
            output_csv_path = json_file_path.replace('.json', '_detailed.csv')
        
        # Extract all iteration metrics
        all_iteration_metrics = data.get('all_iteration_metrics', {})
        
        # Prepare CSV data
        csv_rows = []
        
        # Header
        csv_rows.append([
            'Iteration',
            'Approach',
            'Detection Rate (%)',
            'Privacy Protection Rate (%)',
            'Average Impact Score',
            'Risk Reduction (%)',
            'Detected Threats'
        ])
        
        approach_names = {
            'baseline': 'Baseline',
            'koala_hero': 'KOALA Hero',
            'maqsood_game': 'Maqsood Game',
            'security_tools': 'Security Tools',
            'full_framework': 'IFCF Framework'
        }
        
        # Get all iterations
        iterations = set()
        for approach_metrics in all_iteration_metrics.values():
            iterations.update(approach_metrics.keys())
        
        iterations = sorted([int(i) for i in iterations])
        
        # Data rows
        for iteration in iterations:
            for approach_key, iteration_metrics in all_iteration_metrics.items():
                if str(iteration) in iteration_metrics:
                    metrics = iteration_metrics[str(iteration)]
                    approach_name = approach_names.get(approach_key, approach_key)
                    
                    csv_rows.append([
                        iteration,
                        approach_name,
                        f"{metrics.get('threat_detection_rate', 0):.2f}",
                        f"{metrics.get('privacy_protection_rate', 0):.2f}",
                        f"{metrics.get('average_impact_score', 0):.2f}",
                        f"{metrics.get('risk_reduction_percentage', 0):.2f}",
                        metrics.get('detected_threats', 0)
                    ])
        
        # Write CSV
        with open(output_csv_path, 'w', newline='') as f:
            writer = csv.writer(f)
            writer.writerows(csv_rows)
        
        print(f"Detailed CSV exported to: {output_csv_path}")
        return output_csv_path
