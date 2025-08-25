"""
Main argument generation logic for the AMERICANO system.
"""

import time
import logging
import re
from typing import List, Optional
from collections import Counter

from data_models import (
    ArgumentComponents, ArgumentResult, GenerationConfig,
    ArgumentGenerationException
)
from llm_service import LLMService
from prompt_manager import PromptManager


class ArgumentGenerator:
    """Main class for generating counterarguments using the AMERICANO approach."""
    
    def __init__(self, llm_service: LLMService, prompt_manager: PromptManager,
                 config: Optional[GenerationConfig] = None):
        """
        Initialize the argument generator.
        
        Args:
            llm_service: Service for LLM interactions
            prompt_manager: Manager for prompt templates
            config: Configuration for generation parameters
        """
        self.llm_service = llm_service
        self.prompt_manager = prompt_manager
        self.config = config or GenerationConfig()
        self.logger = logging.getLogger(__name__)
    
    def generate_counterargument(self, proposition: str) -> ArgumentResult:
        """
        Generate a complete counterargument for the given proposition.
        
        Args:
            proposition: The proposition to refute
            
        Returns:
            ArgumentResult containing the generated counterargument
            
        Raises:
            ArgumentGenerationException: If generation fails
        """
        return self._generate_counterargument_internal(proposition, None, None)

    def generate_counterargument_with_persona(self, proposition: str, persona: dict, persona_claim: str = None) -> ArgumentResult:
        """
        Generate a complete counterargument using a specific persona.
        
        Args:
            proposition: The proposition to refute
            persona: Persona dictionary with name, description, and claim
            persona_claim: Optional pre-defined claim from persona
            
        Returns:
            ArgumentResult containing the generated counterargument
            
        Raises:
            ArgumentGenerationException: If generation fails
        """
        return self._generate_counterargument_internal(proposition, persona, persona_claim)

    def _generate_counterargument_internal(self, proposition: str, persona: dict = None, persona_claim: str = None) -> ArgumentResult:
        """
        Internal method for generating counterarguments with optional persona.
        
        Args:
            proposition: The proposition to refute
            persona: Optional persona dictionary
            persona_claim: Optional pre-defined claim
            
        Returns:
            ArgumentResult containing the generated counterargument
            
        Raises:
            ArgumentGenerationException: If generation fails
        """
        persona_info = f" with persona: {persona.get('name', 'Unknown')}" if persona else ""
        self.logger.info(f"Starting counterargument generation for: {proposition[:100]}...{persona_info}")
        start_time = time.time()
        
        try:
            # Step 1: Generate and select claim
            if persona_claim:
                # Use pre-defined claim from persona
                self.logger.info("Step 1: Using persona claim")
                claim = persona_claim
                claim_candidates = [persona_claim]
            else:
                # Generate claim normally (or with persona context)
                self.logger.info("Step 1: Generating claim")
                claim, claim_candidates = self._generate_and_select_claim_with_persona(proposition, persona)
            
            # Step 2: Generate reasoning (with persona context)
            self.logger.info("Step 2: Generating reasoning")
            reasoning = self._generate_reasoning_with_persona(proposition, claim, persona)
            
            # Step 3: Generate concession (with persona context)
            self.logger.info("Step 3: Generating concession")
            concession = self._generate_concession_with_persona(proposition, claim, reasoning, persona)
            
            # Step 4: Generate final argument (with persona context)
            self.logger.info("Step 4: Generating final argument")
            final_argument = self._generate_final_argument_with_persona(
                proposition, claim, reasoning, concession, persona
            )
            
            # Create result
            components = ArgumentComponents(
                claim=claim,
                reasoning=reasoning,
                concession=concession,
                final_argument=final_argument,
                claim_candidates=claim_candidates
            )
            
            generation_time = time.time() - start_time
            
            result = ArgumentResult(
                proposition=proposition,
                components=components,
                generation_time=generation_time,
                metadata={
                    "model": self.llm_service.model,
                    "config": self.config.__dict__,
                    "persona": persona.get('name', 'None') if persona else 'None'
                }
            )
            
            self.logger.info(f"Counterargument generation completed in {generation_time:.2f}s")
            return result
            
        except Exception as e:
            self.logger.error(f"Counterargument generation failed: {str(e)}")
            raise ArgumentGenerationException(f"Failed to generate counterargument: {str(e)}")
    
    def _generate_and_select_claim_with_persona(self, proposition: str, persona: dict = None) -> tuple[str, List[str]]:
        """
        Generate multiple claim candidates and select the best one, optionally using persona context.
        
        Args:
            proposition: The proposition to refute
            persona: Optional persona dictionary for context
            
        Returns:
            Tuple of (selected_claim, all_candidates)
        """
        if persona is None:
            return self._generate_and_select_claim(proposition)
        
        # Use persona's predefined claim if available
        if persona.get('claim'):
            return persona['claim'], [persona['claim']]
        
        # Otherwise generate normally
        return self._generate_and_select_claim(proposition)

    def _generate_and_select_claim(self, proposition: str) -> tuple[str, List[str]]:
        """
        Generate multiple claim candidates and select the best one.
        
        Args:
            proposition: The proposition to refute
            
        Returns:
            Tuple of (selected_claim, all_candidates)
        """
        # Generate multiple claim candidates
        candidates = []
        prompt = self.prompt_manager.get_claim_generation_prompt(proposition)
        
        for i in range(self.config.num_claim_candidates):
            self.logger.debug(f"Generating claim candidate {i+1}/{self.config.num_claim_candidates}")
            
            try:
                candidate = self.llm_service.generate(
                    prompt,
                    temperature=self.config.claim_temperature,
                    max_tokens=self.config.max_tokens // 2  # Claims should be shorter
                )
                
                # Clean up the candidate
                candidate = self._clean_claim(candidate)
                if candidate and candidate not in candidates:
                    candidates.append(candidate)
                    
            except Exception as e:
                self.logger.warning(f"Failed to generate claim candidate {i+1}: {str(e)}")
        
        if not candidates:
            raise ArgumentGenerationException("Failed to generate any claim candidates")
        
        # If only one candidate, return it
        if len(candidates) == 1:
            return candidates[0], candidates
        
        # Rank and select the best claim
        best_claim = self._rank_and_select_claims(proposition, candidates)
        
        return best_claim, candidates
    
    def _clean_claim(self, claim: str) -> str:
        """
        Clean and format a generated claim.
        
        Args:
            claim: Raw claim text
            
        Returns:
            Cleaned claim text
        """
        # Remove common prefixes
        prefixes_to_remove = [
            "Claim:",
            "The claim is:",
            "My claim is:",
            "I claim that:",
            "Counter-claim:",
            "Counterargument:"
        ]
        
        for prefix in prefixes_to_remove:
            if claim.lower().startswith(prefix.lower()):
                claim = claim[len(prefix):].strip()
        
        # Remove quotes if the entire claim is quoted
        if claim.startswith('"') and claim.endswith('"'):
            claim = claim[1:-1].strip()
        
        # Ensure proper capitalization
        if claim and not claim[0].isupper():
            claim = claim[0].upper() + claim[1:]
        
        return claim.strip()
    
    def _rank_and_select_claims(self, proposition: str, candidates: List[str]) -> str:
        """
        Rank claim candidates and select the best one using majority voting.
        
        Args:
            proposition: The proposition to refute
            candidates: List of claim candidates
            
        Returns:
            The best claim according to ranking
        """
        if len(candidates) == 1:
            return candidates[0]
        
        votes = []
        ranking_prompt = self.prompt_manager.get_claim_ranking_prompt(proposition, candidates)
        
        # Perform multiple ranking votes
        for vote_num in range(self.config.num_ranking_votes):
            self.logger.debug(f"Ranking vote {vote_num+1}/{self.config.num_ranking_votes}")
            
            try:
                ranking_response = self.llm_service.generate(
                    ranking_prompt,
                    temperature=0.3  # Lower temperature for more consistent ranking
                )
                
                # Extract the selected claim from the response
                selected_claim = self._extract_best_claim(ranking_response, candidates)
                if selected_claim:
                    votes.append(selected_claim)
                    
            except Exception as e:
                self.logger.warning(f"Ranking vote {vote_num+1} failed: {str(e)}")
        
        if not votes:
            # Fallback to first candidate if ranking fails
            self.logger.warning("All ranking votes failed, using first candidate")
            return candidates[0]
        
        # Select claim with most votes
        vote_counts = Counter(votes)
        best_claim = vote_counts.most_common(1)[0][0]
        
        self.logger.debug(f"Selected claim with {vote_counts[best_claim]} votes: {best_claim[:50]}...")
        return best_claim
    
    def _extract_best_claim(self, ranking_response: str, candidates: List[str]) -> Optional[str]:
        """
        Extract the best claim from a ranking response.
        
        Args:
            ranking_response: Response from claim ranking
            candidates: List of candidate claims
            
        Returns:
            The selected claim, or None if extraction fails
        """
        # Look for "Best claim:" pattern
        best_claim_match = re.search(r'Best claim:\s*(.+?)(?:\n|$)', ranking_response, re.IGNORECASE)
        if best_claim_match:
            selected_text = best_claim_match.group(1).strip()
            
            # Find the candidate that best matches the selected text
            for candidate in candidates:
                if candidate.lower() in selected_text.lower() or selected_text.lower() in candidate.lower():
                    return candidate
        
        # Look for numbered selection (e.g., "1.", "2.", etc.)
        number_match = re.search(r'(?:claim\s*)?(\d+)', ranking_response.lower())
        if number_match:
            try:
                selected_num = int(number_match.group(1)) - 1  # Convert to 0-based index
                if 0 <= selected_num < len(candidates):
                    return candidates[selected_num]
            except ValueError:
                pass
        
        return None
    
    def _generate_reasoning(self, proposition: str, claim: str) -> str:
        """
        Generate detailed reasoning to support the claim.
        
        Args:
            proposition: The proposition to refute
            claim: The claim to support
            
        Returns:
            Generated reasoning text
        """
        prompt = self.prompt_manager.get_reasoning_generation_prompt(proposition, claim)
        
        reasoning = self.llm_service.generate(
            prompt,
            temperature=self.config.reasoning_temperature,
            max_tokens=self.config.max_tokens
        )
        
        return self._clean_reasoning(reasoning)
    
    def _generate_reasoning_with_persona(self, proposition: str, claim: str, persona: dict = None) -> str:
        """
        Generate detailed reasoning with optional persona context.
        
        Args:
            proposition: The proposition to refute
            claim: The claim to support
            persona: Optional persona dictionary for context
            
        Returns:
            Generated reasoning text
        """
        if persona is None:
            return self._generate_reasoning(proposition, claim)
        
        # Create persona-enhanced prompt
        base_prompt = self.prompt_manager.get_reasoning_generation_prompt(proposition, claim)
        
        # Add persona context (LLM4ArgGen style placeholder replacement)
        persona_context = f"\nContext: You are arguing from the perspective of {persona.get('description', 'an expert')}. " + \
                         f"Your background gives you unique insights into why {claim}."
        
        enhanced_prompt = base_prompt.replace("##input_proposition", proposition) + persona_context
        
        reasoning = self.llm_service.generate(
            enhanced_prompt,
            temperature=self.config.reasoning_temperature,
            max_tokens=self.config.max_tokens
        )
        
        return self._clean_reasoning(reasoning)
    
    def _clean_reasoning(self, reasoning: str) -> str:
        """
        Clean and format generated reasoning.
        
        Args:
            reasoning: Raw reasoning text
            
        Returns:
            Cleaned reasoning text
        """
        # Remove common prefixes
        prefixes_to_remove = [
            "Reasoning:",
            "The reasoning is:",
            "My reasoning:",
            "Here is the reasoning:"
        ]
        
        for prefix in prefixes_to_remove:
            if reasoning.lower().startswith(prefix.lower()):
                reasoning = reasoning[len(prefix):].strip()
        
        return reasoning.strip()
    
    def _generate_concession(self, proposition: str, claim: str, reasoning: str) -> str:
        """
        Generate concession acknowledging opposing viewpoints.
        
        Args:
            proposition: The proposition to refute
            claim: The generated claim
            reasoning: The generated reasoning
            
        Returns:
            Generated concession text
        """
        prompt = self.prompt_manager.get_concession_generation_prompt(
            proposition, claim, reasoning
        )
        
        concession = self.llm_service.generate(
            prompt,
            temperature=self.config.concession_temperature,
            max_tokens=self.config.max_tokens // 2  # Concessions should be shorter
        )
        
        return self._clean_concession(concession)
    
    def _generate_concession_with_persona(self, proposition: str, claim: str, reasoning: str, persona: dict = None) -> str:
        """
        Generate concession with optional persona context.
        
        Args:
            proposition: The proposition to refute
            claim: The generated claim
            reasoning: The generated reasoning
            persona: Optional persona dictionary for context
            
        Returns:
            Generated concession text
        """
        if persona is None:
            return self._generate_concession(proposition, claim, reasoning)
        
        # Create persona-enhanced prompt
        base_prompt = self.prompt_manager.get_concession_generation_prompt(
            proposition, claim, reasoning
        )
        
        # Add persona context
        persona_context = f"\nContext: As {persona.get('description', 'an expert')}, " + \
                         f"acknowledge valid points from the opposing perspective while maintaining your stance."
        
        enhanced_prompt = base_prompt.replace("##input_proposition", proposition) + persona_context
        
        concession = self.llm_service.generate(
            enhanced_prompt,
            temperature=self.config.concession_temperature,
            max_tokens=self.config.max_tokens // 2
        )
        
        return self._clean_concession(concession)
    
    def _clean_concession(self, concession: str) -> str:
        """
        Clean and format generated concession.
        
        Args:
            concession: Raw concession text
            
        Returns:
            Cleaned concession text
        """
        # Remove common prefixes
        prefixes_to_remove = [
            "Concession:",
            "The concession is:",
            "Concession statement:",
            "However,",
            "Although,"
        ]
        
        for prefix in prefixes_to_remove:
            if concession.lower().startswith(prefix.lower()):
                concession = concession[len(prefix):].strip()
        
        return concession.strip()
    
    def _generate_final_argument(self, proposition: str, claim: str, 
                                reasoning: str, concession: str) -> str:
        """
        Generate the final integrated argument.
        
        Args:
            proposition: The proposition to refute
            claim: The generated claim
            reasoning: The generated reasoning
            concession: The generated concession
            
        Returns:
            Final integrated argument
        """
        prompt = self.prompt_manager.get_argument_generation_prompt(
            proposition, claim, reasoning, concession
        )
        
        final_argument = self.llm_service.generate(
            prompt,
            temperature=self.config.argument_temperature,
            max_tokens=self.config.max_tokens * 2  # Final argument can be longer
        )
        
        return self._clean_final_argument(final_argument)
    
    def _generate_final_argument_with_persona(self, proposition: str, claim: str, 
                                            reasoning: str, concession: str, persona: dict = None) -> str:
        """
        Generate the final integrated argument with optional persona context.
        
        Args:
            proposition: The proposition to refute
            claim: The generated claim
            reasoning: The generated reasoning
            concession: The generated concession
            persona: Optional persona dictionary for context
            
        Returns:
            Final integrated argument
        """
        if persona is None:
            return self._generate_final_argument(proposition, claim, reasoning, concession)
        
        # Create persona-enhanced prompt with story template
        try:
            # Try to use the story-enhanced template first
            story_template_path = self.prompt_manager.prompts_dir / "argument_generation_with_stories.txt"
            if story_template_path.exists():
                with open(story_template_path, 'r', encoding='utf-8') as f:
                    base_prompt = f.read()
                    base_prompt = base_prompt.replace("##claim", claim)
                    base_prompt = base_prompt.replace("##reasoning", reasoning)
                    base_prompt = base_prompt.replace("##concession", concession)
            else:
                # Fallback to regular template
                base_prompt = self.prompt_manager.get_argument_generation_prompt(
                    proposition, claim, reasoning, concession
                )
        except Exception:
            # Fallback to regular template if anything goes wrong
            base_prompt = self.prompt_manager.get_argument_generation_prompt(
                proposition, claim, reasoning, concession
            )
        
        # Add detailed persona context with specific storytelling instructions
        persona_name = persona.get('name', 'an expert')
        persona_desc = persona.get('description', 'with relevant expertise')
        
        persona_context = f"\n\n**PERSONA INSTRUCTIONS:**\n" + \
                         f"You are {persona_name}: {persona_desc}\n\n" + \
                         f"**STORYTELLING REQUIREMENTS:**\n" + \
                         f"1. Include at least 2-3 personal anecdotes/experiences that are authentic to your background\n" + \
                         f"2. Each story should have specific details: names (can be anonymized), dates/timeframes, locations, concrete outcomes\n" + \
                         f"3. Use first-person narrative with phrases like:\n" + \
                         f"   - 'In my {self._get_experience_years(persona_desc)} years as...'\n" + \
                         f"   - 'I recall a specific incident when...'\n" + \
                         f"   - 'During my work on [specific project/case]...'\n" + \
                         f"   - 'A client once told me...'\n" + \
                         f"   - 'I witnessed firsthand how...'\n" + \
                         f"4. Include dialogue when relevant: direct quotes from colleagues, clients, or stakeholders\n" + \
                         f"5. Mention specific numbers, statistics, or measurable outcomes from your experiences\n" + \
                         f"6. Show emotional impact and human consequences of the issues you've encountered\n" + \
                         f"7. Connect each story directly back to why you oppose the proposition\n\n" + \
                         f"**AUTHENTICITY GUIDELINES:**\n" + \
                         f"- Draw from the realistic scenarios someone in your position would encounter\n" + \
                         f"- Reference industry-specific challenges, terminology, and contexts\n" + \
                         f"- Include both successful interventions and concerning failures you've observed\n" + \
                         f"- Balance professional expertise with personal conviction\n\n" + \
                         f"Write as if you're presenting to a policy committee, combining rigorous analysis with compelling human stories."
        
        enhanced_prompt = base_prompt.replace("##input_proposition", proposition) + persona_context
        
        final_argument = self.llm_service.generate(
            enhanced_prompt,
            temperature=self.config.argument_temperature,
            max_tokens=min(self.config.max_tokens * 3, 4000)  # Allow longer arguments for report format
        )
        
        return self._clean_final_argument(final_argument)
    
    def _get_experience_years(self, persona_description: str) -> str:
        """
        Extract or infer experience years from persona description.
        
        Args:
            persona_description: Description of the persona
            
        Returns:
            String representing years of experience
        """
        import re
        
        # Look for explicit year mentions
        year_patterns = [
            r'(\d+)\s*years?',
            r'(\d+)\s*decades?',
            r'over\s*(\d+)',
            r'more than\s*(\d+)'
        ]
        
        for pattern in year_patterns:
            match = re.search(pattern, persona_description.lower())
            if match:
                years = int(match.group(1))
                if 'decade' in pattern:
                    years *= 10
                return str(years)
        
        # Infer from professional titles/positions
        senior_indicators = ['senior', 'chief', 'director', 'professor', 'veteran', 'experienced']
        junior_indicators = ['junior', 'assistant', 'new', 'recent', 'emerging']
        
        desc_lower = persona_description.lower()
        
        if any(indicator in desc_lower for indicator in senior_indicators):
            return "15+"
        elif any(indicator in desc_lower for indicator in junior_indicators):
            return "3-5"
        else:
            return "10"  # Default assumption
    
    def _clean_final_argument(self, argument: str) -> str:
        """
        Clean and format the final argument.
        
        Args:
            argument: Raw final argument text
            
        Returns:
            Cleaned final argument text
        """
        # Remove common prefixes
        prefixes_to_remove = [
            "Final Counterargument:",
            "Counterargument:",
            "Final Argument:",
            "The counterargument is:",
            "My counterargument:"
        ]
        
        for prefix in prefixes_to_remove:
            if argument.lower().startswith(prefix.lower()):
                argument = argument[len(prefix):].strip()
        
        return argument.strip()
    
    def set_config(self, config: GenerationConfig):
        """
        Update the generation configuration.
        
        Args:
            config: New configuration
        """
        self.config = config
        self.logger.info("Generation configuration updated")
    
    def get_generation_stats(self) -> dict:
        """
        Get statistics about the generation process.
        
        Returns:
            Dictionary with generation statistics
        """
        return {
            "model": self.llm_service.model,
            "config": self.config.__dict__,
            "available_templates": self.prompt_manager.list_templates()
        }

