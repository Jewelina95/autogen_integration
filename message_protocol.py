"""
Message Protocol Handler for AutoGen Integration
Manages structured message passing between agents with trace logging.
"""
import json
import re
from typing import Dict, Any, Optional, List
from enum import Enum
from trace_logger import TraceLoggerFactory


class MessageType(Enum):
    """Enumeration of valid message types"""
    CANDIDATE_PLANS = "candidate_plans"
    SELECTED_PLAN = "selected_plan"
    ASSIGNED_TASK = "assigned_task"
    EXECUTOR_ACTION = "executor_action"
    VALIDATED_ACTION = "validated_action"
    ENV_RESPONSE = "env_response"
    REFLECTION_OUTPUT = "reflection_output"
    ERROR = "error"
    STATUS_UPDATE = "status_update"


class MessageSchema:
    """
    Defines expected schemas for each message type.
    Used for validation before processing.
    """

    SCHEMAS = {
        MessageType.CANDIDATE_PLANS: {
            "required_fields": ["type", "plans"],
            "optional_fields": ["world_state", "metadata"]
        },
        MessageType.SELECTED_PLAN: {
            "required_fields": ["type", "plan", "scores"],
            "optional_fields": ["reasoning", "alternatives"]
        },
        MessageType.ASSIGNED_TASK: {
            "required_fields": ["type", "task", "context"],
            "optional_fields": ["priority", "deadline"]
        },
        MessageType.EXECUTOR_ACTION: {
            "required_fields": ["type", "action"],
            "optional_fields": ["parameters", "constraints"]
        },
        MessageType.VALIDATED_ACTION: {
            "required_fields": ["type", "action", "validation_result"],
            "optional_fields": ["feedback", "corrections"]
        },
        MessageType.ENV_RESPONSE: {
            "required_fields": ["type", "result", "world_state"],
            "optional_fields": ["observations", "rewards"]
        },
        MessageType.REFLECTION_OUTPUT: {
            "required_fields": ["type", "updates"],
            "optional_fields": ["insights", "recommendations"]
        },
        MessageType.ERROR: {
            "required_fields": ["type", "error_message"],
            "optional_fields": ["stack_trace", "recovery_suggestions"]
        },
        MessageType.STATUS_UPDATE: {
            "required_fields": ["type", "status"],
            "optional_fields": ["progress", "details"]
        }
    }


