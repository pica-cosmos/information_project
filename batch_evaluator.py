"""
Batch evaluator for running multiple propositions and calculating average scores.
This module processes 50 propositions and outputs only the averaged metrics.
"""

import json
import time
import logging
from datetime import datetime
from pathlib import Path
from typing import Dict, Any, List
from statistics import mean

from dual_run_manager import DualRunManager
from dual_evaluation_manager import DualEvaluationManager
from llm_service import LLMService, RateLimitedLLMService
from prompt_manager import PromptManager
from config import Config


class BatchEvaluator:
    """Evaluates multiple propositions and calculates averaged scores."""
    
    def __init__(self):
        """Initialize the batch evaluator."""
        self.logger = logging.getLogger(__name__)
        self.setup_services()
        
    def setup_services(self):
        """Set up LLM service and prompt manager."""
        # Validate configuration
        Config.validate()
        
        # Create LLM service
        if Config.REQUESTS_PER_MINUTE > 0:
            self.llm_service = RateLimitedLLMService(
                api_key=Config.OPENAI_API_KEY,
                model=Config.DEFAULT_MODEL,
                requests_per_minute=Config.REQUESTS_PER_MINUTE
            )
        else:
            self.llm_service = LLMService(
                api_key=Config.OPENAI_API_KEY,
                model=Config.DEFAULT_MODEL
            )
        
        # Create prompt manager
        self.prompt_manager = PromptManager(Config.PROMPTS_DIR)
        
    def load_propositions(self, file_path: str = "propositions.json") -> List[str]:
        """Load propositions from JSON file."""
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                propositions = json.load(f)
            
            self.logger.info(f"Loaded {len(propositions)} propositions from {file_path}")
            return propositions
            
        except Exception as e:
            self.logger.error(f"Failed to load propositions: {e}")
            return []
    
    def run_single_proposition(self, proposition: str, num_agents: int = 5) -> Dict[str, Any]:
        """
        Run dual evaluation for a single proposition.
        
        Args:
            proposition: The proposition to evaluate
            num_agents: Number of AI agents to use
            
        Returns:
            Dictionary containing evaluation results
        """
        try:
            # Create dual run manager
            dual_run_manager = DualRunManager(self.llm_service, self.prompt_manager)
            
            # Execute dual runs
            first_run, second_run = dual_run_manager.execute_dual_runs(proposition, num_agents)
            
            # Don't save individual files in batch mode to reduce file clutter
            # dual_run_manager.save_dual_results(first_run, second_run, proposition, save_individual_files=False)
            
            # Evaluate dual runs
            dual_evaluation_manager = DualEvaluationManager()
            evaluation_results = dual_evaluation_manager.evaluate_dual_runs(
                first_run, second_run, proposition
            )
            
            return evaluation_results
            
        except Exception as e:
            self.logger.error(f"Failed to process proposition '{proposition}': {e}")
            return {"error": str(e)}
    
    def extract_scores_from_evaluation(self, evaluation_results: Dict[str, Any]) -> Dict[str, float]:
        """
        Extract numeric scores from evaluation results.
        
        Args:
            evaluation_results: Results from dual evaluation
            
        Returns:
            Dictionary of extracted scores
        """
        scores = {}
        
        try:
            # Extract diversity scores
            diversity_data = evaluation_results.get("diversity_between_runs", {})
            
            # Synthesis diversity
            synthesis_div = diversity_data.get("synthesis_diversity", {})
            if isinstance(synthesis_div, dict) and "semantic_diversity" in synthesis_div:
                scores["synthesis_semantic_diversity"] = float(synthesis_div["semantic_diversity"])
            
            # Argument sets diversity
            arg_div = diversity_data.get("argument_sets_diversity", {})
            if isinstance(arg_div, dict):
                if "between_sets_diversity" in arg_div:
                    scores["arguments_between_sets_diversity"] = float(arg_div["between_sets_diversity"])
                if "within_set1_diversity" in arg_div:
                    scores["arguments_within_set1_diversity"] = float(arg_div["within_set1_diversity"])
                if "within_set2_diversity" in arg_div:
                    scores["arguments_within_set2_diversity"] = float(arg_div["within_set2_diversity"])
            
            # Extract averaged metrics
            averaged_metrics = evaluation_results.get("averaged_metrics", {})
            
            # Quality metrics
            quality_metrics = averaged_metrics.get("final_synthesis_quality", {})
            for metric in ["human_preferences", "relevance", "coherence"]:
                if metric in quality_metrics and quality_metrics[metric] is not None:
                    scores[f"synthesis_{metric}"] = float(quality_metrics[metric])
            
            # Consensus metrics
            consensus_metrics = averaged_metrics.get("consensus_performance", {})
            for metric in ["centrality_score", "fairness_score", "minority_opinion_index"]:
                if metric in consensus_metrics and consensus_metrics[metric] is not None:
                    scores[f"consensus_{metric}"] = float(consensus_metrics[metric])
            
            # Execution metrics
            exec_metrics = averaged_metrics.get("execution_performance", {})
            for metric in ["average_evaluation_time", "average_num_arguments"]:
                if metric in exec_metrics and exec_metrics[metric] is not None:
                    scores[f"execution_{metric}"] = float(exec_metrics[metric])
            
        except Exception as e:
            self.logger.error(f"Failed to extract scores: {e}")
        
        return scores
    
    def run_batch_evaluation(self, propositions: List[str], num_agents: int = 5) -> Dict[str, Any]:
        """
        Run evaluation on all propositions and calculate averaged scores.
        
        Args:
            propositions: List of propositions to evaluate
            num_agents: Number of AI agents to use per proposition
            
        Returns:
            Dictionary containing averaged scores across all propositions
        """
        start_time = time.time()
        all_scores = []
        successful_runs = 0
        failed_runs = 0
        
        self.logger.info(f"Starting batch evaluation of {len(propositions)} propositions")
        print(f"=== BATCH EVALUATION START ===")
        print(f"Processing {len(propositions)} propositions...")
        print("=" * 50)
        
        for i, proposition in enumerate(propositions, 1):
            print(f"Processing [{i}/{len(propositions)}]: {proposition[:60]}...")
            
            try:
                # Run evaluation for single proposition
                evaluation_results = self.run_single_proposition(proposition, num_agents)
                
                if "error" not in evaluation_results:
                    # Extract scores
                    scores = self.extract_scores_from_evaluation(evaluation_results)
                    if scores:
                        all_scores.append(scores)
                        successful_runs += 1
                        print(f"  ✓ Success - {len(scores)} scores extracted")
                    else:
                        failed_runs += 1
                        print(f"  ✗ Failed - No scores extracted")
                else:
                    failed_runs += 1
                    print(f"  ✗ Failed - {evaluation_results['error']}")
                    
            except Exception as e:
                failed_runs += 1
                print(f"  ✗ Error - {e}")
                self.logger.error(f"Error processing proposition {i}: {e}")
        
        print(f"\n=== BATCH EVALUATION COMPLETE ===")
        print(f"Successful runs: {successful_runs}")
        print(f"Failed runs: {failed_runs}")
        print(f"Total time: {time.time() - start_time:.2f} seconds")
        
        # Calculate averaged scores
        if all_scores:
            averaged_scores = self.calculate_averaged_scores(all_scores)
            
            # Add metadata
            final_results = {
                "batch_evaluation_metadata": {
                    "total_propositions": len(propositions),
                    "successful_runs": successful_runs,
                    "failed_runs": failed_runs,
                    "total_execution_time": time.time() - start_time,
                    "evaluation_timestamp": datetime.now().isoformat(),
                    "num_agents_per_run": num_agents
                },
                "averaged_scores": averaged_scores
            }
            
            return final_results
        else:
            return {
                "error": "No successful evaluations completed",
                "batch_evaluation_metadata": {
                    "total_propositions": len(propositions),
                    "successful_runs": 0,
                    "failed_runs": failed_runs,
                    "total_execution_time": time.time() - start_time,
                    "evaluation_timestamp": datetime.now().isoformat()
                }
            }
    
    def calculate_averaged_scores(self, all_scores: List[Dict[str, float]]) -> Dict[str, Any]:
        """
        Calculate averaged scores from all proposition evaluations.
        
        Args:
            all_scores: List of score dictionaries from each proposition
            
        Returns:
            Dictionary containing averaged scores
        """
        # Get all unique score keys
        all_keys = set()
        for scores in all_scores:
            all_keys.update(scores.keys())
        
        averaged_scores = {}
        
        for key in sorted(all_keys):
            values = []
            for scores in all_scores:
                if key in scores:
                    values.append(scores[key])
            
            if values:
                averaged_scores[key] = {
                    "mean": mean(values),
                    "count": len(values),
                    "min": min(values),
                    "max": max(values)
                }
        
        return averaged_scores
    
    def save_batch_results(self, results: Dict[str, Any], 
                          output_file: str = "batch_evaluation_results.json") -> Path:
        """
        Save batch evaluation results to JSON file.
        
        Args:
            results: Batch evaluation results
            output_file: Output filename
            
        Returns:
            Path to saved file
        """
        results_dir = Path("results")
        results_dir.mkdir(exist_ok=True)
        
        output_path = results_dir / output_file
        
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(results, f, indent=2, ensure_ascii=False)
        
        return output_path
    
    def run_and_save(self, propositions_file: str = "propositions.json", 
                    num_agents: int = 5, 
                    output_file: str = "batch_evaluation_results.json") -> Path:
        """
        Convenience method to run batch evaluation and save results.
        
        Args:
            propositions_file: Path to propositions JSON file
            num_agents: Number of AI agents per proposition
            output_file: Output filename
            
        Returns:
            Path to saved results file
        """
        # Load propositions
        propositions = self.load_propositions(propositions_file)
        if not propositions:
            raise ValueError(f"No propositions loaded from {propositions_file}")
        
        # Run batch evaluation
        results = self.run_batch_evaluation(propositions, num_agents)
        
        # Save results
        output_path = self.save_batch_results(results, output_file)
        
        print(f"\n=== RESULTS SAVED ===")
        print(f"Batch evaluation results saved to: {output_path}")
        
        return output_path