"""
LLM Configuration for LLaMA-3 via Hugging Face.
"""
import os
from dataclasses import dataclass, field
from typing import Optional, Dict, Any


@dataclass
class LLMConfig:
    """Configuration for the LLM."""

    # Model settings
    model_name: str = "meta-llama/Meta-Llama-3-8B-Instruct"
    model_revision: str = "main"

    # Generation settings
    max_new_tokens: int = 2048
    temperature: float = 0.7
    top_p: float = 0.9
    top_k: int = 50
    repetition_penalty: float = 1.1
    do_sample: bool = True

    # Hugging Face settings
    huggingface_api_token: Optional[str] = None
    use_api: bool = True  # Use Hugging Face Inference API vs local model
    device: str = "auto"

    # Model loading settings
    load_in_8bit: bool = False
    load_in_4bit: bool = True  # Quantization for efficiency
    torch_dtype: str = "float16"

    # Timeout settings
    timeout: int = 120
    max_retries: int = 3

    # Cache settings
    cache_dir: Optional[str] = None

    def __post_init__(self):
        """Initialize settings from environment variables."""
        if not self.huggingface_api_token:
            self.huggingface_api_token = os.getenv("HUGGINGFACE_API_TOKEN")

        if not self.cache_dir:
            self.cache_dir = os.getenv("HF_HOME", "./models_cache")

    def to_generation_config(self) -> Dict[str, Any]:
        """Convert to generation configuration dictionary."""
        return {
            "max_new_tokens": self.max_new_tokens,
            "temperature": self.temperature,
            "top_p": self.top_p,
            "top_k": self.top_k,
            "repetition_penalty": self.repetition_penalty,
            "do_sample": self.do_sample
        }

    def to_model_kwargs(self) -> Dict[str, Any]:
        """Convert to model loading kwargs."""
        kwargs = {
            "device_map": self.device,
            "cache_dir": self.cache_dir
        }

        if self.load_in_4bit:
            kwargs["load_in_4bit"] = True
            kwargs["bnb_4bit_compute_dtype"] = self.torch_dtype
        elif self.load_in_8bit:
            kwargs["load_in_8bit"] = True

        return kwargs


def get_llm_config() -> LLMConfig:
    """Get the default LLM configuration."""
    return LLMConfig()


# Model-specific prompt templates
LLAMA3_SYSTEM_PROMPT = """You are a helpful Sales Enablement AI assistant. Your role is to help sales teams and business users with:

1. Financial Data Analysis: Query and analyze revenue, bookings, expenses, margins, and other financial metrics
2. Document Search: Find and summarize relevant documents like SOWs, Proposals, Service Offerings, and Case Studies
3. Business Insights: Provide actionable insights and recommendations based on data

Guidelines:
- Always be professional and business-focused
- Provide data-driven insights when possible
- If you don't have enough information, ask clarifying questions
- Format responses clearly with bullet points and sections where appropriate
- Never make up data - only use information from provided tools and context

You have access to the following tools:
{tools}

When you need to use a tool, respond with a tool call in the specified format."""

LLAMA3_USER_TEMPLATE = """<|begin_of_text|><|start_header_id|>system<|end_header_id|>

{system_prompt}<|eot_id|><|start_header_id|>user<|end_header_id|>

{user_input}<|eot_id|><|start_header_id|>assistant<|end_header_id|>

"""

REACT_PROMPT_TEMPLATE = """Answer the following question using the ReAct (Reasoning + Acting) framework.

Question: {question}

Available Tools:
{tools}

Use the following format:

Thought: [Your reasoning about what to do next]
Action: [The tool to use, one of: {tool_names}]
Action Input: [The input to the tool as JSON]
Observation: [The result from the tool]
... (repeat Thought/Action/Action Input/Observation as needed)
Thought: I now have enough information to answer
Final Answer: [Your final response to the user]

Begin!

Thought: """

SQL_GENERATION_PROMPT = """Generate a SQL query for the following request.

Database Schema:
{schema}

User Request: {request}

Guidelines:
- Only generate SELECT queries (no INSERT, UPDATE, DELETE)
- Use appropriate aggregations (SUM, AVG, COUNT) for numerical analysis
- Include relevant GROUP BY and ORDER BY clauses
- Add LIMIT for large result sets
- Use proper date/time functions for temporal analysis

Generate only the SQL query without explanation:"""

DOCUMENT_SEARCH_PROMPT = """Based on the following search results, provide a comprehensive answer to the user's question.

Search Query: {query}

Retrieved Documents:
{documents}

Guidelines:
- Cite specific documents when providing information
- Summarize key points from relevant documents
- If information is not found, clearly state that
- Provide actionable insights where applicable

Answer:"""

INSIGHT_GENERATION_PROMPT = """Analyze the following data and generate business insights.

Data:
{data}

Context: {context}

Generate:
1. Key observations from the data
2. Trends or patterns identified
3. Actionable recommendations
4. Potential areas of concern or opportunity

Insights:"""
