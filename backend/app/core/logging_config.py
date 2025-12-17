"""
Logging configuration for the application.
"""
import logging
import sys
from typing import Optional
from app.config import settings


def setup_logging(level: Optional[str] = None) -> None:
    """
    Configure logging for the application.

    Args:
        level: Optional log level override. Uses settings.log_level if not provided.
    """
    log_level = level or settings.log_level

    # Create formatter
    formatter = logging.Formatter(
        fmt="%(asctime)s | %(levelname)-8s | %(name)s:%(lineno)d | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S"
    )

    # Configure root logger
    root_logger = logging.getLogger()
    root_logger.setLevel(getattr(logging, log_level.upper()))

    # Remove existing handlers
    for handler in root_logger.handlers[:]:
        root_logger.removeHandler(handler)

    # Add console handler
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setFormatter(formatter)
    console_handler.setLevel(getattr(logging, log_level.upper()))
    root_logger.addHandler(console_handler)

    # Reduce noise from third-party libraries
    logging.getLogger("httpx").setLevel(logging.WARNING)
    logging.getLogger("httpcore").setLevel(logging.WARNING)
    logging.getLogger("urllib3").setLevel(logging.WARNING)
    logging.getLogger("chromadb").setLevel(logging.WARNING)
    logging.getLogger("sentence_transformers").setLevel(logging.WARNING)

    logging.info(f"Logging configured with level: {log_level}")


class AgentLogger:
    """
    Specialized logger for agent activities.
    Provides structured logging for agent actions and decisions.
    """

    def __init__(self, agent_name: str):
        self.logger = logging.getLogger(f"agent.{agent_name}")
        self.agent_name = agent_name

    def log_thought(self, step: int, thought: str) -> None:
        """Log an agent's thought process."""
        self.logger.info(f"[Step {step}] Thought: {thought}")

    def log_action(self, step: int, action: str, action_input: dict) -> None:
        """Log an agent's action."""
        self.logger.info(f"[Step {step}] Action: {action} | Input: {action_input}")

    def log_observation(self, step: int, observation: str) -> None:
        """Log the result of an action."""
        self.logger.info(f"[Step {step}] Observation: {observation[:200]}...")

    def log_decision(self, decision: str, reason: str) -> None:
        """Log a routing or decision made by the agent."""
        self.logger.info(f"Decision: {decision} | Reason: {reason}")

    def log_error(self, error: str, exception: Optional[Exception] = None) -> None:
        """Log an error."""
        self.logger.error(f"Error: {error}", exc_info=exception is not None)

    def log_completion(self, result_summary: str, time_ms: float) -> None:
        """Log completion of agent processing."""
        self.logger.info(f"Completed in {time_ms:.2f}ms | Result: {result_summary}")
