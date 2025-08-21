"""
LLM service for interfacing with OpenAI API.
"""

import time
import logging
from typing import Optional, Dict, Any
from openai import OpenAI
from data_models import LLMResponse, LLMServiceException
from config import Config


class LLMService:
    """Service for interacting with Large Language Models via OpenAI API."""
    
    def __init__(self, api_key: str, model: str = "gpt-4"):
        """
        Initialize LLM service.
        
        Args:
            api_key: OpenAI API key
            model: Model name to use (default: gpt-4)
        """
        self.client = OpenAI(api_key=api_key)
        self.model = model
        self.logger = logging.getLogger(__name__)
        
        # Default parameters
        self.default_params = {
            "temperature": Config.TEMPERATURE,
            "max_tokens": Config.MAX_TOKENS,
            "top_p": 1.0,
            "frequency_penalty": 0.0,
            "presence_penalty": 0.0
        }
    
    def generate(self, prompt: str, **kwargs) -> str:
        """
        Generate text using the LLM.
        
        Args:
            prompt: Input prompt
            **kwargs: Additional parameters for the API call
            
        Returns:
            Generated text content
            
        Raises:
            LLMServiceException: If API call fails
        """
        try:
            response = self._make_api_call(prompt, **kwargs)
            return response.content
        except Exception as e:
            self.logger.error(f"LLM generation failed: {str(e)}")
            raise LLMServiceException(f"Failed to generate text: {str(e)}")
    
    def generate_with_response(self, prompt: str, **kwargs) -> LLMResponse:
        """
        Generate text and return full response object.
        
        Args:
            prompt: Input prompt
            **kwargs: Additional parameters for the API call
            
        Returns:
            LLMResponse object with content and metadata
            
        Raises:
            LLMServiceException: If API call fails
        """
        try:
            return self._make_api_call(prompt, **kwargs)
        except Exception as e:
            self.logger.error(f"LLM generation failed: {str(e)}")
            raise LLMServiceException(f"Failed to generate text: {str(e)}")
    
    def _make_api_call(self, prompt: str, **kwargs) -> LLMResponse:
        """
        Make the actual API call to OpenAI.
        
        Args:
            prompt: Input prompt
            **kwargs: Additional parameters
            
        Returns:
            LLMResponse object
        """
        # Merge default parameters with provided kwargs
        params = {**self.default_params, **kwargs}
        
        # Log the request
        self.logger.debug(f"Making API call with model: {self.model}")
        self.logger.debug(f"Prompt length: {len(prompt)} characters")
        
        start_time = time.time()
        
        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[{"role": "user", "content": prompt}],
                **params
            )
            
            response_time = time.time() - start_time
            
            # Extract response data
            content = response.choices[0].message.content.strip()
            usage_tokens = response.usage.total_tokens if response.usage else None
            finish_reason = response.choices[0].finish_reason
            
            # Log the response
            self.logger.debug(f"API call completed in {response_time:.2f}s")
            self.logger.debug(f"Response length: {len(content)} characters")
            if usage_tokens:
                self.logger.debug(f"Tokens used: {usage_tokens}")
            
            return LLMResponse(
                content=content,
                model=self.model,
                usage_tokens=usage_tokens,
                finish_reason=finish_reason,
                response_time=response_time
            )
            
        except Exception as e:
            response_time = time.time() - start_time
            self.logger.error(f"API call failed after {response_time:.2f}s: {str(e)}")
            raise
    
    def generate_multiple(self, prompts: list, **kwargs) -> list:
        """
        Generate text for multiple prompts.
        
        Args:
            prompts: List of input prompts
            **kwargs: Additional parameters for API calls
            
        Returns:
            List of generated text strings
        """
        results = []
        for i, prompt in enumerate(prompts):
            try:
                self.logger.debug(f"Processing prompt {i+1}/{len(prompts)}")
                result = self.generate(prompt, **kwargs)
                results.append(result)
            except Exception as e:
                self.logger.error(f"Failed to process prompt {i+1}: {str(e)}")
                results.append("")  # Add empty string for failed generations
        
        return results
    
    def estimate_cost(self, prompt: str, **kwargs) -> float:
        """
        Estimate the cost of a generation request.
        
        Args:
            prompt: Input prompt
            **kwargs: Additional parameters
            
        Returns:
            Estimated cost in USD
        """
        # Rough token estimation (4 characters per token)
        input_tokens = len(prompt) // 4
        max_tokens = kwargs.get("max_tokens", self.default_params["max_tokens"])
        
        # GPT-4 pricing (approximate)
        input_cost_per_token = 0.00003  # $0.03 per 1K tokens
        output_cost_per_token = 0.00006  # $0.06 per 1K tokens
        
        estimated_cost = (input_tokens * input_cost_per_token + 
                         max_tokens * output_cost_per_token)
        
        return estimated_cost
    
    def set_model(self, model: str):
        """
        Change the model being used.
        
        Args:
            model: New model name
        """
        self.model = model
        self.logger.info(f"Model changed to: {model}")
    
    def set_default_params(self, **kwargs):
        """
        Update default parameters.
        
        Args:
            **kwargs: Parameters to update
        """
        self.default_params.update(kwargs)
        self.logger.info(f"Default parameters updated: {kwargs}")

    """ 使用例
    from llm_service import LLMService
    from config import Config

    # AMERICANOのサービスを作成
    llm_service = LLMService(Config.OPENAI_API_KEY)

    # LLM4ArgGenと同じ方法で呼び出し
    result = llm_service.openai_generate("Hello", model="chatgpt", temperature=0.7)
    """
    def openai_generate(self, input_prompt: str, model: str = None, temperature: float = None, max_tokens: int = None) -> str:
        """
        Legacy compatibility method matching LLM4ArgGen openai_generation.py interface.
        
        Args:
            input_prompt: Input prompt
            model: Model name (supports "chatgpt", "gpt4" for compatibility)
            temperature: Generation temperature
            max_tokens: Maximum tokens to generate
            
        Returns:
            Generated text content (string), or None if failed
        """
        # Model name conversion for compatibility
        if model == "chatgpt":
            model = "gpt-3.5-turbo"
        elif model == "gpt4":
            model = "gpt-4"
        elif model is None:
            model = self.model
        
        # Temporarily change model if different
        original_model = self.model
        if model != self.model:
            self.model = model
            
        # Parameter overrides
        params = {}
        if temperature is not None:
            params['temperature'] = temperature
        if max_tokens is not None:
            params['max_tokens'] = max_tokens
            
        try:
            # Use existing generate method with compatibility wrapper
            result = self.generate(input_prompt, **params)
            return result
        except Exception as e:
            self.logger.error(f"Legacy openai_generate failed: {str(e)}")
            return None
        finally:
            # Restore original model
            self.model = original_model


