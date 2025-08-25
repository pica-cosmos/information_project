"""
Prompt management for the AMERICANO argument generation system.
"""

import os
import logging
from typing import Dict, List
from data_models import PromptManagerException


class PromptManager:
    """Manager for prompt templates and generation."""
    
    def __init__(self, prompts_dir: str = "prompts"):
        """
        Initialize prompt manager.
        
        Args:
            prompts_dir: Directory containing prompt template files
        """
        self.prompts_dir = prompts_dir
        self.logger = logging.getLogger(__name__)
        self.templates = {}
        
        # Load all prompt templates
        self._load_templates()
    
    def _load_templates(self):
        """Load prompt templates from files."""
        template_files = {
            "claim_generation": "claim_generation.txt",
            "claim_ranking": "claim_ranking.txt",
            "reasoning_generation": "reasoning_generation.txt",
            "concession_generation": "concession_generation.txt",
            "argument_generation": "argument_generation_with_stories.txt"
        }
        
        for template_name, file_name in template_files.items():
            file_path = os.path.join(self.prompts_dir, file_name)
            
            try:
                with open(file_path, 'r', encoding='utf-8') as f:
                    template_content = f.read().strip()
                    self.templates[template_name] = template_content
                    self.logger.debug(f"Loaded template: {template_name}")
            
            except FileNotFoundError:
                error_msg = f"Template file not found: {file_path}"
                self.logger.error(error_msg)
                raise PromptManagerException(error_msg)
            
            except Exception as e:
                error_msg = f"Error loading template {template_name}: {str(e)}"
                self.logger.error(error_msg)
                raise PromptManagerException(error_msg)
        
        self.logger.info(f"Loaded {len(self.templates)} prompt templates")
    
    def get_claim_generation_prompt(self, proposition: str) -> str:
        """
        Generate prompt for claim generation.
        
        Args:
            proposition: The input proposition to refute
            
        Returns:
            Formatted prompt for claim generation
        """
        template = self.templates.get("claim_generation")
        if not template:
            raise PromptManagerException("Claim generation template not found")
        
        return template.format(proposition=proposition)
    
    def get_claim_ranking_prompt(self, proposition: str, claims: List[str]) -> str:
        """
        Generate prompt for claim ranking.
        
        Args:
            proposition: The input proposition
            claims: List of claim candidates to rank
            
        Returns:
            Formatted prompt for claim ranking
        """
        template = self.templates.get("claim_ranking")
        if not template:
            raise PromptManagerException("Claim ranking template not found")
        
        # Format claims as numbered list
        claims_text = ""
        for i, claim in enumerate(claims, 1):
            claims_text += f"{i}. {claim}\n"
        
        return template.format(
            proposition=proposition,
            claims=claims_text.strip()
        )
    
    def get_reasoning_generation_prompt(self, proposition: str, claim: str) -> str:
        """
        Generate prompt for reasoning generation.
        
        Args:
            proposition: The input proposition
            claim: The selected claim to support
            
        Returns:
            Formatted prompt for reasoning generation
        """
        template = self.templates.get("reasoning_generation")
        if not template:
            raise PromptManagerException("Reasoning generation template not found")
        
        return template.format(
            proposition=proposition,
            claim=claim
        )
    
    def get_concession_generation_prompt(self, proposition: str, claim: str, 
                                       reasoning: str) -> str:
        """
        Generate prompt for concession generation.
        
        Args:
            proposition: The input proposition
            claim: The generated claim
            reasoning: The generated reasoning
            
        Returns:
            Formatted prompt for concession generation
        """
        template = self.templates.get("concession_generation")
        if not template:
            raise PromptManagerException("Concession generation template not found")
        
        return template.format(
            proposition=proposition,
            claim=claim,
            reasoning=reasoning
        )
    
    def get_argument_generation_prompt(self, proposition: str, claim: str,
                                     reasoning: str, concession: str) -> str:
        """
        Generate prompt for final argument generation.
        
        Args:
            proposition: The input proposition
            claim: The generated claim
            reasoning: The generated reasoning
            concession: The generated concession
            
        Returns:
            Formatted prompt for argument generation
        """
        template = self.templates.get("argument_generation")
        if not template:
            raise PromptManagerException("Argument generation template not found")
        
        return template.format(
            proposition=proposition,
            claim=claim,
            reasoning=reasoning,
            concession=concession
        )
    
    def get_template(self, template_name: str) -> str:
        """
        Get raw template by name.
        
        Args:
            template_name: Name of the template
            
        Returns:
            Raw template content
        """
        template = self.templates.get(template_name)
        if not template:
            raise PromptManagerException(f"Template not found: {template_name}")
        
        return template
    
    def load_prompt(self, file_path: str) -> str:
        """
        Load prompt from file path.
        
        Args:
            file_path: Path to prompt file (relative to prompts_dir)
            
        Returns:
            Prompt content
        """
        full_path = os.path.join(self.prompts_dir, file_path)
        
        try:
            with open(full_path, 'r', encoding='utf-8') as f:
                content = f.read().strip()
                self.logger.debug(f"Loaded prompt from: {file_path}")
                return content
        
        except FileNotFoundError:
            error_msg = f"Prompt file not found: {full_path}"
            self.logger.error(error_msg)
            raise PromptManagerException(error_msg)
        
        except Exception as e:
            error_msg = f"Error loading prompt {file_path}: {str(e)}"
            self.logger.error(error_msg)
            raise PromptManagerException(error_msg)
    
    def list_templates(self) -> List[str]:
        """
        List all available template names.
        
        Returns:
            List of template names
        """
        return list(self.templates.keys())
    
    def reload_templates(self):
        """Reload all templates from files."""
        self.logger.info("Reloading prompt templates")
        self.templates.clear()
        self._load_templates()
    
    def validate_template(self, template_name: str, **kwargs) -> bool:
        """
        Validate that a template can be formatted with given arguments.
        
        Args:
            template_name: Name of the template to validate
            **kwargs: Arguments to format the template with
            
        Returns:
            True if template can be formatted successfully
        """
        try:
            template = self.get_template(template_name)
            template.format(**kwargs)
            return True
        except Exception as e:
            self.logger.error(f"Template validation failed for {template_name}: {str(e)}")
            return False
    
    def get_template_variables(self, template_name: str) -> List[str]:
        """
        Extract variable names from a template.
        
        Args:
            template_name: Name of the template
            
        Returns:
            List of variable names found in the template
        """
        import re
        
        template = self.get_template(template_name)
        
        # Find all variables in format {variable_name}
        variables = re.findall(r'\{([^}]+)\}', template)
        
        return list(set(variables))  # Remove duplicates


