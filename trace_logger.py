"""
Trace Logger for AutoGen Integration
Provides comprehensive logging to trace files for debugging.
NO console.log usage - all logs are persisted to files.
"""
import os
import json
import traceback
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, Optional
from enum import Enum


class LogLevel(Enum):
    """Log level enumeration"""
    DEBUG = "DEBUG"
    INFO = "INFO"
    WARNING = "WARNING"
    ERROR = "ERROR"
    CRITICAL = "CRITICAL"


class TraceLogger:
    """
    Centralized trace logging system for debugging.
    All logs are written to trace/ directory with timestamps.
    """

    def __init__(self, component_name: str, trace_dir: str = "trace"):
        """
        Initialize trace logger for a component.

        Args:
            component_name: Name of the component being logged
            trace_dir: Directory to store trace files
        """
        self.component_name = component_name
        self.trace_dir = Path(trace_dir)
        self.trace_dir.mkdir(exist_ok=True)

        # Create session ID based on timestamp
        self.session_id = datetime.now().strftime("%Y%m%d_%H%M%S")

        # Create component-specific log file
        self.log_file = self.trace_dir / f"{component_name}_{self.session_id}.log"

        # Create JSON trace file for structured data
        self.json_file = self.trace_dir / f"{component_name}_{self.session_id}.json"

        # Initialize JSON log structure
        self.json_logs = []

        # Write initial header
        self._write_header()

    def _write_header(self):
        """Write log file header"""
        header = f"""
{'='*80}
TRACE LOG: {self.component_name}
Session ID: {self.session_id}
Started: {datetime.now().isoformat()}
{'='*80}

"""
        with open(self.log_file, 'w') as f:
            f.write(header)

    def _format_message(self, level: LogLevel, message: str, **kwargs) -> str:
        """Format log message with timestamp and metadata"""
        timestamp = datetime.now().isoformat()

        # Build formatted message
        formatted = f"[{timestamp}] [{level.value}] {message}"

        # Add kwargs if present
        if kwargs:
            formatted += f"\n  Context: {json.dumps(kwargs, indent=2, default=str)}"

        return formatted + "\n"

    def _write_to_file(self, message: str):
        """Append message to log file"""
        with open(self.log_file, 'a') as f:
            f.write(message)

    def _write_json_log(self, level: LogLevel, message: str, **kwargs):
        """Write structured JSON log entry"""
        entry = {
            "timestamp": datetime.now().isoformat(),
            "level": level.value,
            "component": self.component_name,
            "message": message,
            "context": kwargs
        }
        self.json_logs.append(entry)

        # Persist JSON logs
        with open(self.json_file, 'w') as f:
            json.dump(self.json_logs, f, indent=2, default=str)

    def debug(self, message: str, **kwargs):
        """Log debug message"""
        formatted = self._format_message(LogLevel.DEBUG, message, **kwargs)
        self._write_to_file(formatted)
        self._write_json_log(LogLevel.DEBUG, message, **kwargs)

    def info(self, message: str, **kwargs):
        """Log info message"""
        formatted = self._format_message(LogLevel.INFO, message, **kwargs)
        self._write_to_file(formatted)
        self._write_json_log(LogLevel.INFO, message, **kwargs)

    def warning(self, message: str, **kwargs):
        """Log warning message"""
        formatted = self._format_message(LogLevel.WARNING, message, **kwargs)
        self._write_to_file(formatted)
        self._write_json_log(LogLevel.WARNING, message, **kwargs)

    def error(self, message: str, **kwargs):
        """Log error message"""
        formatted = self._format_message(LogLevel.ERROR, message, **kwargs)
        self._write_to_file(formatted)
        self._write_json_log(LogLevel.ERROR, message, **kwargs)

    def critical(self, message: str, **kwargs):
        """Log critical message"""
        formatted = self._format_message(LogLevel.CRITICAL, message, **kwargs)
        self._write_to_file(formatted)
        self._write_json_log(LogLevel.CRITICAL, message, **kwargs)

    def log_exception(self, exception: Exception, context: str = ""):
        """Log exception with full traceback"""
        tb_str = traceback.format_exc()
        message = f"Exception in {context}: {str(exception)}\n{tb_str}"
        self.error(message, exception_type=type(exception).__name__)

    def log_message_exchange(self, sender: str, receiver: str, message: Any):
        """Log agent message exchange"""
        self.info(
            f"Message Exchange: {sender} -> {receiver}",
            sender=sender,
            receiver=receiver,
            message=message
        )

    def log_state_change(self, old_state: Any, new_state: Any, reason: str = ""):
        """Log state transitions"""
        self.info(
            f"State Change: {reason}",
            old_state=old_state,
            new_state=new_state
        )

    def log_phase_start(self, phase_name: str, **kwargs):
        """Log start of a simulation phase"""
        self.info(f"=== PHASE START: {phase_name} ===", **kwargs)

    def log_phase_end(self, phase_name: str, **kwargs):
        """Log end of a simulation phase"""
        self.info(f"=== PHASE END: {phase_name} ===", **kwargs)

    def log_agent_action(self, agent_name: str, action: str, **kwargs):
        """Log agent action"""
        self.info(
            f"Agent Action: {agent_name} - {action}",
            agent=agent_name,
            action=action,
            **kwargs
        )

    def close(self):
        """Close logger and write footer"""
        footer = f"""
{'='*80}
Session Ended: {datetime.now().isoformat()}
Total Entries: {len(self.json_logs)}
{'='*80}
"""
        self._write_to_file(footer)


class TraceLoggerFactory:
    """Factory for creating trace loggers"""

    _loggers: Dict[str, TraceLogger] = {}

    @classmethod
    def get_logger(cls, component_name: str) -> TraceLogger:
        """
        Get or create a trace logger for a component.

        Args:
            component_name: Name of the component

        Returns:
            TraceLogger instance
        """
        if component_name not in cls._loggers:
            cls._loggers[component_name] = TraceLogger(component_name)
        return cls._loggers[component_name]

    @classmethod
    def close_all(cls):
        """Close all active loggers"""
        for logger in cls._loggers.values():
            logger.close()
        cls._loggers.clear()
