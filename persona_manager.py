"""
Persona management for multi-agent argument generation.
Based on LLM4ArgGen's persona creation approach with AMERICANO integration.
"""

import json
import logging
import re
from typing import List, Dict, Optional
from pathlib import Path

from llm_service import LLMService
from data_models import ArgumentGenerationException


class PersonaManager:
    """Manager for creating and selecting personas for argument generation."""
    
    def __init__(self, llm_service: LLMService, prompts_dir: str = "prompts"):
        """
        Initialize persona manager.
        
        Args:
            llm_service: Service for LLM interactions
            prompts_dir: Directory containing prompt templates
        """
        self.llm_service = llm_service
        self.prompts_dir = Path(prompts_dir)
        self.logger = logging.getLogger(__name__)
        
        # Load prompts
        self.persona_creation_prompt = self._load_prompt("persona_creation.txt")
        self.persona_selection_prompt = self._load_prompt("persona_selection.txt")
    
    def _load_prompt(self, filename: str) -> str:
        """Load prompt template from file."""
        prompt_path = self.prompts_dir / filename
        try:
            with open(prompt_path, 'r', encoding='utf-8') as f:
                return f.read()
        except FileNotFoundError:
            # Fallback to default prompts if files don't exist
            return self._get_default_prompt(filename)
    
    def _get_default_prompt(self, filename: str) -> str:
        """Get default prompt templates."""
        if filename == "persona_creation.txt":
            return """Create 10 diverse personas who would oppose the following proposition: ##input_proposition

Each persona should be formatted as JSON with the following structure:
{"name": "persona_name", "description": "detailed background and perspective", "claim": "their main counterargument"}

Generate varied perspectives from different backgrounds, expertise levels, and ideological positions.
Return only the JSON objects, one per line."""
        
        elif filename == "persona_selection.txt":
            return """From the following persona candidates, select the 5 most diverse and compelling personas to generate counterarguments for: ##input_proposition

Candidate personas:
###candidate_list

Select personas that:
1. Represent different perspectives and backgrounds
2. Have strong, distinct counterarguments
3. Provide comprehensive coverage of opposition viewpoints

Return the selected 5 personas in the same JSON format."""
        
        return ""
    
    def generate_personas(self, proposition: str, num_personas: int = 10) -> List[Dict]:
        """
        Generate initial persona candidates.
        
        Args:
            proposition: The proposition to oppose
            num_personas: Number of personas to generate
            
        Returns:
            List of persona dictionaries
        """
        self.logger.info(f"Generating {num_personas} persona candidates")
        
        # Replace placeholder in prompt (LLM4ArgGen style)
        input_prompt = self.persona_creation_prompt.replace("##input_proposition", proposition)
        
        try:
            output = self.llm_service.openai_generate(
                input_prompt, 
                model="gpt-3.5-turbo",
                max_tokens=4000
            )
            
            if output is None:
                raise ArgumentGenerationException("Failed to generate personas")
            
            personas = self._extract_personas(output)
            self.logger.debug(f"Generated {len(personas)} valid personas")
            return personas
            
        except Exception as e:
            self.logger.error(f"Persona generation failed: {str(e)}")
            raise ArgumentGenerationException(f"Failed to generate personas: {str(e)}")
    
    def select_personas(self, proposition: str, candidates: List[Dict], num_select: int = 5) -> List[Dict]:
        """
        Select the best personas from candidates.
        
        Args:
            proposition: The proposition to oppose
            candidates: List of candidate personas
            num_select: Number of personas to select
            
        Returns:
            List of selected persona dictionaries
        """
        if len(candidates) <= num_select:
            return candidates[:num_select]
        
        self.logger.info(f"Selecting {num_select} personas from {len(candidates)} candidates")
        
        # Format candidates for prompt
        candidate_text = "\n".join([json.dumps(persona, ensure_ascii=False) for persona in candidates])
        
        # Replace placeholders (LLM4ArgGen style)
        input_prompt = self.persona_selection_prompt.replace("##input_proposition", proposition)
        input_prompt = input_prompt.replace("###candidate_list", candidate_text)
        
        try:
            output = self.llm_service.openai_generate(
                input_prompt,
                model="gpt-3.5-turbo", 
                max_tokens=4000
            )
            
            if output is None:
                self.logger.warning("Persona selection failed, using first candidates")
                return candidates[:num_select]
            
            selected = self._extract_personas(output)
            
            # Ensure we have exactly num_select personas
            if len(selected) >= num_select:
                return selected[:num_select]
            else:
                # Fill with remaining candidates if selection didn't return enough
                remaining = [c for c in candidates if c not in selected]
                return (selected + remaining)[:num_select]
                
        except Exception as e:
            self.logger.warning(f"Persona selection failed: {str(e)}, using first candidates")
            return candidates[:num_select]
    
    def generate_and_select_personas(self, proposition: str, num_select: int = 5) -> List[Dict]:
        """
        Complete pipeline: generate candidates and select the best ones.
        
        Args:
            proposition: The proposition to oppose
            num_select: Number of final personas to select
            
        Returns:
            List of selected persona dictionaries
        """
        # Generate more candidates than needed for better selection
        num_candidates = max(num_select * 2, 10)
        
        # Retry logic for robustness
        for attempt in range(3):
            try:
                candidates = self.generate_personas(proposition, num_candidates)
                if len(candidates) >= num_select:
                    selected = self.select_personas(proposition, candidates, num_select)
                    if len(selected) >= num_select:
                        self.logger.info(f"Successfully generated and selected {len(selected)} personas")
                        return selected
                
                self.logger.warning(f"Attempt {attempt + 1} generated insufficient personas, retrying...")
                
            except Exception as e:
                self.logger.warning(f"Attempt {attempt + 1} failed: {str(e)}")
        
        raise ArgumentGenerationException(f"Failed to generate {num_select} personas after 3 attempts")
    
    def _extract_personas(self, output: str) -> List[Dict]:
        """
        Extract persona JSON objects from LLM output.
        Based on LLM4ArgGen's extract_personas_new method.
        """
        # Clean up the output
        output = output.strip()
        
        # Remove code block markers if present
        if output.startswith("```json"):
            output = output.replace("```json", "")
        if output.endswith("```"):
            output = output.replace("```", "")
        
        # Normalize whitespace
        output = ' '.join(output.split())
        
        # Split into separate JSON strings
        json_strings = output.split('} {')
        
        personas = []
        for s in json_strings:
            try:
                s = s.strip()
                
                # Add missing braces
                if not s.startswith('{') and not s.endswith('}'):
                    s = '{' + s + '}'
                elif not s.endswith('}'):
                    s = s + '}'
                elif not s.startswith('{'):
                    s = '{' + s
                
                # Parse JSON
                persona = json.loads(s)
                
                # Clean up description (remove agent prefixes)
                if "description" in persona:
                    desc = persona["description"]
                    persona["description"] = re.sub(r"Agent [0-9]{1,2}:?", "", desc).strip()
                
                # Ensure required fields
                if "name" in persona and "description" in persona and "claim" in persona:
                    personas.append(persona)
                
            except (json.JSONDecodeError, KeyError) as e:
                self.logger.debug(f"Failed to parse persona JSON: {s} - {str(e)}")
        
        return personas