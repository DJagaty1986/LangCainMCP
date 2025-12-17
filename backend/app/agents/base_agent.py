"""
Base Agent class with ReAct framework implementation.
"""
import logging
import time
from abc import ABC, abstractmethod
from typing import Any, Dict, List, Optional

from app.models.schemas import AgentResponse, AgentType, AgentThought
from app.core.logging_config import AgentLogger

logger = logging.getLogger(__name__)


class BaseAgent(ABC):
    """
    Base class for all agents implementing the ReAct framework.

    ReAct (Reasoning + Acting) framework:
    1. Thought: Agent reasons about the current state
    2. Action: Agent decides what action to take
    3. Observation: Agent observes the result
    4. Repeat until task is complete
    """

    def __init__(self, agent_type: AgentType, name: str):
        self.agent_type = agent_type
        self.name = name
        self.logger = AgentLogger(name)
        self.max_iterations = 10
        self.thoughts: List[AgentThought] = []

    @abstractmethod
    async def process(
        self,
        query: str,
        context: Optional[Dict[str, Any]] = None
    ) -> AgentResponse:
        """
        Process a query and return a response.

        Args:
            query: The user's query
            context: Optional context dictionary

        Returns:
            AgentResponse with the result
        """
        pass

    async def think(self, step: int, query: str, context: Dict[str, Any]) -> str:
        """
        Generate a thought about the current state.

        Args:
            step: Current step number
            query: The query being processed
            context: Current context

        Returns:
            The agent's thought as a string
        """
        thought = f"Analyzing query: {query[:100]}..."
        self.logger.log_thought(step, thought)
        return thought

    async def act(self, step: int, thought: str, context: Dict[str, Any]) -> Dict[str, Any]:
        """
        Take an action based on the thought.

        Args:
            step: Current step number
            thought: The current thought
            context: Current context

        Returns:
            Action result dictionary
        """
        action = {"action": "process", "input": context}
        self.logger.log_action(step, "process", action)
        return action

    async def observe(self, step: int, action_result: Dict[str, Any]) -> str:
        """
        Observe the result of an action.

        Args:
            step: Current step number
            action_result: Result of the action

        Returns:
            Observation as a string
        """
        observation = f"Action completed with result: {str(action_result)[:200]}"
        self.logger.log_observation(step, observation)
        return observation

    async def react_loop(
        self,
        query: str,
        context: Optional[Dict[str, Any]] = None
    ) -> List[AgentThought]:
        """
        Execute the ReAct loop.

        Args:
            query: The query to process
            context: Optional context

        Returns:
            List of thoughts from the reasoning process
        """
        self.thoughts = []
        current_context = context or {}
        current_context["query"] = query

        for step in range(1, self.max_iterations + 1):
            # Think
            thought = await self.think(step, query, current_context)

            # Act
            action_result = await self.act(step, thought, current_context)

            # Observe
            observation = await self.observe(step, action_result)

            # Record thought
            agent_thought = AgentThought(
                step=step,
                thought=thought,
                action=action_result.get("action"),
                action_input=action_result.get("input"),
                observation=observation
            )
            self.thoughts.append(agent_thought)

            # Check if we should stop
            if action_result.get("final", False):
                break

            # Update context
            current_context["last_observation"] = observation
            current_context["step"] = step

        return self.thoughts

    def create_response(
        self,
        success: bool,
        message: str,
        data: Optional[Any] = None,
        execution_time_ms: float = 0.0,
        metadata: Optional[Dict[str, Any]] = None
    ) -> AgentResponse:
        """
        Create a standardized agent response.

        Args:
            success: Whether the operation succeeded
            message: Response message
            data: Optional data payload
            execution_time_ms: Processing time
            metadata: Optional metadata

        Returns:
            AgentResponse object
        """
        return AgentResponse(
            agent_type=self.agent_type,
            success=success,
            message=message,
            data=data,
            execution_time_ms=execution_time_ms,
            metadata=metadata
        )

    def get_trace(self) -> List[Dict[str, Any]]:
        """Get the agent's execution trace."""
        return [
            {
                "step": t.step,
                "thought": t.thought,
                "action": t.action,
                "observation": t.observation
            }
            for t in self.thoughts
        ]
