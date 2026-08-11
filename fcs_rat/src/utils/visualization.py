"""
Visualization Module
Generate charts and graphs from simulation results
"""

import json
import matplotlib
matplotlib.use('Agg')  # Use non-interactive backend
import matplotlib.pyplot as plt
import seaborn as sns
from pathlib import Path
from typing import Dict, Any, List
import numpy as np

# Set style
sns.set_style("whitegrid")
plt.rcParams['figure.figsize'] = (12, 8)
plt.rcParams['font.size'] = 11
plt.rcParams['axes.labelsize'] = 12
plt.rcParams['axes.titlesize'] = 14
plt.rcParams['xtick.labelsize'] = 10
plt.rcParams['ytick.labelsize'] = 10
plt.rcParams['legend.fontsize'] = 10


class ResultsVisualizer:
    """Generate visualizations from simulation results"""
    
    def __init__(self, output_dir: str = "results"):
        """
        Initialize visualizer
        
        Args:
            output_dir: Directory to save charts
        """
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(exist_ok=True)
    
    def create_all_visualizations(self, json_file_path: str):
        """
        Create all visualizations from results
        
        Args:
            json_file_path: Path to JSON results file
        """
        print("Creating visualizations...")
        
        # Load data
        with open(json_file_path, 'r') as f:
            data = json.load(f)
        
        # Check if it's averaged results or single run
        if 'averaged_metrics' in data:
            # Averaged results
            self.create_averaged_visualizations(data)
        else:
            # Single run results
            self.create_single_run_visualizations(data)
        
        print("  ✓ All visualizations created")
    
    def create_averaged_visualizations(self, data: Dict[str, Any]):
        """Create visualizations from averaged results"""
        averaged_metrics = data.get('averaged_metrics', {})
        
        # Create charts
        self.create_risk_comparison_chart(averaged_metrics, 'averaged')
        self.create_effectiveness_metrics_chart(averaged_metrics, 'averaged')
        self.create_detection_rate_chart(averaged_metrics, 'averaged')
        self.create_comparison_chart(averaged_metrics, 'averaged')
        self.create_privacy_protection_chart(averaged_metrics, 'averaged')
        self.create_impact_score_chart(averaged_metrics, 'averaged')
    
    def create_single_run_visualizations(self, data: Dict[str, Any]):
        """Create visualizations from single run results"""
        metrics_by_approach = data.get('metrics_by_approach', {})
        
        # Create charts
        self.create_risk_comparison_chart(metrics_by_approach, 'single')
        self.create_effectiveness_metrics_chart(metrics_by_approach, 'single')
        self.create_detection_rate_chart(metrics_by_approach, 'single')
        self.create_comparison_chart(metrics_by_approach, 'single')
    
    def create_risk_comparison_chart(self, metrics: Dict[str, Any], suffix: str = ''):
        """Create risk comparison chart"""
        fig, ax = plt.subplots(figsize=(12, 7))
        
        approach_names = {
            'baseline': 'Baseline',
            'koala_hero': 'KOALA Hero',
            'maqsood_game': 'Maqsood Game',
            'security_tools': 'Security Tools',
            'full_framework': 'IFCF Framework',
            'security_only': 'Security-Only',
            'privacy_only': 'Privacy-Only',
            'education_only': 'Education-Only'
        }
        
        approaches = []
        impact_scores = []
        colors = []
        
        # Sort by impact score
        sorted_metrics = sorted(
            metrics.items(),
            key=lambda x: x[1].get('average_impact_score', 0)
        )
        
        for approach_key, metric in sorted_metrics:
            approach_name = approach_names.get(approach_key, approach_key)
            impact = metric.get('average_impact_score', 0)
            
            approaches.append(approach_name)
            impact_scores.append(impact)
            
            # Color coding
            if approach_key == 'full_framework':
                colors.append('#2E7D32')  # Green for IFCF
            elif approach_key == 'baseline':
                colors.append('#D32F2F')  # Red for baseline
            else:
                colors.append('#1976D2')  # Blue for others
        
        bars = ax.barh(approaches, impact_scores, color=colors, alpha=0.8, edgecolor='black', linewidth=1.5)
        
        # Add value labels
        for i, (bar, score) in enumerate(zip(bars, impact_scores)):
            ax.text(score + 0.5, i, f'{score:.2f}', va='center', fontweight='bold')
        
        ax.set_xlabel('Average Impact Score', fontweight='bold')
        ax.set_ylabel('Approach', fontweight='bold')
        ax.set_title('Risk Comparison: Average Impact Score by Approach', fontweight='bold', pad=20)
        ax.grid(axis='x', alpha=0.3)
        
        # Add legend
        from matplotlib.patches import Patch
        legend_elements = [
            Patch(facecolor='#2E7D32', label='IFCF Framework'),
            Patch(facecolor='#1976D2', label='Other Solutions'),
            Patch(facecolor='#D32F2F', label='Baseline')
        ]
        ax.legend(handles=legend_elements, loc='lower right')
        
        plt.tight_layout()
        filename = self.output_dir / f'risk_comparison_{suffix}.png'
        plt.savefig(filename, dpi=300, bbox_inches='tight')
        plt.close()
        print(f"  ✓ Risk comparison chart created: {filename}")
    
    def create_effectiveness_metrics_chart(self, metrics: Dict[str, Any], suffix: str = ''):
        """Create effectiveness metrics chart"""
        fig, axes = plt.subplots(2, 2, figsize=(14, 10))
        fig.suptitle('Effectiveness Metrics Comparison', fontsize=16, fontweight='bold', y=0.995)
        
        approach_names = {
            'baseline': 'Baseline',
            'koala_hero': 'KOALA Hero',
            'maqsood_game': 'Maqsood Game',
            'security_tools': 'Security Tools',
            'full_framework': 'IFCF Framework'
        }
        
        # Filter to main approaches
        main_approaches = ['baseline', 'koala_hero', 'maqsood_game', 'security_tools', 'full_framework']
        filtered_metrics = {k: v for k, v in metrics.items() if k in main_approaches}
        
        approaches = [approach_names.get(k, k) for k in filtered_metrics.keys()]
        
        # 1. Detection Rate
        ax1 = axes[0, 0]
        detection_rates = [m.get('threat_detection_rate', 0) for m in filtered_metrics.values()]
        colors1 = ['#D32F2F' if k == 'baseline' else '#2E7D32' if k == 'full_framework' else '#1976D2' 
                   for k in filtered_metrics.keys()]
        bars1 = ax1.bar(approaches, detection_rates, color=colors1, alpha=0.8, edgecolor='black', linewidth=1.5)
        ax1.set_ylabel('Detection Rate (%)', fontweight='bold')
        ax1.set_title('Threat Detection Rate', fontweight='bold')
        ax1.set_ylim([0, 105])
        ax1.grid(axis='y', alpha=0.3)
        for bar, rate in zip(bars1, detection_rates):
            ax1.text(bar.get_x() + bar.get_width()/2, rate + 1, f'{rate:.1f}%', 
                    ha='center', va='bottom', fontweight='bold')
        plt.setp(ax1.xaxis.get_majorticklabels(), rotation=45, ha='right')
        
        # 2. Privacy Protection Rate
        ax2 = axes[0, 1]
        privacy_rates = [m.get('privacy_protection_rate', 0) for m in filtered_metrics.values()]
        colors2 = ['#D32F2F' if k == 'baseline' else '#2E7D32' if k == 'full_framework' else '#1976D2' 
                   for k in filtered_metrics.keys()]
        bars2 = ax2.bar(approaches, privacy_rates, color=colors2, alpha=0.8, edgecolor='black', linewidth=1.5)
        ax2.set_ylabel('Protection Rate (%)', fontweight='bold')
        ax2.set_title('Privacy Protection Rate', fontweight='bold')
        ax2.set_ylim([0, 105])
        ax2.grid(axis='y', alpha=0.3)
        for bar, rate in zip(bars2, privacy_rates):
            ax2.text(bar.get_x() + bar.get_width()/2, rate + 1, f'{rate:.1f}%', 
                    ha='center', va='bottom', fontweight='bold')
        plt.setp(ax2.xaxis.get_majorticklabels(), rotation=45, ha='right')
        
        # 3. Average Impact Score
        ax3 = axes[1, 0]
        impact_scores = [m.get('average_impact_score', 0) for m in filtered_metrics.values()]
        colors3 = ['#D32F2F' if k == 'baseline' else '#2E7D32' if k == 'full_framework' else '#1976D2' 
                   for k in filtered_metrics.keys()]
        bars3 = ax3.bar(approaches, impact_scores, color=colors3, alpha=0.8, edgecolor='black', linewidth=1.5)
        ax3.set_ylabel('Impact Score', fontweight='bold')
        ax3.set_title('Average Impact Score', fontweight='bold')
        ax3.grid(axis='y', alpha=0.3)
        for bar, score in zip(bars3, impact_scores):
            ax3.text(bar.get_x() + bar.get_width()/2, score + 0.3, f'{score:.2f}', 
                    ha='center', va='bottom', fontweight='bold')
        plt.setp(ax3.xaxis.get_majorticklabels(), rotation=45, ha='right')
        
        # 4. Risk Reduction
        ax4 = axes[1, 1]
        risk_reductions = [m.get('risk_reduction_percentage', 0) for m in filtered_metrics.values()]
        colors4 = ['#D32F2F' if k == 'baseline' else '#2E7D32' if k == 'full_framework' else '#1976D2' 
                   for k in filtered_metrics.keys()]
        bars4 = ax4.bar(approaches, risk_reductions, color=colors4, alpha=0.8, edgecolor='black', linewidth=1.5)
        ax4.set_ylabel('Risk Reduction (%)', fontweight='bold')
        ax4.set_title('Risk Reduction Percentage', fontweight='bold')
        ax4.grid(axis='y', alpha=0.3)
        for bar, reduction in zip(bars4, risk_reductions):
            ax4.text(bar.get_x() + bar.get_width()/2, reduction + 0.5, f'{reduction:.1f}%', 
                    ha='center', va='bottom', fontweight='bold')
        plt.setp(ax4.xaxis.get_majorticklabels(), rotation=45, ha='right')
        
        plt.tight_layout()
        filename = self.output_dir / f'effectiveness_metrics_{suffix}.png'
        plt.savefig(filename, dpi=300, bbox_inches='tight')
        plt.close()
        print(f"  ✓ Effectiveness metrics chart created: {filename}")
    
    def create_detection_rate_chart(self, metrics: Dict[str, Any], suffix: str = ''):
        """Create detection rate comparison chart"""
        fig, ax = plt.subplots(figsize=(10, 6))
        
        approach_names = {
            'baseline': 'Baseline',
            'koala_hero': 'KOALA Hero',
            'maqsood_game': 'Maqsood Game',
            'security_tools': 'Security Tools',
            'full_framework': 'IFCF Framework'
        }
        
        # Filter to main approaches
        main_approaches = ['baseline', 'koala_hero', 'maqsood_game', 'security_tools', 'full_framework']
        filtered_metrics = {k: v for k, v in metrics.items() if k in main_approaches}
        
        approaches = [approach_names.get(k, k) for k in filtered_metrics.keys()]
        detection_rates = [m.get('threat_detection_rate', 0) for m in filtered_metrics.values()]
        
        # Sort by detection rate
        sorted_data = sorted(zip(approaches, detection_rates), key=lambda x: x[1], reverse=True)
        approaches, detection_rates = zip(*sorted_data)
        
        colors = ['#2E7D32' if 'IFCF' in a else '#D32F2F' if 'Baseline' in a else '#1976D2' for a in approaches]
        
        bars = ax.bar(approaches, detection_rates, color=colors, alpha=0.8, edgecolor='black', linewidth=1.5)
        
        # Add value labels
        for bar, rate in zip(bars, detection_rates):
            ax.text(bar.get_x() + bar.get_width()/2, rate + 1, f'{rate:.2f}%', 
                   ha='center', va='bottom', fontweight='bold')
        
        ax.set_ylabel('Detection Rate (%)', fontweight='bold')
        ax.set_xlabel('Approach', fontweight='bold')
        ax.set_title('Threat Detection Rate Comparison', fontweight='bold', pad=15)
        ax.set_ylim([0, 105])
        ax.grid(axis='y', alpha=0.3)
        
        plt.setp(ax.xaxis.get_majorticklabels(), rotation=45, ha='right')
        plt.tight_layout()
        filename = self.output_dir / f'detection_rate_{suffix}.png'
        plt.savefig(filename, dpi=300, bbox_inches='tight')
        plt.close()
        print(f"  ✓ Detection rate chart created: {filename}")
    
    def create_comparison_chart(self, metrics: Dict[str, Any], suffix: str = ''):
        """Create comparison chart showing IFCF vs others"""
        fig, ax = plt.subplots(figsize=(12, 7))
        
        ifcf_metrics = metrics.get('full_framework', {})
        if not ifcf_metrics:
            return
        
        comparisons = []
        detection_improvements = []
        risk_improvements = []
        
        comparison_targets = {
            'koala_hero': 'KOALA Hero',
            'maqsood_game': 'Maqsood Game',
            'security_tools': 'Security Tools',
            'baseline': 'Baseline'
        }
        
        for target_key, target_name in comparison_targets.items():
            if target_key in metrics:
                target_metrics = metrics[target_key]
                
                detection_improvement = ifcf_metrics.get('threat_detection_rate', 0) - target_metrics.get('threat_detection_rate', 0)
                risk_improvement = ifcf_metrics.get('risk_reduction_percentage', 0) - target_metrics.get('risk_reduction_percentage', 0)
                
                comparisons.append(f"IFCF vs {target_name}")
                detection_improvements.append(detection_improvement)
                risk_improvements.append(risk_improvement)
        
        x = np.arange(len(comparisons))
        width = 0.35
        
        bars1 = ax.bar(x - width/2, detection_improvements, width, label='Detection Improvement (%)', 
                      color='#2E7D32', alpha=0.8, edgecolor='black', linewidth=1.5)
        bars2 = ax.bar(x + width/2, risk_improvements, width, label='Risk Reduction Improvement (%)', 
                      color='#1976D2', alpha=0.8, edgecolor='black', linewidth=1.5)
        
        # Add value labels
        for bars in [bars1, bars2]:
            for bar in bars:
                height = bar.get_height()
                ax.text(bar.get_x() + bar.get_width()/2., height + (0.5 if height >= 0 else -1.5),
                       f'{height:.2f}%', ha='center', va='bottom' if height >= 0 else 'top', fontweight='bold')
        
        ax.set_ylabel('Improvement (%)', fontweight='bold')
        ax.set_xlabel('Comparison', fontweight='bold')
        ax.set_title('IFCF Framework: Improvements Over Other Approaches', fontweight='bold', pad=15)
        ax.set_xticks(x)
        ax.set_xticklabels(comparisons, rotation=15, ha='right')
        ax.legend()
        ax.grid(axis='y', alpha=0.3)
        ax.axhline(y=0, color='black', linestyle='-', linewidth=0.8)
        
        plt.tight_layout()
        filename = self.output_dir / f'comparison_chart_{suffix}.png'
        plt.savefig(filename, dpi=300, bbox_inches='tight')
        plt.close()
        print(f"  ✓ Comparison chart created: {filename}")
    
    def create_privacy_protection_chart(self, metrics: Dict[str, Any], suffix: str = ''):
        """Create privacy protection comparison chart"""
        fig, ax = plt.subplots(figsize=(10, 6))
        
        approach_names = {
            'baseline': 'Baseline',
            'koala_hero': 'KOALA Hero',
            'maqsood_game': 'Maqsood Game',
            'security_tools': 'Security Tools',
            'full_framework': 'IFCF Framework'
        }
        
        main_approaches = ['baseline', 'koala_hero', 'maqsood_game', 'security_tools', 'full_framework']
        filtered_metrics = {k: v for k, v in metrics.items() if k in main_approaches}
        
        approaches = [approach_names.get(k, k) for k in filtered_metrics.keys()]
        privacy_rates = [m.get('privacy_protection_rate', 0) for m in filtered_metrics.values()]
        
        # Sort by privacy rate
        sorted_data = sorted(zip(approaches, privacy_rates), key=lambda x: x[1], reverse=True)
        approaches, privacy_rates = zip(*sorted_data)
        
        colors = ['#2E7D32' if 'IFCF' in a else '#D32F2F' if 'Baseline' in a else '#1976D2' for a in approaches]
        
        bars = ax.bar(approaches, privacy_rates, color=colors, alpha=0.8, edgecolor='black', linewidth=1.5)
        
        # Add value labels
        for bar, rate in zip(bars, privacy_rates):
            ax.text(bar.get_x() + bar.get_width()/2, rate + 0.5, f'{rate:.2f}%', 
                   ha='center', va='bottom', fontweight='bold')
        
        ax.set_ylabel('Privacy Protection Rate (%)', fontweight='bold')
        ax.set_xlabel('Approach', fontweight='bold')
        ax.set_title('Privacy Protection Rate Comparison', fontweight='bold', pad=15)
        ax.set_ylim([0, 105])
        ax.grid(axis='y', alpha=0.3)
        
        plt.setp(ax.xaxis.get_majorticklabels(), rotation=45, ha='right')
        plt.tight_layout()
        filename = self.output_dir / f'privacy_protection_{suffix}.png'
        plt.savefig(filename, dpi=300, bbox_inches='tight')
        plt.close()
        print(f"  ✓ Privacy protection chart created: {filename}")
    
    def create_impact_score_chart(self, metrics: Dict[str, Any], suffix: str = ''):
        """Create impact score comparison chart"""
        fig, ax = plt.subplots(figsize=(10, 6))
        
        approach_names = {
            'baseline': 'Baseline',
            'koala_hero': 'KOALA Hero',
            'maqsood_game': 'Maqsood Game',
            'security_tools': 'Security Tools',
            'full_framework': 'IFCF Framework'
        }
        
        main_approaches = ['baseline', 'koala_hero', 'maqsood_game', 'security_tools', 'full_framework']
        filtered_metrics = {k: v for k, v in metrics.items() if k in main_approaches}
        
        approaches = [approach_names.get(k, k) for k in filtered_metrics.keys()]
        impact_scores = [m.get('average_impact_score', 0) for m in filtered_metrics.values()]
        
        # Sort by impact score (ascending - lower is better)
        sorted_data = sorted(zip(approaches, impact_scores), key=lambda x: x[1])
        approaches, impact_scores = zip(*sorted_data)
        
        colors = ['#2E7D32' if 'IFCF' in a else '#D32F2F' if 'Baseline' in a else '#1976D2' for a in approaches]
        
        bars = ax.bar(approaches, impact_scores, color=colors, alpha=0.8, edgecolor='black', linewidth=1.5)
        
        # Add value labels
        for bar, score in zip(bars, impact_scores):
            ax.text(bar.get_x() + bar.get_width()/2, score + 0.3, f'{score:.2f}', 
                   ha='center', va='bottom', fontweight='bold')
        
        ax.set_ylabel('Average Impact Score', fontweight='bold')
        ax.set_xlabel('Approach', fontweight='bold')
        ax.set_title('Average Impact Score Comparison (Lower is Better)', fontweight='bold', pad=15)
        ax.grid(axis='y', alpha=0.3)
        
        plt.setp(ax.xaxis.get_majorticklabels(), rotation=45, ha='right')
        plt.tight_layout()
        filename = self.output_dir / f'impact_score_{suffix}.png'
        plt.savefig(filename, dpi=300, bbox_inches='tight')
        plt.close()
        print(f"  ✓ Impact score chart created: {filename}")