class DynamicPromptManager(PromptManager):
    """Extended prompt manager with dynamic prompt generation capabilities."""
    
    def __init__(self, prompts_dir: str = "prompts"):
        super().__init__(prompts_dir)
        self.context_modifiers = {}
    
    def add_context_modifier(self, name: str, modifier_func):
        """
        Add a context modifier function.
        
        Args:
            name: Name of the modifier
            modifier_func: Function that takes (template, context) and returns modified template
        """
        self.context_modifiers[name] = modifier_func
        self.logger.info(f"Added context modifier: {name}")
    
    def generate_contextual_prompt(self, template_name: str, context: Dict, **kwargs) -> str:
        """
        Generate a prompt with contextual modifications.
        
        Args:
            template_name: Name of the base template
            context: Context information for modifications
            **kwargs: Template formatting arguments
            
        Returns:
            Contextually modified and formatted prompt
        """
        base_template = self.get_template(template_name)
        
        # Apply context modifiers
        for modifier_name, modifier_func in self.context_modifiers.items():
            if context.get(modifier_name):
                base_template = modifier_func(base_template, context)
        
        # Format with provided arguments
        return base_template.format(**kwargs)
    
    def enhance_for_domain(self, template: str, domain: str) -> str:
        """
        Enhance template for specific domain.
        
        Args:
            template: Base template
            domain: Domain name (e.g., "legal", "academic", "political")
            
        Returns:
            Domain-enhanced template
        """
        domain_enhancements = {
            "legal": "\nConsider legal precedents and statutory requirements in your response.",
            "academic": "\nProvide scholarly evidence and cite relevant research where appropriate.",
            "political": "\nConsider policy implications and societal impact in your analysis.",
            "ethical": "\nExamine the ethical dimensions and moral implications of the argument."
        }
        
        enhancement = domain_enhancements.get(domain.lower(), "")
        if enhancement:
            return template + enhancement
        
        return template