class RateLimitedLLMService(LLMService):
    """LLM service with rate limiting capabilities."""
    
    def __init__(self, api_key: str, model: str = "gpt-4", 
                 requests_per_minute: int = 60):
        """
        Initialize rate-limited LLM service.
        
        Args:
            api_key: OpenAI API key
            model: Model name to use
            requests_per_minute: Maximum requests per minute
        """
        super().__init__(api_key, model)
        self.requests_per_minute = requests_per_minute
        self.request_times = []
    
    def _check_rate_limit(self):
        """Check if we're within rate limits."""
        current_time = time.time()
        
        # Remove requests older than 1 minute
        self.request_times = [t for t in self.request_times 
                             if current_time - t < 60]
        
        # Check if we're at the limit
        if len(self.request_times) >= self.requests_per_minute:
            sleep_time = 60 - (current_time - self.request_times[0])
            if sleep_time > 0:
                self.logger.info(f"Rate limit reached, sleeping for {sleep_time:.2f}s")
                time.sleep(sleep_time)
                self._check_rate_limit()  # Recursive check after sleep
    
    def _make_api_call(self, prompt: str, **kwargs) -> LLMResponse:
        """Make API call with rate limiting."""
        self._check_rate_limit()
        
        # Record this request
        self.request_times.append(time.time())
        
        return super()._make_api_call(prompt, **kwargs)

