"""
Data models for the AMERICANO argument generation system.
"""

from dataclasses import dataclass
from typing import List, Optional, Dict, Any
import time


@dataclass
class ArgumentComponents:
    """Container for the components of an argument."""
    claim: str
    reasoning: str
    concession: str
    final_argument: str
    
    # Optional metadata
    claim_candidates: Optional[List[str]] = None
    generation_metadata: Optional[Dict[str, Any]] = None


@dataclass
class ArgumentResult:
    """Complete result of argument generation."""
    proposition: str
    components: ArgumentComponents
    generation_time: float
    metadata: Optional[Dict[str, Any]] = None
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for serialization."""
        return {
            "proposition": self.proposition,
            "components": {
                "claim": self.components.claim,
                "reasoning": self.components.reasoning,
                "concession": self.components.concession,
                "final_argument": self.components.final_argument,
                "claim_candidates": self.components.claim_candidates,
                "generation_metadata": self.components.generation_metadata
            },
            "generation_time": self.generation_time,
            "metadata": self.metadata
        }


@dataclass
class GenerationConfig:
    """Configuration for argument generation."""
    num_claim_candidates: int = 5
    num_ranking_votes: int = 3
    temperature: float = 0.7
    max_tokens: int = 512
    model: str = "gpt-4"
    
    # Prompt-specific settings
    claim_temperature: float = 0.8
    reasoning_temperature: float = 0.7
    concession_temperature: float = 0.6
    argument_temperature: float = 0.7


@dataclass
class LLMResponse:
    """Response from LLM service."""
    content: str
    model: str
    usage_tokens: Optional[int] = None
    finish_reason: Optional[str] = None
    response_time: Optional[float] = None


class AmericanoException(Exception):
    """Base exception for AMERICANO system."""
    pass


class LLMServiceException(AmericanoException):
    """Exception for LLM service errors."""
    pass


class PromptManagerException(AmericanoException):
    """Exception for prompt management errors."""
    pass


class ArgumentGenerationException(AmericanoException):
    """Exception for argument generation errors."""
    pass

