"""
Configuration management for the AMERICANO argument generation system.
"""

import os
from typing import Optional
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()


class Config:
    """Configuration class for AMERICANO system."""
    
    # OpenAI API settings
    OPENAI_API_KEY: str = os.getenv("OPENAI_API_KEY", "")
    DEFAULT_MODEL: str = os.getenv("DEFAULT_MODEL", "gpt-3.5-turbo")
    
    # File paths
    PROMPTS_DIR: str = os.getenv("PROMPTS_DIR", "prompts")
    EXAMPLES_DIR: str = os.getenv("EXAMPLES_DIR", "examples")
    
    # Generation parameters
    NUM_CLAIM_CANDIDATES: int = int(os.getenv("NUM_CLAIM_CANDIDATES", "5"))
    NUM_RANKING_VOTES: int = int(os.getenv("NUM_RANKING_VOTES", "3"))
    
    # LLM parameters
    TEMPERATURE: float = float(os.getenv("TEMPERATURE", "0.7"))
    MAX_TOKENS: int = int(os.getenv("MAX_TOKENS", "512"))
    
    # Component-specific temperatures
    CLAIM_TEMPERATURE: float = float(os.getenv("CLAIM_TEMPERATURE", "0.8"))
    REASONING_TEMPERATURE: float = float(os.getenv("REASONING_TEMPERATURE", "0.7"))
    CONCESSION_TEMPERATURE: float = float(os.getenv("CONCESSION_TEMPERATURE", "0.6"))
    ARGUMENT_TEMPERATURE: float = float(os.getenv("ARGUMENT_TEMPERATURE", "0.7"))
    
    # Logging
    LOG_LEVEL: str = os.getenv("LOG_LEVEL", "INFO")
    LOG_FILE: str = os.getenv("LOG_FILE", "americano.log")
    
    # Rate limiting
    REQUESTS_PER_MINUTE: int = int(os.getenv("REQUESTS_PER_MINUTE", "60"))
    
    # Retry settings
    MAX_RETRIES: int = int(os.getenv("MAX_RETRIES", "3"))
    RETRY_DELAY: float = float(os.getenv("RETRY_DELAY", "1.0"))
    
    @classmethod
    def validate(cls) -> bool:
        """Validate configuration settings."""
        if not cls.OPENAI_API_KEY:
            raise ValueError("OPENAI_API_KEY is required")
        
        if cls.NUM_CLAIM_CANDIDATES < 1:
            raise ValueError("NUM_CLAIM_CANDIDATES must be at least 1")
        
        if cls.NUM_RANKING_VOTES < 1:
            raise ValueError("NUM_RANKING_VOTES must be at least 1")
        
        if not (0.0 <= cls.TEMPERATURE <= 2.0):
            raise ValueError("TEMPERATURE must be between 0.0 and 2.0")
        
        if cls.MAX_TOKENS < 1:
            raise ValueError("MAX_TOKENS must be at least 1")
        
        return True
    
    @classmethod
    def get_generation_config(cls):
        """Get generation configuration object."""
        from data_models import GenerationConfig
        
        return GenerationConfig(
            num_claim_candidates=cls.NUM_CLAIM_CANDIDATES,
            num_ranking_votes=cls.NUM_RANKING_VOTES,
            temperature=cls.TEMPERATURE,
            max_tokens=cls.MAX_TOKENS,
            model=cls.DEFAULT_MODEL,
            claim_temperature=cls.CLAIM_TEMPERATURE,
            reasoning_temperature=cls.REASONING_TEMPERATURE,
            concession_temperature=cls.CONCESSION_TEMPERATURE,
            argument_temperature=cls.ARGUMENT_TEMPERATURE
        )


# Validate configuration on import
Config.validate()

