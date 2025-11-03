"""LLM Integration for NL2SQL."""
from typing import Optional, Dict, Any
import logging
import os

# Note: Import libraries conditionally to avoid errors if not installed
try:
    from langchain.llms import OpenAI
    from langchain.chat_models import ChatOpenAI
    LANGCHAIN_AVAILABLE = True
except ImportError:
    LANGCHAIN_AVAILABLE = False
    OpenAI = None
    ChatOpenAI = None

try:
    import openai
    OPENAI_AVAILABLE = True
except ImportError:
    OPENAI_AVAILABLE = False
    openai = None

try:
    import anthropic
    ANTHROPIC_AVAILABLE = True
except ImportError:
    ANTHROPIC_AVAILABLE = False
    anthropic = None

logger = logging.getLogger(__name__)


class LLMIntegration:
    """LLM integration for multiple providers."""
    
    def __init__(
        self,
        provider: str = "openai",
        model_name: Optional[str] = None
    ):
        """
        Initialize LLM integration.
        
        Args:
            provider: LLM provider (openai, anthropic, llama)
            model_name: Specific model name
        """
        self.provider = provider.lower()
        self.model_name = model_name
        
        if self.provider == "openai":
            if OPENAI_AVAILABLE:
                self.client = openai.OpenAI(api_key=os.getenv('OPENAI_API_KEY', ''))
                self.model_name = model_name or "gpt-4-turbo-preview"
                logger.info(f"Initialized OpenAI with model {self.model_name}")
            else:
                self.client = None
                logger.warning("OpenAI library not available - using mock")
        
        elif self.provider == "anthropic":
            if ANTHROPIC_AVAILABLE:
                self.client = anthropic.Anthropic(api_key=os.getenv('ANTHROPIC_API_KEY', ''))
                self.model_name = model_name or "claude-3-opus-20240229"
                logger.info(f"Initialized Anthropic with model {self.model_name}")
            else:
                self.client = None
                logger.warning("Anthropic library not available - using mock")
        
        elif self.provider == "llama":
            # Local Llama model integration
            self.client = None
            self.model_name = model_name or "llama-2-70b"
            logger.warning("Llama integration not fully implemented - using mock")
        
        else:
            self.client = None
            logger.warning(f"Unknown provider {provider} - using mock")
    
    async def generate(self, prompt: str, max_tokens: int = 1000) -> str:
        """
        Generate text from prompt.
        
        Args:
            prompt: Input prompt
            max_tokens: Maximum tokens to generate
            
        Returns:
            Generated text
        """
        try:
            if self.provider == "openai" and self.client:
                response = self.client.chat.completions.create(
                    model=self.model_name,
                    messages=[
                        {"role": "system", "content": "You are a SQL expert assistant."},
                        {"role": "user", "content": prompt}
                    ],
                    max_tokens=max_tokens,
                    temperature=0.1  # Low temperature for deterministic SQL generation
                )
                return response.choices[0].message.content.strip()
            
            elif self.provider == "anthropic" and self.client:
                message = self.client.messages.create(
                    model=self.model_name,
                    max_tokens=max_tokens,
                    temperature=0.1,
                    messages=[
                        {"role": "user", "content": prompt}
                    ]
                )
                return message.content[0].text.strip()
            
            else:
                # Mock response for testing
                logger.warning("Using mock LLM response")
                return self._mock_generate(prompt)
        
        except Exception as e:
            logger.error(f"Error generating with LLM: {e}")
            return f"[Error: {str(e)}]"
    
    def _mock_generate(self, prompt: str) -> str:
        """Mock LLM generation for testing."""
        # Simple mock based on prompt content
        if "intent" in prompt.lower():
            return "SELECT"
        elif "entities" in prompt.lower():
            return "customers, orders, sales"
        elif "sql" in prompt.lower() or "query" in prompt.lower():
            return "SELECT * FROM customers LIMIT 10;"
        else:
            return "Mock response"

