"""
AutoGen Integration Package

Provides components for multi-agent simulation using the AutoGen framework:
- Trace logging system for debugging
- Message protocol handling for structured agent communication
- Agent factory for creating and configuring agents
- Conversation manager for orchestrating agent interactions
- Simulation loop for running multi-step simulations

All components include comprehensive trace logging to support debugging.
"""

from .trace_logger import TraceLogger, TraceLoggerFactory, LogLevel
from .message_protocol import MessageProtocolHandler, MessageType, MessageSchema
from .agent_factory import AgentFactory
from .conversation_manager import ConversationManager
from .simulation_loop import SimulationLoop, SimulationMetrics

__version__ = "1.0.0"

__all__ = [
    # Trace logging
    "TraceLogger",
    "TraceLoggerFactory",
    "LogLevel",
    # Message protocol
    "MessageProtocolHandler",
    "MessageType",
    "MessageSchema",
    # Agent factory
    "AgentFactory",
    # Conversation manager
    "ConversationManager",
    # Simulation loop
    "SimulationLoop",
    "SimulationMetrics",
]
