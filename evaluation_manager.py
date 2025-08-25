"""
Evaluation manager for assessing synthesis reports and individual arguments.
Integrates ArgumentEvaluator and ConsensusEvaluator to create comprehensive measurements.
"""

import json
import time
from datetime import datetime
from pathlib import Path
from typing import Dict, Any, List

from argument_evaluator import ArgumentEvaluator
from consensus_evaluator import ConsensusEvaluator


class EvaluationManager:
    """Manages comprehensive evaluation of synthesis results and individual arguments."""
    
    def __init__(self):
        """Initialize the evaluation manager with required evaluators."""
        try:
            self.argument_evaluator = ArgumentEvaluator()
            self.consensus_evaluator = ConsensusEvaluator()
        except Exception as e:
            print(f"Warning: Failed to initialize evaluators: {e}")
            self.argument_evaluator = None
            self.consensus_evaluator = None
    
    def evaluate_synthesis_result(self, synthesis_result: Dict[str, Any], 
                                generation_result: Dict[str, Any]) -> Dict[str, Any]:
        """
        Evaluate the complete synthesis result including original synthesis, 
        critiques, and final synthesis.
        
        Args:
            synthesis_result: Result from SynthesisManager.synthesize_reports()
            generation_result: Original multi-agent generation result
            
        Returns:
            Comprehensive evaluation metrics
        """
        start_time = time.time()
        
        evaluation_results = {
            "evaluation_timestamp": datetime.now().isoformat(),
            "proposition": synthesis_result.get("proposition", ""),
            "evaluation_components": {}
        }
        
        # Extract individual arguments for consensus evaluation
        individual_arguments = []
        persona_reports = []
        
        for agent_result in generation_result.get("agent_arguments", []):
            if agent_result.get("argument") and agent_result["argument"].get("final_argument"):
                individual_arguments.append(agent_result["argument"]["final_argument"])
                persona_reports.append({
                    "persona_id": agent_result.get("persona_id", 0),
                    "persona_name": agent_result.get("persona", {}).get("name", "Unknown"),
                    "argument": agent_result["argument"]["final_argument"]
                })
        
        # Skip original synthesis evaluation
        evaluation_results["evaluation_components"]["original_synthesis"] = "skipped"
        
        # Evaluate final synthesis only
        if synthesis_result.get("final_synthesis") and self.argument_evaluator:
            try:
                final_eval = self.argument_evaluator.evaluate(
                    prompt=synthesis_result["proposition"],
                    argument=synthesis_result["final_synthesis"]
                )
                evaluation_results["evaluation_components"]["final_synthesis"] = final_eval
            except Exception as e:
                evaluation_results["evaluation_components"]["final_synthesis"] = {
                    "error": f"Failed to evaluate final synthesis: {e}"
                }
        
        # Evaluate consensus quality (centrality and fairness)
        if individual_arguments and synthesis_result.get("final_synthesis") and self.consensus_evaluator:
            try:
                consensus_eval = self.consensus_evaluator.evaluate(
                    synthesis_result["final_synthesis"],
                    *individual_arguments
                )
                evaluation_results["evaluation_components"]["consensus_metrics"] = consensus_eval
            except Exception as e:
                evaluation_results["evaluation_components"]["consensus_metrics"] = {
                    "error": f"Failed to evaluate consensus: {e}"
                }
        
        # Skip individual arguments evaluation
        evaluation_results["evaluation_components"]["individual_arguments"] = "skipped"
        
        # Calculate summary metrics
        evaluation_results["summary_metrics"] = self._calculate_summary_metrics(evaluation_results)
        
        # Add metadata
        evaluation_results["metadata"] = {
            "evaluation_time": time.time() - start_time,
            "num_individual_arguments": len(individual_arguments),
            "individual_evaluations_status": "skipped",
            "evaluator_versions": {
                "argument_evaluator": "available" if self.argument_evaluator else "unavailable",
                "consensus_evaluator": "available" if self.consensus_evaluator else "unavailable"
            }
        }
        
        return evaluation_results
    
    def _calculate_summary_metrics(self, evaluation_results: Dict[str, Any]) -> Dict[str, Any]:
        """Calculate summary metrics from detailed evaluations."""
        summary = {}
        
        # Extract scores from final synthesis evaluation only
        final_synthesis_eval = evaluation_results["evaluation_components"].get("final_synthesis")
        if final_synthesis_eval and "error" not in final_synthesis_eval:
            quality_metrics = final_synthesis_eval.get("quality", {})
            if quality_metrics:
                summary["final_synthesis_quality"] = {
                    "human_preferences": quality_metrics.get("human_preferences", {}).get("score"),
                    "relevance": quality_metrics.get("relevance", {}).get("score"),
                    "coherence": quality_metrics.get("coherence", {}).get("score")
                }
            
            diversity_metrics = final_synthesis_eval.get("diversity", {})
            if diversity_metrics:
                summary["final_synthesis_diversity"] = {
                    "semantic_diversity": diversity_metrics.get("semantic_diversity"),
                    "perspective_diversity": diversity_metrics.get("perspective_diversity")
                }
        
        # Extract consensus metrics
        consensus_metrics = evaluation_results["evaluation_components"].get("consensus_metrics")
        if consensus_metrics and "error" not in consensus_metrics:
            summary["consensus_performance"] = {
                "centrality_score": consensus_metrics.get("centrality_score"),
                "fairness_score": consensus_metrics.get("fairness_score"),
                "minority_opinion_index": consensus_metrics.get("minority_opinion", {}).get("index")
            }
        
        # Original synthesis and individual arguments evaluation are skipped
        summary["original_synthesis_quality"] = "skipped"
        summary["individual_arguments_average"] = "skipped"
        
        return summary
    
    def save_measurements(self, evaluation_results: Dict[str, Any], 
                         output_file: str = "measurements.json") -> Path:
        """
        Save evaluation measurements to JSON file in results directory.
        
        Args:
            evaluation_results: Complete evaluation results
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
    
    def evaluate_and_save(self, synthesis_result: Dict[str, Any], 
                         generation_result: Dict[str, Any],
                         output_file: str = "measurements.json") -> Path:
        """
        Convenience method to evaluate synthesis result and save measurements.
        
        Args:
            synthesis_result: Result from SynthesisManager
            generation_result: Original multi-agent generation result
            output_file: Output filename for measurements
            
        Returns:
            Path to saved measurements file
        """
        evaluation_results = self.evaluate_synthesis_result(synthesis_result, generation_result)
        return self.save_measurements(evaluation_results, output_file)