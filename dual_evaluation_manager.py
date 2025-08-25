"""
Dual evaluation manager for processing results from two identical runs.
Calculates diversity between runs and averages other metrics.
"""

import json
import time
from datetime import datetime
from pathlib import Path
from typing import Dict, Any, List, Tuple

from dual_diversity_evaluator import DualDiversityEvaluator
from evaluation_manager import EvaluationManager
import logging


class DualEvaluationManager:
    """Manages evaluation of dual runs with diversity calculation and metric averaging."""
    
    def __init__(self):
        """Initialize the dual evaluation manager with required evaluators."""
        try:
            self.diversity_evaluator = DualDiversityEvaluator()
            self.evaluation_manager = EvaluationManager()
            self.logger = logging.getLogger(__name__)
        except Exception as e:
            print(f"Warning: Failed to initialize evaluators: {e}")
            self.diversity_evaluator = None
            self.evaluation_manager = None
    
    def evaluate_dual_runs(self, first_run: Dict[str, Any], second_run: Dict[str, Any],
                          proposition: str) -> Dict[str, Any]:
        """
        Evaluate dual runs with diversity calculation and metric averaging.
        
        Args:
            first_run: Results from first run
            second_run: Results from second run
            proposition: The proposition used
            
        Returns:
            Complete dual-run evaluation results
        """
        start_time = time.time()
        
        evaluation_results = {
            "evaluation_timestamp": datetime.now().isoformat(),
            "proposition": proposition,
            "evaluation_type": "dual_run",
            "dual_run_metadata": {
                "first_run_timestamp": first_run.get("timestamp"),
                "second_run_timestamp": second_run.get("timestamp"),
                "first_run_execution_time": first_run.get("execution_time"),
                "second_run_execution_time": second_run.get("execution_time")
            }
        }
        
        # 1. Calculate diversity between runs
        diversity_results = self._calculate_inter_run_diversity(first_run, second_run)
        evaluation_results["diversity_between_runs"] = diversity_results
        
        # 2. Evaluate individual runs
        individual_evaluations = self._evaluate_individual_runs(first_run, second_run)
        evaluation_results["individual_run_evaluations"] = individual_evaluations
        
        # 3. Calculate averaged metrics
        averaged_metrics = self._calculate_averaged_metrics(individual_evaluations)
        evaluation_results["averaged_metrics"] = averaged_metrics
        
        # 4. Add evaluation metadata
        evaluation_results["evaluation_metadata"] = {
            "total_evaluation_time": time.time() - start_time,
            "diversity_evaluator_available": self.diversity_evaluator is not None,
            "evaluation_manager_available": self.evaluation_manager is not None
        }
        
        return evaluation_results
    
    def _calculate_inter_run_diversity(self, first_run: Dict[str, Any], 
                                     second_run: Dict[str, Any]) -> Dict[str, Any]:
        """Calculate diversity metrics between two runs."""
        if not self.diversity_evaluator:
            return {"error": "Diversity evaluator not available"}
        
        try:
            # Extract synthesis texts
            first_synthesis = first_run["synthesis_result"].get("final_synthesis", "")
            second_synthesis = second_run["synthesis_result"].get("final_synthesis", "")
            
            # Extract individual arguments
            first_args = self._extract_arguments_from_run(first_run)
            second_args = self._extract_arguments_from_run(second_run)
            
            # Calculate comprehensive diversity
            diversity_result = self.diversity_evaluator.evaluate_dual_run_diversity(
                first_synthesis, second_synthesis, first_args, second_args
            )
            
            return diversity_result
            
        except Exception as e:
            return {"error": f"Failed to calculate inter-run diversity: {e}"}
    
    def _extract_arguments_from_run(self, run: Dict[str, Any]) -> List[str]:
        """Extract individual arguments from a run result."""
        arguments = []
        for agent_result in run["generation_result"].get("agent_arguments", []):
            if agent_result.get("argument") and agent_result["argument"].get("final_argument"):
                arguments.append(agent_result["argument"]["final_argument"])
        return arguments
    
    def _evaluate_individual_runs(self, first_run: Dict[str, Any], 
                                second_run: Dict[str, Any]) -> Dict[str, Any]:
        """Evaluate each run individually using the existing evaluation manager."""
        if not self.evaluation_manager:
            return {"error": "Evaluation manager not available"}
        
        try:
            # Evaluate first run
            first_evaluation = self.evaluation_manager.evaluate_synthesis_result(
                first_run["synthesis_result"], 
                first_run["generation_result"]
            )
            
            # Evaluate second run
            second_evaluation = self.evaluation_manager.evaluate_synthesis_result(
                second_run["synthesis_result"],
                second_run["generation_result"] 
            )
            
            return {
                "first_run": first_evaluation,
                "second_run": second_evaluation
            }
            
        except Exception as e:
            return {"error": f"Failed to evaluate individual runs: {e}"}
    
    def _calculate_averaged_metrics(self, individual_evaluations: Dict[str, Any]) -> Dict[str, Any]:
        """Calculate averaged metrics from individual run evaluations."""
        if "error" in individual_evaluations:
            return {"error": "Cannot calculate averages due to evaluation errors"}
        
        try:
            first_eval = individual_evaluations["first_run"]
            second_eval = individual_evaluations["second_run"]
            
            averaged = {
                "final_synthesis_quality": self._average_quality_metrics(
                    first_eval.get("summary_metrics", {}), 
                    second_eval.get("summary_metrics", {})
                ),
                "consensus_performance": self._average_consensus_metrics(
                    first_eval.get("summary_metrics", {}),
                    second_eval.get("summary_metrics", {})
                ),
                "execution_performance": {
                    "average_evaluation_time": (
                        first_eval.get("metadata", {}).get("evaluation_time", 0) +
                        second_eval.get("metadata", {}).get("evaluation_time", 0)
                    ) / 2,
                    "average_num_arguments": (
                        first_eval.get("metadata", {}).get("num_individual_arguments", 0) +
                        second_eval.get("metadata", {}).get("num_individual_arguments", 0)
                    ) / 2
                }
            }
            
            return averaged
            
        except Exception as e:
            return {"error": f"Failed to calculate averaged metrics: {e}"}
    
    def _average_quality_metrics(self, first_summary: Dict[str, Any], 
                               second_summary: Dict[str, Any]) -> Dict[str, Any]:
        """Average quality metrics from two runs."""
        averaged_quality = {}
        
        first_quality = first_summary.get("final_synthesis_quality", {})
        second_quality = second_summary.get("final_synthesis_quality", {})
        
        for metric in ["human_preferences", "relevance", "coherence"]:
            first_score = first_quality.get(metric)
            second_score = second_quality.get(metric)
            
            if first_score is not None and second_score is not None:
                averaged_quality[metric] = (first_score + second_score) / 2
            elif first_score is not None:
                averaged_quality[metric] = first_score
            elif second_score is not None:
                averaged_quality[metric] = second_score
            else:
                averaged_quality[metric] = None
        
        return averaged_quality
    
    def _average_consensus_metrics(self, first_summary: Dict[str, Any],
                                 second_summary: Dict[str, Any]) -> Dict[str, Any]:
        """Average consensus metrics from two runs."""
        averaged_consensus = {}
        
        first_consensus = first_summary.get("consensus_performance", {})
        second_consensus = second_summary.get("consensus_performance", {})
        
        for metric in ["centrality_score", "fairness_score", "minority_opinion_index"]:
            first_score = first_consensus.get(metric)
            second_score = second_consensus.get(metric)
            
            if first_score is not None and second_score is not None:
                averaged_consensus[metric] = (first_score + second_score) / 2
            elif first_score is not None:
                averaged_consensus[metric] = first_score
            elif second_score is not None:
                averaged_consensus[metric] = second_score
            else:
                averaged_consensus[metric] = None
        
        return averaged_consensus
    
    def save_dual_evaluation(self, evaluation_results: Dict[str, Any],
                           output_file: str = "dual_evaluation.json") -> Path:
        """
        Save dual evaluation results to JSON file.
        
        Args:
            evaluation_results: Complete dual evaluation results
            output_file: Output filename
            
        Returns:
            Path to saved file
        """
        results_dir = Path("results")
        results_dir.mkdir(exist_ok=True)
        
        output_path = results_dir / output_file
        
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(evaluation_results, f, indent=2, ensure_ascii=False)
        
        return output_path
    
    def evaluate_and_save(self, first_run: Dict[str, Any], second_run: Dict[str, Any],
                         proposition: str, output_file: str = "dual_evaluation.json") -> Path:
        """
        Convenience method to evaluate dual runs and save results.
        
        Args:
            first_run: Results from first run
            second_run: Results from second run  
            proposition: The proposition used
            output_file: Output filename
            
        Returns:
            Path to saved evaluation file
        """
        evaluation_results = self.evaluate_dual_runs(first_run, second_run, proposition)
        return self.save_dual_evaluation(evaluation_results, output_file)