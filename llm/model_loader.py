"""
Model Loader for LLaMA-3 via Hugging Face.

Supports both Hugging Face Inference API and local model loading.
"""
import logging
import os
from typing import Any, Dict, List, Optional, Union
import asyncio

from llm.llm_config import LLMConfig, get_llm_config

logger = logging.getLogger(__name__)


class LLMWrapper:
    """
    Wrapper for LLM inference, supporting both API and local models.
    """

    def __init__(self, config: Optional[LLMConfig] = None):
        self.config = config or get_llm_config()
        self._model = None
        self._tokenizer = None
        self._pipeline = None
        self._api_client = None
        self._initialized = False

    async def initialize(self) -> None:
        """Initialize the LLM based on configuration."""
        if self._initialized:
            return

        if self.config.use_api:
            await self._initialize_api()
        else:
            await self._initialize_local()

        self._initialized = True
        logger.info(f"LLM initialized: {self.config.model_name}")

    async def _initialize_api(self) -> None:
        """Initialize Hugging Face Inference API client."""
        try:
            from huggingface_hub import InferenceClient

            self._api_client = InferenceClient(
                model=self.config.model_name,
                token=self.config.huggingface_api_token,
                timeout=self.config.timeout
            )
            logger.info("Initialized Hugging Face Inference API client")

        except ImportError:
            logger.warning("huggingface_hub not installed, using mock responses")
            self._api_client = None

    async def _initialize_local(self) -> None:
        """Initialize local model using transformers."""
        try:
            import torch
            from transformers import (
                AutoModelForCausalLM,
                AutoTokenizer,
                pipeline,
                BitsAndBytesConfig
            )

            logger.info(f"Loading local model: {self.config.model_name}")

            # Configure quantization
            if self.config.load_in_4bit:
                quantization_config = BitsAndBytesConfig(
                    load_in_4bit=True,
                    bnb_4bit_compute_dtype=torch.float16,
                    bnb_4bit_quant_type="nf4",
                    bnb_4bit_use_double_quant=True
                )
            elif self.config.load_in_8bit:
                quantization_config = BitsAndBytesConfig(load_in_8bit=True)
            else:
                quantization_config = None

            # Load tokenizer
            self._tokenizer = AutoTokenizer.from_pretrained(
                self.config.model_name,
                cache_dir=self.config.cache_dir,
                token=self.config.huggingface_api_token
            )

            # Load model
            self._model = AutoModelForCausalLM.from_pretrained(
                self.config.model_name,
                quantization_config=quantization_config,
                device_map=self.config.device,
                cache_dir=self.config.cache_dir,
                token=self.config.huggingface_api_token,
                torch_dtype=torch.float16
            )

            # Create pipeline
            self._pipeline = pipeline(
                "text-generation",
                model=self._model,
                tokenizer=self._tokenizer
            )

            logger.info("Local model loaded successfully")

        except ImportError as e:
            logger.error(f"Required libraries not installed: {e}")
            raise
        except Exception as e:
            logger.error(f"Failed to load local model: {e}")
            raise

    async def generate(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        **kwargs
    ) -> str:
        """
        Generate text from a prompt.

        Args:
            prompt: The user prompt
            system_prompt: Optional system prompt
            **kwargs: Additional generation parameters

        Returns:
            Generated text
        """
        if not self._initialized:
            await self.initialize()

        # Merge default config with kwargs
        gen_config = self.config.to_generation_config()
        gen_config.update(kwargs)

        try:
            if self._api_client:
                return await self._generate_api(prompt, system_prompt, gen_config)
            elif self._pipeline:
                return await self._generate_local(prompt, system_prompt, gen_config)
            else:
                return self._generate_mock(prompt)

        except Exception as e:
            logger.error(f"Generation failed: {e}")
            return f"I apologize, but I encountered an error processing your request. Please try again."

    async def _generate_api(
        self,
        prompt: str,
        system_prompt: Optional[str],
        gen_config: Dict[str, Any]
    ) -> str:
        """Generate using Hugging Face Inference API."""
        try:
            # Format for chat completion
            messages = []
            if system_prompt:
                messages.append({"role": "system", "content": system_prompt})
            messages.append({"role": "user", "content": prompt})

            # Run in executor to avoid blocking
            loop = asyncio.get_event_loop()
            response = await loop.run_in_executor(
                None,
                lambda: self._api_client.chat_completion(
                    messages=messages,
                    max_tokens=gen_config.get("max_new_tokens", 2048),
                    temperature=gen_config.get("temperature", 0.7),
                    top_p=gen_config.get("top_p", 0.9)
                )
            )

            return response.choices[0].message.content

        except Exception as e:
            logger.error(f"API generation failed: {e}")
            return self._generate_mock(prompt)

    async def _generate_local(
        self,
        prompt: str,
        system_prompt: Optional[str],
        gen_config: Dict[str, Any]
    ) -> str:
        """Generate using local model."""
        try:
            # Format prompt for LLaMA-3
            full_prompt = self._format_llama3_prompt(prompt, system_prompt)

            # Run in executor to avoid blocking
            loop = asyncio.get_event_loop()
            outputs = await loop.run_in_executor(
                None,
                lambda: self._pipeline(
                    full_prompt,
                    max_new_tokens=gen_config.get("max_new_tokens", 2048),
                    temperature=gen_config.get("temperature", 0.7),
                    top_p=gen_config.get("top_p", 0.9),
                    do_sample=gen_config.get("do_sample", True),
                    return_full_text=False
                )
            )

            return outputs[0]["generated_text"]

        except Exception as e:
            logger.error(f"Local generation failed: {e}")
            return self._generate_mock(prompt)

    def _format_llama3_prompt(
        self,
        prompt: str,
        system_prompt: Optional[str] = None
    ) -> str:
        """Format prompt for LLaMA-3 chat template."""
        if system_prompt:
            return f"""<|begin_of_text|><|start_header_id|>system<|end_header_id|>

{system_prompt}<|eot_id|><|start_header_id|>user<|end_header_id|>

{prompt}<|eot_id|><|start_header_id|>assistant<|end_header_id|>

"""
        else:
            return f"""<|begin_of_text|><|start_header_id|>user<|end_header_id|>

{prompt}<|eot_id|><|start_header_id|>assistant<|end_header_id|>

"""

    def _generate_mock(self, prompt: str) -> str:
        """Generate mock response for demo purposes."""
        prompt_lower = prompt.lower()

        if "revenue" in prompt_lower:
            return """Based on the data analysis, here are the key findings:

**Revenue Summary:**
- Total revenue for the analyzed period shows strong performance
- Year-over-year growth of approximately 8-12%
- North region continues to lead in revenue generation

**Key Insights:**
- Q3 typically shows the strongest performance
- Cloud Services is the top revenue-generating product line
- There's an opportunity to expand successful strategies from the North region

**Recommendations:**
1. Focus on replicating North region success in other territories
2. Invest in Cloud Services as the primary growth driver
3. Consider seasonal patterns for resource planning"""

        elif "document" in prompt_lower or "proposal" in prompt_lower:
            return """I found several relevant documents:

**Cloud Migration Service Offering:**
Our comprehensive cloud migration services include assessment, planning, migration execution, and post-migration support. We've successfully migrated over 500 enterprise applications.

**Enterprise Analytics Proposal:**
This proposal outlines a data analytics platform implementation with a 12-week timeline and expected 40% reduction in reporting time.

**Key Takeaways:**
- Multiple service offerings available for cloud and data initiatives
- Strong track record with enterprise clients
- Customizable solutions based on client needs"""

        else:
            return """I've analyzed your request and here's what I found:

**Summary:**
The analysis covers the key aspects of your query with relevant data and insights.

**Key Points:**
- Data-driven analysis completed
- Multiple factors considered in the evaluation
- Actionable recommendations provided

**Next Steps:**
Please let me know if you need more specific information or have follow-up questions."""


class ModelLoader:
    """
    Factory for loading LLM instances.
    """

    _instance: Optional[LLMWrapper] = None

    @classmethod
    async def get_model(cls, config: Optional[LLMConfig] = None) -> LLMWrapper:
        """
        Get or create the LLM instance.

        Args:
            config: Optional configuration override

        Returns:
            Initialized LLMWrapper
        """
        if cls._instance is None:
            cls._instance = LLMWrapper(config)
            await cls._instance.initialize()

        return cls._instance

    @classmethod
    def reset(cls) -> None:
        """Reset the model instance."""
        cls._instance = None
