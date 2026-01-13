"""Multi-provider LLM service supporting Gemini and Groq."""

import json
import logging
from typing import Any, Dict, List, Optional

import google.generativeai as genai

from src.config import get_settings
from src.logging_config import get_caller_info
from src.tracing import trace_span, add_span_attributes


class LLMService:
    """Service for interacting with LLMs (Gemini or Groq)."""

    def __init__(
        self,
        provider: str = "gemini",
        model_name: Optional[str] = None,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
        api_key: Optional[str] = None,
    ):
        """Initialize LLM service.

        Args:
            provider: LLM provider ("gemini" or "groq")
            model_name: Model name override
            temperature: Default temperature
            max_tokens: Default max tokens
            api_key: API key (Gemini or Groq, defaults to settings)
        """
        settings = get_settings()
        self.provider = provider
        self.temperature = temperature if temperature is not None else settings.llm_temperature
        self.max_tokens = max_tokens if max_tokens is not None else settings.llm_max_tokens
        
        # Set model name based on provider and override
        if self.provider == "groq":
            self.model_name = model_name or settings.groq_model
        else: # Default to gemini
            self.model_name = model_name or settings.gemini_model

        # Get appropriate API key
        if self.provider == "groq":
            self.api_key = api_key or settings.groq_api_key
        else:
            self.api_key = api_key or settings.gemini_api_key
        # Check if LLM is enabled
        self.enabled = settings.llm_enabled and bool(self.api_key)

        if self.enabled:
            if self.provider == "groq":
                self._init_groq()
            else:
                self._init_gemini()
        else:
            self.model = None
            self.client = None
    
    def _detect_provider(self, model_name: str) -> str:
        """Detect provider based on model name.
        
        Args:
            model_name: Model name
            
        Returns:
            Provider name ('gemini' or 'groq')
        """
        groq_models = ["moonshotai/", "kimi-", "llama", "mixtral", "gemma"]
        if any(model_name.startswith(prefix) or prefix in model_name for prefix in groq_models):
            return "groq"
        return "gemini"
    
    def _init_gemini(self):
        """Initialize Gemini provider."""
        genai.configure(api_key=self.api_key)
        self.model = genai.GenerativeModel(self.model_name)
        self.client = None
    
    def _init_groq(self):
        """Initialize Groq provider."""
        try:
            from groq import AsyncGroq
            self.client = AsyncGroq(api_key=self.api_key)
            self.model = None
        except ImportError:
            raise RuntimeError(
                "Groq package not installed. Install with: pip install groq"
            )

    async def generate(
        self,
        prompt: str,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
        system_instruction: Optional[str] = None,
    ) -> str:
        """Generate text using configured LLM provider.

        Args:
            prompt: Input prompt
            temperature: Temperature for generation
            max_tokens: Maximum tokens to generate
            system_instruction: System instruction for the model

        Returns:
            Generated text

        Raises:
            RuntimeError: If LLM is not enabled or generation fails
        """
        if not self.enabled:
            raise RuntimeError("LLM service is not enabled")

        # Get LLM logger and caller info
        llm_logger = logging.getLogger("llm_calls")
        caller_info = get_caller_info()
        
        with trace_span(
            "LLMService.generate",
            attributes={
                "llm.provider": self.provider,
                "llm.model": self.model_name,
                "llm.temperature": temperature or self.temperature,
                "llm.max_tokens": max_tokens or self.max_tokens,
                "llm.prompt_length": len(prompt),
                "llm.has_system_instruction": system_instruction is not None,
            },
        ):
            # Log the request with caller context
            llm_logger.info(
                f"\n{'='*80}\n"
                f"LLM REQUEST\n"
                f"Provider: {self.provider}\n"
                f"Model: {self.model_name}\n"
                f"Temperature: {temperature or self.temperature}\n"
                f"Max Tokens: {max_tokens or self.max_tokens}\n"
                f"{'='*80}\n"
                f"PROMPT:\n{prompt}\n"
                f"{'='*80}",
                extra=caller_info
            )

            try:
                if self.provider == "groq":
                    response = await self._generate_groq(
                        prompt, temperature, max_tokens, system_instruction
                    )
                else:
                    response = await self._generate_gemini(
                        prompt, temperature, max_tokens, system_instruction
                    )
                
                # Add response metrics to span
                add_span_attributes({
                    "llm.response_length": len(response),
                })
                
                # Log the response with caller context
                llm_logger.info(
                    f"\n{'='*80}\n"
                    f"LLM RESPONSE\n"
                    f"Provider: {self.provider}\n"
                    f"Model: {self.model_name}\n"
                    f"{'='*80}\n"
                    f"RESPONSE:\n{response}\n"
                    f"{'='*80}",
                    extra=caller_info
                )
                
                return response
            except Exception as e:
                llm_logger.error(
                    f"LLM ERROR: {e}",
                    extra=caller_info
                )
                raise RuntimeError(f"LLM generation failed: {e}") from e
    
    async def _generate_gemini(
        self,
        prompt: str,
        temperature: Optional[float],
        max_tokens: Optional[int],
        system_instruction: Optional[str],
    ) -> str:
        """Generate using Gemini."""
        generation_config = genai.GenerationConfig(
            temperature=temperature or self.temperature,
            max_output_tokens=max_tokens or self.max_tokens,
        )

        if system_instruction:
            model = genai.GenerativeModel(
                self.model_name, system_instruction=system_instruction
            )
        else:
            model = self.model

        response = model.generate_content(prompt, generation_config=generation_config)
        return response.text
    
    async def _generate_groq(
        self,
        prompt: str,
        temperature: Optional[float],
        max_tokens: Optional[int],
        system_instruction: Optional[str],
    ) -> str:
        """Generate using Groq."""
        messages = []
        
        if system_instruction:
            messages.append({"role": "system", "content": system_instruction})
        
        messages.append({"role": "user", "content": prompt})
        
        response = await self.client.chat.completions.create(
            model=self.model_name,
            messages=messages,
            temperature=temperature or self.temperature,
            max_tokens=max_tokens or self.max_tokens,
        )
        
        return response.choices[0].message.content

    async def generate_structured(
        self,
        prompt: str,
        schema: Dict[str, Any],
        temperature: Optional[float] = None,
    ) -> Dict[str, Any]:
        """Generate structured JSON output.

        Args:
            prompt: Input prompt
            schema: JSON schema for output
            temperature: Temperature for generation

        Returns:
            Parsed JSON object

        Raises:
            RuntimeError: If generation or parsing fails
        """
        with trace_span(
            "LLMService.generate_structured",
            attributes={
                "llm.provider": self.provider,
                "llm.model": self.model_name,
                "llm.output_type": "structured_json",
            },
        ):
            # Add JSON schema instruction to prompt
            full_prompt = f"""{prompt}

Please respond with valid JSON matching this schema:
{json.dumps(schema, indent=2)}

Response (JSON only):"""

            response_text = await self.generate(prompt=full_prompt, temperature=temperature)

            # Extract JSON from response
            try:
                # Try to find JSON in code blocks
                if "```json" in response_text:
                    json_str = response_text.split("```json")[1].split("```")[0].strip()
                elif "```" in response_text:
                    json_str = response_text.split("```")[1].split("```")[0].strip()
                else:
                    json_str = response_text.strip()

                result = json.loads(json_str)
                add_span_attributes({"llm.json_keys": len(result)})
                return result

            except (json.JSONDecodeError, IndexError) as e:
                raise RuntimeError(f"Failed to parse JSON response: {e}") from e

    async def batch_generate(
        self, prompts: List[str], temperature: Optional[float] = None
    ) -> List[str]:
        """Generate responses for multiple prompts.

        Args:
            prompts: List of prompts
            temperature: Temperature for generation

        Returns:
            List of generated responses
        """
        results = []
        for prompt in prompts:
            try:
                result = await self.generate(prompt, temperature=temperature)
                results.append(result)
            except Exception as e:
                results.append(f"Error: {e}")

        return results

    def is_enabled(self) -> bool:
        """Check if LLM service is enabled.

        Returns:
            True if enabled
        """
        return self.enabled

    async def get_embedding(self, text: str) -> List[float]:
        """Get embedding for text using Gemini text-embedding-004.
        
        Args:
            text: Input text
            
        Returns:
            Vector embedding
        """
        with trace_span(
            "LLMService.get_embedding",
            attributes={
                "llm.provider": "gemini",
                "llm.model": "text-embedding-004",
                "llm.text_length": len(text),
            },
        ):
            # Always use Gemini for embeddings as requested
            settings = get_settings()
            if not settings.gemini_api_key:
                 raise RuntimeError("GEMINI_API_KEY required for embeddings")
                 
            genai.configure(api_key=settings.gemini_api_key)
            
            try:
                result = genai.embed_content(
                    model="models/text-embedding-004",
                    content=text,
                    task_type="retrieval_document"
                )
                embedding = result['embedding']
                add_span_attributes({"llm.embedding_dimension": len(embedding)})
                return embedding
            except Exception as e:
                raise RuntimeError(f"Embedding generation failed: {e}")

    async def batch_embed(self, texts: List[str]) -> List[List[float]]:
        """Get embeddings for multiple texts.
        
        Args:
            texts: List of input texts
            
        Returns:
            List of vector embeddings
        """
        # Simple loop wrapper (could be optimized with batch API if available)
        embeddings = []
        for text in texts:
            emb = await self.get_embedding(text)
            embeddings.append(emb)
        return embeddings


# Global LLM service instance
_llm_service: Optional[LLMService] = None


def get_llm_service() -> LLMService:
    """Get or create global LLM service instance.

    Returns:
        LLMService instance
    """
    global _llm_service
    if _llm_service is None:
        # Use Groq for general LLM calls (embeddings use Gemini directly)
        _llm_service = LLMService(provider="groq")
    return _llm_service
