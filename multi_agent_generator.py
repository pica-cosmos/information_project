"""
Multi-agent argument generation system.
Coordinates multiple AI agents with different personas to generate diverse counterarguments.
"""

import time
import logging
from typing import List, Dict, Any
from concurrent.futures import ThreadPoolExecutor, as_completed

from llm_service import LLMService
from prompt_manager import PromptManager
from persona_manager import PersonaManager
from argument_generator import ArgumentGenerator
from data_models import GenerationConfig, ArgumentGenerationException


class MultiAgentArgumentGenerator:
    """Generates counterarguments using multiple AI agents with different personas."""
    
    def __init__(self, llm_service: LLMService, prompt_manager: PromptManager,
                 config: GenerationConfig, num_agents: int = 5):
        """
        Initialize multi-agent argument generator.
        
        Args:
            llm_service: Service for LLM interactions
            prompt_manager: Manager for prompt templates
            config: Configuration for generation parameters
            num_agents: Number of AI agents (personas) to use
        """
        self.llm_service = llm_service
        self.prompt_manager = prompt_manager
        self.config = config
        self.num_agents = num_agents
        self.logger = logging.getLogger(__name__)
        
        # Initialize persona manager
        self.persona_manager = PersonaManager(llm_service)
        
        # Create individual argument generators for each agent
        self.argument_generator = ArgumentGenerator(llm_service, prompt_manager, config)
    
    def generate_multi_agent_arguments(self, proposition: str) -> Dict[str, Any]:
        """
        Generate counterarguments using multiple AI agents with different personas.
        
        Args:
            proposition: The proposition to generate counterarguments for
            
        Returns:
            Dictionary containing all generated arguments and metadata
        """
        self.logger.info(f"Starting multi-agent argument generation for: {proposition[:100]}...")
        start_time = time.time()
        
        try:
            # Step 1: Generate and select personas
            self.logger.info(f"Step 1: Generating and selecting {self.num_agents} personas")
            personas = self.persona_manager.generate_and_select_personas(
                proposition, self.num_agents
            )
            
            # Step 2: Generate arguments for each persona
            self.logger.info(f"Step 2: Generating arguments for {len(personas)} personas")
            agent_results = self._generate_persona_arguments(proposition, personas)
            
            # Step 3: Compile results
            generation_time = time.time() - start_time
            
            result = {
                "proposition": proposition,
                "num_agents": len(personas),
                "personas": personas,
                "agent_arguments": agent_results,
                "generation_time": generation_time,
                "metadata": {
                    "model": self.llm_service.model,
                    "config": self.config.__dict__,
                    "timestamp": time.strftime("%Y-%m-%d %H:%M:%S")
                }
            }
            
            self.logger.info(f"Multi-agent argument generation completed in {generation_time:.2f}s")
            return result
            
        except Exception as e:
            self.logger.error(f"Multi-agent argument generation failed: {str(e)}")
            raise ArgumentGenerationException(f"Failed to generate multi-agent arguments: {str(e)}")
    
    def _generate_persona_arguments(self, proposition: str, personas: List[Dict]) -> List[Dict]:
        """
        Generate arguments for each persona.
        
        Args:
            proposition: The proposition to argue against
            personas: List of persona dictionaries
            
        Returns:
            List of argument results for each persona
        """
        agent_results = []
        
        # Option 1: Sequential generation (safer, easier to debug)
        if self.config.max_tokens > 2000:  # For longer arguments, use sequential
            for i, persona in enumerate(personas):
                self.logger.info(f"Generating argument for persona {i+1}/{len(personas)}: {persona.get('name', 'Unknown')}")
                
                try:
                    # Create persona-specific argument
                    argument_result = self._generate_single_persona_argument(proposition, persona, i+1)
                    agent_results.append(argument_result)
                    
                except Exception as e:
                    self.logger.error(f"Failed to generate argument for persona {i+1}: {str(e)}")
                    # Add error result to maintain order
                    agent_results.append({
                        "persona_id": i+1,
                        "persona": persona,
                        "argument": None,
                        "error": str(e),
                        "generation_time": 0
                    })
        
        # Option 2: Parallel generation (faster, for shorter arguments)
        else:
            agent_results = self._generate_arguments_parallel(proposition, personas)
        
        return agent_results
    
    def _generate_single_persona_argument(self, proposition: str, persona: Dict, persona_id: int) -> Dict:
        """
        Generate argument for a single persona.
        
        Args:
            proposition: The proposition to argue against
            persona: Persona dictionary
            persona_id: Unique identifier for this persona
            
        Returns:
            Dictionary containing the generated argument and metadata
        """
        start_time = time.time()
        
        try:
            # Use the persona's claim as the starting point
            persona_claim = persona.get('claim', '')
            
            # Generate comprehensive argument using existing AMERICANO framework
            # but with persona-specific customization
            result = self.argument_generator.generate_counterargument_with_persona(
                proposition, persona, persona_claim
            )
            
            generation_time = time.time() - start_time
            
            return {
                "persona_id": persona_id,
                "persona": persona,
                "argument": {
                    "claim": result.components.claim,
                    "reasoning": result.components.reasoning,
                    "concession": result.components.concession,
                    "final_argument": result.components.final_argument,
                    "word_count": len(result.components.final_argument.split()) if result.components.final_argument else 0
                },
                "generation_time": generation_time,
                "metadata": result.metadata
            }
            
        except Exception as e:
            generation_time = time.time() - start_time
            return {
                "persona_id": persona_id,
                "persona": persona,
                "argument": None,
                "error": str(e),
                "generation_time": generation_time
            }
    
    def _generate_arguments_parallel(self, proposition: str, personas: List[Dict]) -> List[Dict]:
        """
        Generate arguments for all personas in parallel.
        
        Args:
            proposition: The proposition to argue against
            personas: List of persona dictionaries
            
        Returns:
            List of argument results
        """
        agent_results = [None] * len(personas)  # Maintain order
        
        with ThreadPoolExecutor(max_workers=min(len(personas), 3)) as executor:
            # Submit all tasks
            future_to_persona = {
                executor.submit(self._generate_single_persona_argument, proposition, persona, i+1): i
                for i, persona in enumerate(personas)
            }
            
            # Collect results
            for future in as_completed(future_to_persona):
                persona_index = future_to_persona[future]
                try:
                    result = future.result()
                    agent_results[persona_index] = result
                except Exception as e:
                    self.logger.error(f"Parallel generation failed for persona {persona_index+1}: {str(e)}")
                    agent_results[persona_index] = {
                        "persona_id": persona_index+1,
                        "persona": personas[persona_index],
                        "argument": None,
                        "error": str(e),
                        "generation_time": 0
                    }
        
        return agent_results
    
    def generate_summary_report(self, multi_agent_result: Dict) -> str:
        """
        Generate a summary report of all agent arguments.
        
        Args:
            multi_agent_result: Result from generate_multi_agent_arguments
            
        Returns:
            Summary report as string
        """
        proposition = multi_agent_result["proposition"]
        agents = multi_agent_result["agent_arguments"]
        
        report = f"# Multi-Agent Counterargument Analysis\n\n"
        report += f"**Proposition:** {proposition}\n\n"
        report += f"**Number of AI Agents:** {len(agents)}\n\n"
        
        successful_args = [a for a in agents if a.get("argument") is not None]
        report += f"**Successful Arguments:** {len(successful_args)}/{len(agents)}\n\n"
        
        for i, agent in enumerate(agents, 1):
            report += f"## Agent {i}: {agent['persona'].get('name', 'Unknown')}\n\n"
            report += f"**Background:** {agent['persona'].get('description', 'N/A')}\n\n"
            
            if agent.get("argument"):
                arg = agent["argument"]
                report += f"**Main Claim:** {arg.get('claim', 'N/A')}\n\n"
                report += f"**Final Argument:**\n{arg.get('final_argument', 'N/A')}\n\n"
                report += f"**Word Count:** {arg.get('word_count', 0)}\n\n"
            else:
                report += f"**Error:** {agent.get('error', 'Unknown error')}\n\n"
            
            report += "---\n\n"
        
        total_time = multi_agent_result.get("generation_time", 0)
        report += f"**Total Generation Time:** {total_time:.2f} seconds\n"
        
        return report
    
    def set_num_agents(self, num_agents: int):
        """Set the number of AI agents to use."""
        self.num_agents = max(1, min(num_agents, 10))  # Limit between 1-10
        self.logger.info(f"Number of agents set to: {self.num_agents}")
    
    def get_stats(self) -> Dict[str, Any]:
        """Get statistics about the multi-agent system."""
        return {
            "num_agents": self.num_agents,
            "model": self.llm_service.model,
            "config": self.config.__dict__,
            "available_templates": self.prompt_manager.list_templates()
        }