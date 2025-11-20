"""
Conversation Manager for AutoGen Integration
Orchestrates AutoGen conversation flow between agents with comprehensive trace logging.
"""
from typing import Dict, Any, List, Optional, Tuple
from trace_logger import TraceLoggerFactory
from message_protocol import MessageProtocolHandler

try:
    import autogen
    AUTOGEN_AVAILABLE = True
except ImportError:
    AUTOGEN_AVAILABLE = False


class ConversationManager:
    """
    Manages AutoGen conversation flow for multi-agent simulation.
    All conversations are logged to trace files for debugging.
    """

    def __init__(self, agents: Dict[str, Any]):
        """
        Initialize conversation manager.

        Args:
            agents: Dictionary of agent name -> agent instance
        """
        self.logger = TraceLoggerFactory.get_logger("conversation_manager")
        self.logger.info("ConversationManager initialized")

        if not AUTOGEN_AVAILABLE:
            self.logger.critical("AutoGen library not available")
            raise ImportError("AutoGen library not installed")

        self.agents = agents
        self.message_handler = MessageProtocolHandler()
        self.group_chats: Dict[str, Any] = {}

        # Conversation history
        self.conversation_history: List[Dict] = []

        self.logger.debug(
            "Conversation manager ready",
            num_agents=len(agents),
            agent_names=list(agents.keys())
        )

    def setup_agent_conversations(self) -> Dict[str, Any]:
        """
        Setup conversation configurations for different agent groups.

        Returns:
            Dictionary of conversation group names -> GroupChat instances
        """
        try:
            self.logger.log_phase_start("setup_agent_conversations")

            # Manager <-> ManagerEvaluator conversation
            planning_chat = self._setup_planning_conversation()
            self.group_chats['planning'] = planning_chat

            # Executor <-> Supervisor conversations
            nav_chat = self._setup_execution_conversation('navigation')
            info_chat = self._setup_execution_conversation('info_collection')
            display_chat = self._setup_execution_conversation('info_display')

            self.group_chats['navigation_execution'] = nav_chat
            self.group_chats['info_execution'] = info_chat
            self.group_chats['display_execution'] = display_chat

            # WorldSimulator conversation
            simulation_chat = self._setup_simulation_conversation()
            self.group_chats['simulation'] = simulation_chat

            self.logger.log_phase_end(
                "setup_agent_conversations",
                num_groups=len(self.group_chats)
            )

            return self.group_chats

        except Exception as e:
            self.logger.log_exception(e, "setup_agent_conversations")
            raise

    def _setup_planning_conversation(self) -> Any:
        """Setup Manager <-> ManagerEvaluator conversation"""
        try:
            self.logger.info("Setting up planning conversation")

            manager = self.agents.get('manager')
            evaluator = self.agents.get('manager_evaluator')

            if not manager or not evaluator:
                raise ValueError("Manager or ManagerEvaluator agent not found")

            # Create group chat for planning
            group_chat = autogen.GroupChat(
                agents=[manager, evaluator],
                messages=[],
                max_round=10
            )

            self.logger.info("Planning conversation configured")
            return group_chat

        except Exception as e:
            self.logger.log_exception(e, "_setup_planning_conversation")
            raise

    def _setup_execution_conversation(self, executor_type: str) -> Any:
        """
        Setup Executor <-> Supervisor conversation.

        Args:
            executor_type: Type of executor (navigation, info_collection, info_display)
        """
        try:
            self.logger.info(f"Setting up {executor_type} execution conversation")

            # Map executor types to agent names
            executor_map = {
                'navigation': 'navigation_robot',
                'info_collection': 'info_collection_robot',
                'info_display': 'info_display_robot'
            }

            supervisor_map = {
                'navigation': 'nav_supervisor',
                'info_collection': 'info_supervisor',
                'info_display': 'display_supervisor'
            }

            executor = self.agents.get(executor_map[executor_type])
            supervisor = self.agents.get(supervisor_map[executor_type])

            if not executor or not supervisor:
                raise ValueError(f"Executor or supervisor for {executor_type} not found")

            # Create group chat
            group_chat = autogen.GroupChat(
                agents=[executor, supervisor],
                messages=[],
                max_round=5  # Max retry attempts
            )

            self.logger.info(f"{executor_type} execution conversation configured")
            return group_chat

        except Exception as e:
            self.logger.log_exception(e, f"_setup_execution_conversation: {executor_type}")
            raise

    def _setup_simulation_conversation(self) -> Any:
        """Setup WorldSimulator conversation"""
        try:
            self.logger.info("Setting up simulation conversation")

            simulator = self.agents.get('world_simulator')

            if not simulator:
                raise ValueError("WorldSimulator agent not found")

            # Create group chat (simulator may interact with system)
            group_chat = autogen.GroupChat(
                agents=[simulator],
                messages=[],
                max_round=1
            )

            self.logger.info("Simulation conversation configured")
            return group_chat

        except Exception as e:
            self.logger.log_exception(e, "_setup_simulation_conversation")
            raise

    def execute_planning_phase(
        self,
        world_state: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Execute planning phase: Manager generates plans, Evaluator selects best.

        Args:
            world_state: Current world state

        Returns:
            Selected plan dictionary
        """
        try:
            self.logger.log_phase_start("planning_phase", world_state=world_state)

            manager = self.agents['manager']
            evaluator = self.agents['manager_evaluator']

            # Step 1: Manager generates candidate plans
            self.logger.info("Requesting candidate plans from Manager")

            planning_prompt = f"""Generate candidate plans for the current world state.

World State:
{world_state}

Provide 3-5 diverse candidate plans in JSON format.
"""

            # Initiate conversation
            manager_response = manager.generate_reply(
                messages=[{"role": "user", "content": planning_prompt}]
            )

            self.logger.log_agent_action(
                "Manager",
                "generate_plans",
                response_length=len(str(manager_response))
            )

            # Parse manager response
            plans_message = self.message_handler.parse_agent_response(
                str(manager_response)
            )

            if not plans_message or not self.message_handler.validate_message_schema(plans_message):
                self.logger.error("Invalid plans message from Manager")
                raise ValueError("Manager produced invalid plans message")

            # Step 2: Evaluator selects best plan
            self.logger.info("Requesting plan evaluation from ManagerEvaluator")

            eval_prompt = f"""Evaluate the following candidate plans and select the best one.

Plans:
{plans_message}

World State:
{world_state}

Provide selection with scores and reasoning in JSON format.
"""

            evaluator_response = evaluator.generate_reply(
                messages=[{"role": "user", "content": eval_prompt}]
            )

            self.logger.log_agent_action(
                "ManagerEvaluator",
                "evaluate_plans",
                response_length=len(str(evaluator_response))
            )

            # Parse evaluator response
            selected_message = self.message_handler.parse_agent_response(
                str(evaluator_response)
            )

            if not selected_message or not self.message_handler.validate_message_schema(selected_message):
                self.logger.error("Invalid selection message from ManagerEvaluator")
                raise ValueError("ManagerEvaluator produced invalid selection message")

            selected_plan = selected_message.get('plan', {})

            self.logger.log_phase_end(
                "planning_phase",
                selected_plan_id=selected_plan.get('id')
            )

            # Record in history
            self.conversation_history.append({
                "phase": "planning",
                "manager_plans": plans_message,
                "evaluator_selection": selected_message
            })

            return selected_plan

        except Exception as e:
            self.logger.log_exception(e, "execute_planning_phase")
            raise

    def execute_action_phase(
        self,
        selected_plan: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Execute action phase: Assign tasks to executors, validate with supervisors.

        Args:
            selected_plan: The selected plan from planning phase

        Returns:
            Dictionary of validated actions by executor
        """
        try:
            self.logger.log_phase_start("action_phase", plan_id=selected_plan.get('id'))

            # Assign tasks to executors
            task_assignments = self._assign_tasks_to_executors(selected_plan)

            validated_actions = {}

            # Execute each task with supervision
            for executor_name, task in task_assignments.items():
                self.logger.info(
                    f"Executing task with {executor_name}",
                    task=task
                )

                validated_action = self._execute_supervised_task(
                    executor_name,
                    task
                )

                validated_actions[executor_name] = validated_action

            self.logger.log_phase_end(
                "action_phase",
                num_actions=len(validated_actions)
            )

            # Record in history
            self.conversation_history.append({
                "phase": "action",
                "task_assignments": task_assignments,
                "validated_actions": validated_actions
            })

            return validated_actions

        except Exception as e:
            self.logger.log_exception(e, "execute_action_phase")
            raise

    def _assign_tasks_to_executors(
        self,
        plan: Dict[str, Any]
    ) -> Dict[str, Dict]:
        """
        Assign tasks from plan to appropriate executors.

        Args:
            plan: Selected plan

        Returns:
            Dictionary mapping executor names to tasks
        """
        try:
            self.logger.info("Assigning tasks to executors")

            # Extract steps from plan
            steps = plan.get('steps', [])

            assignments = {}

            # Simple task assignment logic (can be enhanced)
            for i, step in enumerate(steps):
                step_lower = str(step).lower()

                # Determine executor based on step content
                if any(keyword in step_lower for keyword in ['move', 'navigate', 'go']):
                    executor = 'navigation_robot'
                elif any(keyword in step_lower for keyword in ['scan', 'collect', 'read']):
                    executor = 'info_collection_robot'
                elif any(keyword in step_lower for keyword in ['display', 'show', 'present']):
                    executor = 'info_display_robot'
                else:
                    # Default to navigation
                    executor = 'navigation_robot'

                # Create task
                task = {
                    "id": f"task_{i}",
                    "description": step,
                    "plan_id": plan.get('id'),
                    "step_index": i
                }

                assignments[executor] = task

            self.logger.debug(
                "Task assignment complete",
                assignments=assignments
            )

            return assignments

        except Exception as e:
            self.logger.log_exception(e, "_assign_tasks_to_executors")
            raise

    def _execute_supervised_task(
        self,
        executor_name: str,
        task: Dict[str, Any],
        max_retries: int = 3
    ) -> Dict[str, Any]:
        """
        Execute task with executor and validate with supervisor.

        Args:
            executor_name: Name of executor agent
            task: Task dictionary
            max_retries: Maximum retry attempts

        Returns:
            Validated action dictionary
        """
        try:
            self.logger.info(
                f"Executing supervised task with {executor_name}",
                task_id=task.get('id')
            )

            executor = self.agents[executor_name]

            # Determine supervisor
            supervisor_map = {
                'navigation_robot': 'nav_supervisor',
                'info_collection_robot': 'info_supervisor',
                'info_display_robot': 'display_supervisor'
            }
            supervisor_name = supervisor_map[executor_name]
            supervisor = self.agents[supervisor_name]

            # Retry loop
            for attempt in range(max_retries):
                self.logger.debug(
                    f"Attempt {attempt + 1}/{max_retries}",
                    executor=executor_name
                )

                # Executor generates action
                task_prompt = f"""Execute the following task:

Task: {task}

Generate a specific action in JSON format.
"""

                executor_response = executor.generate_reply(
                    messages=[{"role": "user", "content": task_prompt}]
                )

                self.logger.log_agent_action(
                    executor_name,
                    "generate_action",
                    attempt=attempt + 1
                )

                # Parse action
                action_message = self.message_handler.parse_agent_response(
                    str(executor_response)
                )

                if not action_message:
                    self.logger.warning(f"Invalid action from {executor_name}, retrying")
                    continue

                # Supervisor validates action
                validation_prompt = f"""Validate the following action:

Action: {action_message}

Task Context: {task}

Provide validation result in JSON format.
"""

                supervisor_response = supervisor.generate_reply(
                    messages=[{"role": "user", "content": validation_prompt}]
                )

                self.logger.log_agent_action(
                    supervisor_name,
                    "validate_action",
                    attempt=attempt + 1
                )

                # Parse validation
                validation_message = self.message_handler.parse_agent_response(
                    str(supervisor_response)
                )

                if validation_message and validation_message.get('validation_result'):
                    self.logger.info(
                        f"Action validated successfully",
                        executor=executor_name,
                        attempts=attempt + 1
                    )
                    return validation_message

                # Log validation failure
                self.logger.warning(
                    f"Action validation failed",
                    executor=executor_name,
                    attempt=attempt + 1,
                    feedback=validation_message.get('feedback') if validation_message else None
                )

            # Max retries exceeded
            self.logger.error(
                f"Max retries exceeded for {executor_name}",
                task_id=task.get('id')
            )

            # Return last validation attempt
            return validation_message or {
                "type": "validated_action",
                "action": {},
                "validation_result": False,
                "feedback": "Max retries exceeded"
            }

        except Exception as e:
            self.logger.log_exception(e, f"_execute_supervised_task: {executor_name}")
            raise

    def execute_simulation_phase(
        self,
        validated_actions: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Execute simulation phase: Apply actions via WorldSimulator.

        Args:
            validated_actions: Dictionary of validated actions

        Returns:
            New world state
        """
        try:
            self.logger.log_phase_start(
                "simulation_phase",
                num_actions=len(validated_actions)
            )

            simulator = self.agents['world_simulator']

            # Prepare actions for simulation
            simulation_prompt = f"""Apply the following validated actions to the world state:

Actions:
{validated_actions}

Return the updated world state and observations in JSON format.
"""

            simulator_response = simulator.generate_reply(
                messages=[{"role": "user", "content": simulation_prompt}]
            )

            self.logger.log_agent_action(
                "WorldSimulator",
                "simulate_actions",
                response_length=len(str(simulator_response))
            )

            # Parse simulation response
            env_response = self.message_handler.parse_agent_response(
                str(simulator_response)
            )

            if not env_response or not self.message_handler.validate_message_schema(env_response):
                self.logger.error("Invalid response from WorldSimulator")
                raise ValueError("WorldSimulator produced invalid response")

            new_world_state = env_response.get('world_state', {})

            self.logger.log_phase_end(
                "simulation_phase",
                result=env_response.get('result')
            )

            # Record in history
            self.conversation_history.append({
                "phase": "simulation",
                "actions": validated_actions,
                "env_response": env_response
            })

            return new_world_state

        except Exception as e:
            self.logger.log_exception(e, "execute_simulation_phase")
            raise

    def get_conversation_history(self) -> List[Dict]:
        """Get complete conversation history"""
        return self.conversation_history

    def clear_history(self):
        """Clear conversation history"""
        self.logger.info("Clearing conversation history")
        self.conversation_history.clear()
        self.message_handler.clear_history()
