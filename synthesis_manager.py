"""
Synthesis manager for multi-agent argument generation results.
Handles synthesis, critique, and revision phases of multi-agent reports.
"""

import json
import time
from datetime import datetime
from pathlib import Path
from typing import Dict, Any, List

from llm_service import LLMService
from prompt_manager import PromptManager
from data_models import ArgumentGenerationException


class SynthesisManager:
    """Manages the synthesis process for multi-agent argument generation."""
    
    def __init__(self, llm_service: LLMService, prompt_manager: PromptManager):
        """
        Initialize synthesis manager.
        
        Args:
            llm_service: LLM service for generation
            prompt_manager: Prompt manager for loading templates
        """
        self.llm_service = llm_service
        self.prompt_manager = prompt_manager
    
    def synthesize_reports(self, generation_result: Dict[str, Any]) -> Dict[str, Any]:
        """
        Run complete synthesis process: synthesis -> critique -> revision.
        
        Args:
            generation_result: Result from multi-agent argument generation
            
        Returns:
            Dictionary containing synthesis results
        """
        start_time = time.time()
        
        # Step 1: Generate initial synthesis
        original_synthesis = self._generate_synthesis(generation_result)
        
        # Step 2: Generate critiques from each persona
        critiques = self._generate_critiques(generation_result, original_synthesis)
        
        # Step 3: Generate final revision based on critiques
        final_synthesis = self._generate_revision(generation_result, original_synthesis, critiques)
        
        synthesis_time = time.time() - start_time
        
        return {
            "proposition": generation_result["proposition"],
            "original_synthesis": original_synthesis,
            "critiques": critiques,
            "final_synthesis": final_synthesis
        }
    
    def _generate_synthesis(self, generation_result: Dict[str, Any]) -> str:
        """Generate initial synthesis report."""
        try:
            # Load synthesis prompt template
            synthesis_prompt = self.prompt_manager.load_prompt("synthesis/synthesis_prompt_en.txt")
            
            # Prepare individual reports for synthesis
            individual_reports = []
            for i, agent_result in enumerate(generation_result["agent_arguments"], 1):
                if agent_result.get("argument"):
                    arg = agent_result["argument"]
                    persona = agent_result["persona"]
                    
                    report = f"Report-{i:03d}:\n"
                    report += f"Persona: {persona.get('description', 'N/A')}\n"
                    report += f"Original Position: {persona.get('claim', 'N/A')}\n"
                    report += f"Full Report: {arg.get('final_argument', 'N/A')}\n"
                    individual_reports.append(report)
            
            # Replace placeholder in prompt
            formatted_prompt = synthesis_prompt.replace(
                "{Paste all five individual reports (report-001 to report-005) generated in Step 1 here}",
                "\n\n".join(individual_reports)
            )
            
            # Generate synthesis
            response = self.llm_service.generate(formatted_prompt)
            return response.strip()
            
        except Exception as e:
            raise ArgumentGenerationException(f"Synthesis generation failed: {e}")
    
    def _generate_critiques(self, generation_result: Dict[str, Any], synthesis: str) -> List[Dict[str, Any]]:
        """Generate critique from each persona."""
        critiques = []
        
        try:
            # Load critique prompt template
            critique_prompt = self.prompt_manager.load_prompt("synthesis/critique_prompt_en.txt")
            
            for i, agent_result in enumerate(generation_result["agent_arguments"], 1):
                if agent_result.get("argument"):
                    arg = agent_result["argument"]
                    persona = agent_result["persona"]
                    
                    # Format critique prompt for this persona
                    formatted_prompt = critique_prompt.replace(
                        "[Describe the argument set in Step 1 here]",
                        generation_result["proposition"]
                    ).replace(
                        "[Paste the body of this agent's individual report generated in Step 2 here]",
                        arg.get('final_argument', 'N/A')
                    ).replace(
                        "[Paste the body of the 'Consensus Report' generated in the previous round here]",
                        synthesis
                    )
                    
                    # Generate critique
                    response = self.llm_service.generate(formatted_prompt)
                    
                    # Try to parse JSON response
                    try:
                        critique_data = json.loads(response.strip())
                        critique_data["persona_id"] = i
                        critiques.append(critique_data)
                    except json.JSONDecodeError:
                        # Fallback if JSON parsing fails
                        critiques.append({
                            "critique_id": f"critique-{i:03d}-round1",
                            "report_id_reviewer": f"report-{i:03d}",
                            "persona_id": i,
                            "critique_text": response.strip()
                        })
            
            return critiques
            
        except Exception as e:
            raise ArgumentGenerationException(f"Critique generation failed: {e}")
    
    def _generate_revision(self, generation_result: Dict[str, Any], original_synthesis: str, 
                          critiques: List[Dict[str, Any]]) -> str:
        """Generate final revision based on critiques."""
        try:
            # Load revision prompt template
            revision_prompt = self.prompt_manager.load_prompt("synthesis/revision_prompt_en.txt")
            
            # Format critiques for revision prompt
            critique_texts = []
            for critique in critiques:
                critique_text = f"Critique from Report-{critique['persona_id']:03d}:\n"
                critique_text += critique['critique_text']
                critique_texts.append(critique_text)
            
            # Format revision prompt
            formatted_prompt = revision_prompt.replace(
                "[Describe the argument set in Step 1 here]",
                generation_result["proposition"]
            ).replace(
                "[Paste the body of the 'Consensus Report' generated in the previous round here]",
                original_synthesis
            ).replace(
                "[Paste all the critique reports generated in the previous step here]",
                "\n\n---\n\n".join(critique_texts)
            )
            
            # Generate revision
            response = self.llm_service.generate(formatted_prompt)
            return response.strip()
            
        except Exception as e:
            raise ArgumentGenerationException(f"Revision generation failed: {e}")
    
    def save_synthesis_result(self, synthesis_result: Dict[str, Any], 
                            output_file: str = "result_synthesis.json") -> Path:
        """
        Save synthesis result to JSON file.
        
        Args:
            synthesis_result: Synthesis result from synthesize_reports
            output_file: Output filename
            
        Returns:
            Path to the saved file
        """
        # Create results directory if it doesn't exist
        results_dir = Path("results")
        results_dir.mkdir(exist_ok=True)
        
        # If output_file is just a filename, save to results directory
        if Path(output_file).parent == Path('.'):
            output_path = results_dir / output_file
        else:
            output_path = Path(output_file)
        
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(synthesis_result, f, indent=2, ensure_ascii=False)
        
        return output_path