"""
Dual run manager for executing the complete AMERICANO process twice
and comparing results for proper diversity evaluation.
"""

import json
import time
from datetime import datetime
from pathlib import Path
from typing import Dict, Any, List, Tuple

from multi_agent_generator import MultiAgentArgumentGenerator
from synthesis_manager import SynthesisManager
from output_manager import MultiAgentOutputManager
from llm_service import LLMService
from prompt_manager import PromptManager
from config import Config
import logging


class DualRunManager:
    """Manages dual execution of the AMERICANO process for diversity evaluation."""
    
    def __init__(self, llm_service: LLMService, prompt_manager: PromptManager):
        """Initialize the dual run manager."""
        self.llm_service = llm_service
        self.prompt_manager = prompt_manager
        self.logger = logging.getLogger('americano')
    
    def execute_dual_runs(self, proposition: str, num_agents: int = 5) -> Tuple[Dict[str, Any], Dict[str, Any]]:
        """
        Execute the complete AMERICANO process twice with identical settings.
        
        Args:
            proposition: The proposition to refute
            num_agents: Number of AI agents to use
            
        Returns:
            Tuple of (first_run_results, second_run_results)
        """
        self.logger.info("Starting dual run execution for diversity evaluation")
        
        # Execute first run
        self.logger.info("Executing first run...")
        first_run = self._execute_single_run(proposition, num_agents, run_id=1)
        
        # Execute second run  
        self.logger.info("Executing second run...")
        second_run = self._execute_single_run(proposition, num_agents, run_id=2)
        
        self.logger.info("Dual run execution completed")
        return first_run, second_run
    
    def _execute_single_run(self, proposition: str, num_agents: int, run_id: int) -> Dict[str, Any]:
        """Execute a single complete AMERICANO run."""
        start_time = time.time()
        
        # Create multi-agent generator
        generation_config = Config.get_generation_config()
        multi_agent_generator = MultiAgentArgumentGenerator(
            llm_service=self.llm_service,
            prompt_manager=self.prompt_manager,
            config=generation_config,
            num_agents=num_agents
        )
        
        # Generate multi-agent arguments
        generation_result = multi_agent_generator.generate_multi_agent_arguments(proposition)
        
        # Run synthesis process
        synthesis_manager = SynthesisManager(self.llm_service, self.prompt_manager)
        synthesis_result = synthesis_manager.synthesize_reports(generation_result)
        
        total_time = time.time() - start_time
        
        return {
            "run_id": run_id,
            "execution_time": total_time,
            "generation_result": generation_result,
            "synthesis_result": synthesis_result,
            "timestamp": datetime.now().isoformat()
        }
    
    def save_dual_results(self, first_run: Dict[str, Any], second_run: Dict[str, Any], 
                         proposition: str, save_individual_files: bool = True) -> Tuple[Path, Path]:
        """
        Save dual run results to separate files.
        
        Args:
            first_run: Results from first run
            second_run: Results from second run
            proposition: The proposition used
            save_individual_files: Whether to save individual run files
            
        Returns:
            Tuple of (first_run_path, second_run_path)
        """
        if not save_individual_files:
            # Return dummy paths when not saving individual files
            return Path("batch_mode_no_individual_files"), Path("batch_mode_no_individual_files")
        
        results_dir = Path("results")
        results_dir.mkdir(exist_ok=True)
        
        # Format and save first run
        output_manager = MultiAgentOutputManager()
        
        first_formatted = output_manager.format_multi_agent_result(first_run["generation_result"])
        first_formatted["run_metadata"] = {
            "run_id": 1,
            "execution_time": first_run["execution_time"],
            "timestamp": first_run["timestamp"]
        }
        first_formatted["synthesis_result"] = first_run["synthesis_result"]
        
        first_path = results_dir / "americano_run1_result.json"
        with open(first_path, 'w', encoding='utf-8') as f:
            json.dump(first_formatted, f, indent=2, ensure_ascii=False)
        
        # Format and save second run  
        second_formatted = output_manager.format_multi_agent_result(second_run["generation_result"])
        second_formatted["run_metadata"] = {
            "run_id": 2,
            "execution_time": second_run["execution_time"],
            "timestamp": second_run["timestamp"]
        }
        second_formatted["synthesis_result"] = second_run["synthesis_result"]
        
        second_path = results_dir / "americano_run2_result.json"
        with open(second_path, 'w', encoding='utf-8') as f:
            json.dump(second_formatted, f, indent=2, ensure_ascii=False)
        
        return first_path, second_path
    
    def extract_arguments_for_diversity(self, first_run: Dict[str, Any], 
                                      second_run: Dict[str, Any]) -> Tuple[List[str], List[str]]:
        """
        Extract individual arguments from both runs for diversity comparison.
        
        Args:
            first_run: Results from first run
            second_run: Results from second run
            
        Returns:
            Tuple of (first_run_arguments, second_run_arguments)
        """
        def extract_arguments(run_result):
            arguments = []
            for agent_result in run_result["generation_result"].get("agent_arguments", []):
                if agent_result.get("argument") and agent_result["argument"].get("final_argument"):
                    arguments.append(agent_result["argument"]["final_argument"])
            return arguments
        
        first_args = extract_arguments(first_run)
        second_args = extract_arguments(second_run)
        
        return first_args, second_args
    
    def extract_synthesis_texts(self, first_run: Dict[str, Any], 
                               second_run: Dict[str, Any]) -> Tuple[str, str]:
        """
        Extract synthesis texts from both runs for diversity comparison.
        
        Args:
            first_run: Results from first run
            second_run: Results from second run
            
        Returns:
            Tuple of (first_synthesis_text, second_synthesis_text)
        """
        first_synthesis = first_run["synthesis_result"].get("final_synthesis", "")
        second_synthesis = second_run["synthesis_result"].get("final_synthesis", "")
        
        return first_synthesis, second_synthesis