class MessageProtocolHandler:
    """
    Handles structured JSON message passing between AutoGen agents.
    All message exchanges are logged to trace files.
    """

    def __init__(self):
        """Initialize message protocol handler with trace logging"""
        self.logger = TraceLoggerFactory.get_logger("message_protocol")
        self.logger.info("MessageProtocolHandler initialized")

        # Track message history
        self.message_history: List[Dict] = []

    def validate_message_schema(
        self,
        message: Dict[str, Any],
        expected_type: Optional[MessageType] = None
    ) -> bool:
        """
        Validate message against expected schema.

        Args:
            message: Message dictionary to validate
            expected_type: Expected message type (optional)

        Returns:
            True if valid, False otherwise
        """
        try:
            # Check if message is a dict
            if not isinstance(message, dict):
                self.logger.error(
                    "Message validation failed: not a dictionary",
                    message_type=type(message).__name__
                )
                return False

            # Check for type field
            if "type" not in message:
                self.logger.error("Message validation failed: missing 'type' field")
                return False

            # Parse message type
            msg_type_str = message["type"]
            try:
                msg_type = MessageType(msg_type_str)
            except ValueError:
                self.logger.error(
                    "Message validation failed: invalid message type",
                    provided_type=msg_type_str
                )
                return False

            # Check if expected type matches
            if expected_type and msg_type != expected_type:
                self.logger.warning(
                    "Message type mismatch",
                    expected=expected_type.value,
                    actual=msg_type.value
                )
                return False

            # Validate required fields
            schema = MessageSchema.SCHEMAS.get(msg_type)
            if schema:
                required_fields = schema["required_fields"]
                for field in required_fields:
                    if field not in message:
                        self.logger.error(
                            "Message validation failed: missing required field",
                            message_type=msg_type.value,
                            missing_field=field
                        )
                        return False

            self.logger.debug(
                "Message validation successful",
                message_type=msg_type.value
            )
            return True

        except Exception as e:
            self.logger.log_exception(e, "validate_message_schema")
            return False

    def parse_agent_response(self, response_text: str) -> Optional[Dict]:
        """
        Parse agent response text to extract JSON message.

        Args:
            response_text: Raw response text from agent

        Returns:
            Parsed message dictionary or None if parsing fails
        """
        try:
            self.logger.debug(
                "Parsing agent response",
                response_length=len(response_text)
            )

            # Try direct JSON parsing first
            try:
                message = json.loads(response_text)
                self.logger.debug("Direct JSON parsing successful")
                return message
            except json.JSONDecodeError:
                pass

            # Try to extract JSON from text using regex
            json_pattern = r'\{[^{}]*(?:\{[^{}]*\}[^{}]*)*\}'
            matches = re.findall(json_pattern, response_text, re.DOTALL)

            for match in matches:
                try:
                    message = json.loads(match)
                    self.logger.debug("Extracted JSON from response text")
                    return message
                except json.JSONDecodeError:
                    continue

            # If no JSON found, create a status message
            self.logger.warning(
                "No JSON found in response, creating status message",
                response_text=response_text[:200]
            )

            return {
                "type": "status_update",
                "status": response_text,
                "raw_response": True
            }

        except Exception as e:
            self.logger.log_exception(e, "parse_agent_response")
            return None

    def format_message_for_agent(
        self,
        data: Dict[str, Any],
        target_agent: str,
        sender_agent: str = "system"
    ) -> str:
        """
        Format data as a message string for an agent.

        Args:
            data: Data to send to agent
            target_agent: Name of target agent
            sender_agent: Name of sender agent

        Returns:
            Formatted message string
        """
        try:
            # Ensure data has a type field
            if "type" not in data:
                self.logger.warning(
                    "Message data missing type field, adding default",
                    target_agent=target_agent
                )
                data["type"] = "status_update"

            # Validate before formatting
            if not self.validate_message_schema(data):
                self.logger.error(
                    "Cannot format invalid message",
                    target_agent=target_agent
                )
                raise ValueError("Invalid message schema")

            # Create formatted message
            message_json = json.dumps(data, indent=2)

            # Log message exchange
            self.logger.log_message_exchange(
                sender=sender_agent,
                receiver=target_agent,
                message=data
            )

            # Add to history
            self.message_history.append({
                "sender": sender_agent,
                "receiver": target_agent,
                "message": data,
                "timestamp": self.logger._format_message(
                    self.logger.LogLevel.INFO, ""
                ).split("]")[0][1:]
            })

            return message_json

        except Exception as e:
            self.logger.log_exception(e, "format_message_for_agent")
            raise

    def handle_message_error(
        self,
        error: Exception,
        context: Dict[str, Any]
    ) -> str:
        """
        Handle message processing errors.

        Args:
            error: The exception that occurred
            context: Context information about the error

        Returns:
            Error message string
        """
        self.logger.error(
            "Message processing error",
            error=str(error),
            context=context
        )

        error_message = {
            "type": "error",
            "error_message": str(error),
            "context": context,
            "recovery_suggestions": [
                "Check message format",
                "Verify agent availability",
                "Review trace logs for details"
            ]
        }

        return json.dumps(error_message, indent=2)

    def create_candidate_plans_message(
        self,
        plans: List[Dict],
        world_state: Optional[Dict] = None
    ) -> Dict:
        """Create a candidate plans message"""
        message = {
            "type": "candidate_plans",
            "plans": plans
        }
        if world_state:
            message["world_state"] = world_state

        self.logger.info(
            "Created candidate plans message",
            num_plans=len(plans)
        )
        return message

    def create_selected_plan_message(
        self,
        plan: Dict,
        scores: List[float],
        reasoning: Optional[str] = None
    ) -> Dict:
        """Create a selected plan message"""
        message = {
            "type": "selected_plan",
            "plan": plan,
            "scores": scores
        }
        if reasoning:
            message["reasoning"] = reasoning

        self.logger.info("Created selected plan message", plan_id=plan.get("id"))
        return message

    def create_assigned_task_message(
        self,
        task: Dict,
        context: Dict
    ) -> Dict:
        """Create an assigned task message"""
        message = {
            "type": "assigned_task",
            "task": task,
            "context": context
        }

        self.logger.info(
            "Created assigned task message",
            task_type=task.get("type")
        )
        return message

    def create_executor_action_message(
        self,
        action: Dict,
        parameters: Optional[Dict] = None
    ) -> Dict:
        """Create an executor action message"""
        message = {
            "type": "executor_action",
            "action": action
        }
        if parameters:
            message["parameters"] = parameters

        self.logger.info(
            "Created executor action message",
            action_type=action.get("type")
        )
        return message

    def create_validated_action_message(
        self,
        action: Dict,
        validation_result: bool,
        feedback: Optional[str] = None
    ) -> Dict:
        """Create a validated action message"""
        message = {
            "type": "validated_action",
            "action": action,
            "validation_result": validation_result
        }
        if feedback:
            message["feedback"] = feedback

        self.logger.info(
            "Created validated action message",
            validation_passed=validation_result
        )
        return message

    def create_env_response_message(
        self,
        result: str,
        world_state: Dict
    ) -> Dict:
        """Create an environment response message"""
        message = {
            "type": "env_response",
            "result": result,
            "world_state": world_state
        }

        self.logger.info("Created environment response message")
        return message

    def create_reflection_output_message(
        self,
        updates: Dict,
        insights: Optional[List[str]] = None
    ) -> Dict:
        """Create a reflection output message"""
        message = {
            "type": "reflection_output",
            "updates": updates
        }
        if insights:
            message["insights"] = insights

        self.logger.info("Created reflection output message")
        return message

    def get_message_history(self) -> List[Dict]:
        """Get complete message history"""
        return self.message_history

    def clear_history(self):
        """Clear message history"""
        self.logger.info("Clearing message history")
        self.message_history.clear()
