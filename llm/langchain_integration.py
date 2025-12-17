"""
LangChain Integration for Sales Enablement AI.

This module provides LangChain-based agent orchestration with:
- Custom tool integration via MCP
- ReAct agent implementation
- Memory management
- Prompt templates
"""
import logging
from typing import Any, Dict, List, Optional

from llm.llm_config import (
    LLMConfig,
    LLAMA3_SYSTEM_PROMPT,
    REACT_PROMPT_TEMPLATE,
    SQL_GENERATION_PROMPT,
    DOCUMENT_SEARCH_PROMPT,
    INSIGHT_GENERATION_PROMPT
)
from llm.model_loader import LLMWrapper, ModelLoader

logger = logging.getLogger(__name__)


class LangChainAgent:
    """
    LangChain-compatible agent for Sales Enablement AI.

    Implements ReAct framework with custom MCP tools.
    """

    def __init__(
        self,
        llm: Optional[LLMWrapper] = None,
        tools: Optional[List[Dict[str, Any]]] = None,
        config: Optional[LLMConfig] = None
    ):
        self.llm = llm
        self.tools = tools or []
        self.config = config or LLMConfig()
        self.memory: List[Dict[str, str]] = []
        self.max_iterations = 10

    async def initialize(self) -> None:
        """Initialize the agent."""
        if not self.llm:
            self.llm = await ModelLoader.get_model(self.config)

    async def run(
        self,
        query: str,
        context: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Run the agent on a query using ReAct framework.

        Args:
            query: User query
            context: Optional context

        Returns:
            Agent result with answer and trace
        """
        await self.initialize()

        # Build system prompt with tools
        tools_desc = self._format_tools_description()
        tool_names = [t["name"] for t in self.tools]

        system_prompt = LLAMA3_SYSTEM_PROMPT.format(tools=tools_desc)

        # Initialize ReAct loop
        react_prompt = REACT_PROMPT_TEMPLATE.format(
            question=query,
            tools=tools_desc,
            tool_names=", ".join(tool_names)
        )

        trace = []
        iteration = 0

        while iteration < self.max_iterations:
            iteration += 1

            # Generate next step
            response = await self.llm.generate(
                prompt=react_prompt,
                system_prompt=system_prompt,
                temperature=0.3  # Lower temperature for more focused reasoning
            )

            # Parse response
            parsed = self._parse_react_response(response)
            trace.append(parsed)

            if parsed.get("final_answer"):
                # Agent has reached conclusion
                return {
                    "success": True,
                    "answer": parsed["final_answer"],
                    "trace": trace,
                    "iterations": iteration
                }

            if parsed.get("action") and parsed.get("action_input"):
                # Execute tool
                tool_result = await self._execute_tool(
                    parsed["action"],
                    parsed["action_input"]
                )

                # Add observation to prompt
                react_prompt += f"""{response}
Observation: {tool_result}
Thought: """

            else:
                # No valid action, continue thinking
                react_prompt += response + "\nThought: "

        # Max iterations reached
        return {
            "success": False,
            "answer": "I was unable to complete the task within the allowed steps. Please try rephrasing your question.",
            "trace": trace,
            "iterations": iteration
        }

    def _format_tools_description(self) -> str:
        """Format tools for prompt."""
        if not self.tools:
            return "No tools available."

        descriptions = []
        for tool in self.tools:
            params = tool.get("parameters", {})
            param_desc = ", ".join([
                f"{p['name']}: {p['type']}"
                for p in params
            ]) if params else "None"

            descriptions.append(
                f"- {tool['name']}: {tool['description']}\n  Parameters: {param_desc}"
            )

        return "\n".join(descriptions)

    def _parse_react_response(self, response: str) -> Dict[str, Any]:
        """Parse ReAct formatted response."""
        result = {
            "thought": None,
            "action": None,
            "action_input": None,
            "final_answer": None
        }

        lines = response.strip().split("\n")

        for line in lines:
            line = line.strip()

            if line.startswith("Thought:"):
                result["thought"] = line[8:].strip()
            elif line.startswith("Action:"):
                result["action"] = line[7:].strip()
            elif line.startswith("Action Input:"):
                result["action_input"] = line[13:].strip()
            elif line.startswith("Final Answer:"):
                result["final_answer"] = line[13:].strip()

        return result

    async def _execute_tool(self, tool_name: str, tool_input: str) -> str:
        """Execute a tool and return result."""
        # Find tool
        tool = next((t for t in self.tools if t["name"] == tool_name), None)
        if not tool:
            return f"Error: Tool '{tool_name}' not found."

        try:
            # Parse input as JSON
            import json
            try:
                input_dict = json.loads(tool_input)
            except json.JSONDecodeError:
                input_dict = {"query": tool_input}

            # Execute tool handler
            if "handler" in tool and tool["handler"]:
                result = await tool["handler"](**input_dict)
                return json.dumps(result, default=str)
            else:
                return f"Tool executed with input: {input_dict}"

        except Exception as e:
            logger.error(f"Tool execution failed: {e}")
            return f"Error executing tool: {str(e)}"

    def add_to_memory(self, role: str, content: str) -> None:
        """Add message to memory."""
        self.memory.append({"role": role, "content": content})

        # Keep memory bounded
        if len(self.memory) > 20:
            self.memory = self.memory[-20:]

    def clear_memory(self) -> None:
        """Clear conversation memory."""
        self.memory = []


class SQLGenerationChain:
    """
    Chain for generating SQL queries from natural language.
    """

    def __init__(self, llm: Optional[LLMWrapper] = None, schema: Optional[Dict] = None):
        self.llm = llm
        self.schema = schema or {}

    async def generate(self, request: str) -> str:
        """
        Generate SQL from natural language request.

        Args:
            request: Natural language query

        Returns:
            Generated SQL query
        """
        if not self.llm:
            self.llm = await ModelLoader.get_model()

        schema_str = self._format_schema()
        prompt = SQL_GENERATION_PROMPT.format(
            schema=schema_str,
            request=request
        )

        response = await self.llm.generate(
            prompt=prompt,
            temperature=0.2  # Low temperature for precise SQL
        )

        # Extract SQL from response
        sql = self._extract_sql(response)
        return sql

    def _format_schema(self) -> str:
        """Format schema for prompt."""
        if not self.schema or "tables" not in self.schema:
            return """
Tables:
- REVENUE (quarter, year, region, product_line, revenue, growth_pct)
- BOOKINGS (booking_id, client_name, booking_date, amount, product_line, status)
- EXPENSES (expense_id, category, quarter, year, amount, budget)
- CLIENTS (client_id, client_name, industry, region, total_revenue, lifetime_value)
- MARGINS (product_line, quarter, year, revenue, cost, margin_pct)
"""

        lines = ["Tables:"]
        for table in self.schema["tables"]:
            cols = ", ".join(table.get("columns", []))
            lines.append(f"- {table['name']} ({cols})")

        return "\n".join(lines)

    def _extract_sql(self, response: str) -> str:
        """Extract SQL query from response."""
        # Look for SQL between backticks
        import re
        sql_match = re.search(r'```sql?\s*(.*?)\s*```', response, re.DOTALL | re.IGNORECASE)
        if sql_match:
            return sql_match.group(1).strip()

        # Look for SELECT statement
        select_match = re.search(r'(SELECT\s+.*?)(?:;|\Z)', response, re.DOTALL | re.IGNORECASE)
        if select_match:
            return select_match.group(1).strip()

        return response.strip()


class DocumentSearchChain:
    """
    Chain for searching and summarizing documents.
    """

    def __init__(self, llm: Optional[LLMWrapper] = None):
        self.llm = llm

    async def search_and_summarize(
        self,
        query: str,
        documents: List[Dict[str, Any]]
    ) -> str:
        """
        Search documents and generate summary.

        Args:
            query: Search query
            documents: Retrieved documents

        Returns:
            Summarized response
        """
        if not self.llm:
            self.llm = await ModelLoader.get_model()

        docs_str = self._format_documents(documents)
        prompt = DOCUMENT_SEARCH_PROMPT.format(
            query=query,
            documents=docs_str
        )

        response = await self.llm.generate(
            prompt=prompt,
            temperature=0.5
        )

        return response

    def _format_documents(self, documents: List[Dict[str, Any]]) -> str:
        """Format documents for prompt."""
        if not documents:
            return "No documents found."

        formatted = []
        for i, doc in enumerate(documents, 1):
            name = doc.get("metadata", {}).get("source", f"Document {i}")
            doc_type = doc.get("metadata", {}).get("document_type", "Unknown")
            content = doc.get("content", "")[:500]
            score = doc.get("relevance_score", 0)

            formatted.append(
                f"[{i}] {name} ({doc_type}) - Relevance: {score:.2f}\n{content}..."
            )

        return "\n\n".join(formatted)


class InsightGenerationChain:
    """
    Chain for generating business insights from data.
    """

    def __init__(self, llm: Optional[LLMWrapper] = None):
        self.llm = llm

    async def generate_insights(
        self,
        data: Dict[str, Any],
        context: str = ""
    ) -> Dict[str, Any]:
        """
        Generate insights from data.

        Args:
            data: Data to analyze
            context: Additional context

        Returns:
            Generated insights and recommendations
        """
        if not self.llm:
            self.llm = await ModelLoader.get_model()

        data_str = self._format_data(data)
        prompt = INSIGHT_GENERATION_PROMPT.format(
            data=data_str,
            context=context or "Sales and revenue analysis"
        )

        response = await self.llm.generate(
            prompt=prompt,
            temperature=0.6
        )

        return self._parse_insights(response)

    def _format_data(self, data: Dict[str, Any]) -> str:
        """Format data for prompt."""
        import json
        return json.dumps(data, indent=2, default=str)

    def _parse_insights(self, response: str) -> Dict[str, Any]:
        """Parse insights from response."""
        sections = {
            "observations": [],
            "trends": [],
            "recommendations": [],
            "concerns": []
        }

        current_section = None
        lines = response.strip().split("\n")

        for line in lines:
            line = line.strip()
            if not line:
                continue

            line_lower = line.lower()

            if "observation" in line_lower:
                current_section = "observations"
            elif "trend" in line_lower or "pattern" in line_lower:
                current_section = "trends"
            elif "recommendation" in line_lower or "next step" in line_lower:
                current_section = "recommendations"
            elif "concern" in line_lower or "risk" in line_lower:
                current_section = "concerns"
            elif current_section and (line.startswith("-") or line.startswith("•") or line[0].isdigit()):
                # Remove bullet/number prefix
                content = line.lstrip("-•0123456789.) ")
                if content:
                    sections[current_section].append(content)

        return {
            "insights": sections,
            "raw_response": response
        }
