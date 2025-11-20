"""
Simulation Loop Controller for AutoGen Integration
Main execution loop for multi-step simulation with comprehensive trace logging.
"""
from typing import Dict, Any, Optional, List, Callable
from datetime import datetime
import json
from trace_logger import TraceLoggerFactory
from agent_factory import AgentFactory
from conversation_manager import ConversationManager
from message_protocol import MessageProtocolHandler


class SimulationMetrics:
    """Tracks simulation performance metrics"""

    def __init__(self):
        self.start_time = datetime.now()
        self.steps_completed = 0
        self.total_actions = 0
        self.successful_actions = 0
        self.failed_actions = 0
        self.total_retries = 0
        self.phase_times: Dict[str, List[float]] = {}

    def record_phase_time(self, phase_name: str, duration: float):
        """Record time taken for a phase"""
        if phase_name not in self.phase_times:
            self.phase_times[phase_name] = []
        self.phase_times[phase_name].append(duration)

    def to_dict(self) -> Dict[str, Any]:
        """Convert metrics to dictionary"""
        return {
            "start_time": self.start_time.isoformat(),
            "end_time": datetime.now().isoformat(),
            "steps_completed": self.steps_completed,
            "total_actions": self.total_actions,
            "successful_actions": self.successful_actions,
            "failed_actions": self.failed_actions,
            "total_retries": self.total_retries,
            "phase_times": self.phase_times
        }


class SimulationLoop:
    """
    Main execution loop for multi-step simulation.
    Coordinates all phases and maintains state with full trace logging.
    """

    def __init__(
        self,
        world_spec: Dict[str, Any],
        config: Dict[str, Any],
        llm_config: Optional[Dict] = None
    ):
        """
        Initialize simulation loop.

        Args:
            world_spec: World specification dictionary
            config: Configuration including rubrics, validation rules, etc.
            llm_config: LLM configuration for AutoGen
        """
        self.logger = TraceLoggerFactory.get_logger("simulation_loop")
        self.logger.info("SimulationLoop initializing")

        self.world_spec = world_spec
        self.config = config

        # Initialize metrics
        self.metrics = SimulationMetrics()

        # Create agents
        self.logger.info("Creating agents via AgentFactory")
        self.agent_factory = AgentFactory(llm_config)
        self.agents = self.agent_factory.create_all_agents(world_spec, config)

        # Create conversation manager
        self.logger.info("Creating ConversationManager")
        self.conversation_manager = ConversationManager(self.agents)
        self.conversation_manager.setup_agent_conversations()

        # Message handler
        self.message_handler = MessageProtocolHandler()

        # Simulation state
        self.current_world_state: Optional[Dict] = None
        self.simulation_history: List[Dict] = []

        self.logger.info("SimulationLoop initialized successfully")

    def create_initial_state(self) -> Dict[str, Any]:
        """
        Create initial world state from world spec.

        Returns:
            Initial world state dictionary
        """
        try:
            self.logger.info("Creating initial world state")

            # Extract initial state from world spec
            initial_state = {
                "step": 0,
                "entities": self.world_spec.get('entities', []),
                "relationships": self.world_spec.get('relationships', []),
                "goals": self.world_spec.get('goals', []),
                "constraints": self.world_spec.get('constraints', []),
                "observations": [],
                "completed_goals": []
            }

            self.logger.debug(
                "Initial state created",
                num_entities=len(initial_state['entities']),
                num_goals=len(initial_state['goals'])
            )

            return initial_state

        except Exception as e:
            self.logger.log_exception(e, "create_initial_state")
            raise

    def is_simulation_complete(self, world_state: Dict[str, Any]) -> bool:
        """
        Check if simulation termination conditions are met.

        Args:
            world_state: Current world state

        Returns:
            True if simulation should terminate
        """
        try:
            # Check if all goals are completed
            goals = world_state.get('goals', [])
            completed = world_state.get('completed_goals', [])

            all_goals_completed = len(completed) >= len(goals)

            if all_goals_completed:
                self.logger.info("All goals completed - simulation terminating")
                return True

            # Check for failure conditions
            if 'error' in world_state and world_state['error']:
                self.logger.warning(
                    "Error condition in world state - simulation terminating",
                    error=world_state['error']
                )
                return True

            return False

        except Exception as e:
            self.logger.log_exception(e, "is_simulation_complete")
            return False

    def log_step(
        self,
        step: int,
        world_state: Dict[str, Any],
        selected_plan: Dict[str, Any],
        validated_actions: Dict[str, Any]
    ):
        """
        Log simulation step details.

        Args:
            step: Step number
            world_state: Current world state
            selected_plan: Selected plan for this step
            validated_actions: Validated actions executed
        """
        try:
            step_log = {
                "step": step,
                "timestamp": datetime.now().isoformat(),
                "world_state": world_state,
                "selected_plan": selected_plan,
                "validated_actions": validated_actions
            }

            self.simulation_history.append(step_log)

            self.logger.info(
                f"=== STEP {step} COMPLETED ===",
                plan_id=selected_plan.get('id'),
                num_actions=len(validated_actions),
                completed_goals=len(world_state.get('completed_goals', []))
            )

        except Exception as e:
            self.logger.log_exception(e, "log_step")

    def run_simulation(
        self,
        max_steps: int = 10,
        initial_world_state: Optional[Dict] = None
    ) -> Dict[str, Any]:
        """
        Run the main simulation loop.

        Args:
            max_steps: Maximum number of simulation steps
            initial_world_state: Initial world state (or None to create default)

        Returns:
            Final simulation results including history and metrics
        """
        try:
            self.logger.log_phase_start(
                "simulation",
                max_steps=max_steps
            )

            # Initialize world state
            world_state = initial_world_state or self.create_initial_state()
            self.current_world_state = world_state

            self.logger.info(
                "Starting simulation",
                initial_state=world_state
            )

            # Main simulation loop
            for step in range(max_steps):
                self.logger.info(f"\n{'='*80}\nSTEP {step + 1}/{max_steps}\n{'='*80}")

                step_start_time = datetime.now()

                # Phase 1: Planning
                self.logger.log_phase_start(f"step_{step}_planning")
                planning_start = datetime.now()

                try:
                    selected_plan = self.conversation_manager.execute_planning_phase(
                        world_state
                    )
                except Exception as e:
                    self.logger.log_exception(e, f"step_{step}_planning")
                    self.logger.error("Planning phase failed, terminating simulation")
                    break

                planning_duration = (datetime.now() - planning_start).total_seconds()
                self.metrics.record_phase_time("planning", planning_duration)
                self.logger.log_phase_end(
                    f"step_{step}_planning",
                    duration_seconds=planning_duration
                )

                # Phase 2: Action Execution & Validation
                self.logger.log_phase_start(f"step_{step}_action")
                action_start = datetime.now()

                try:
                    validated_actions = self.conversation_manager.execute_action_phase(
                        selected_plan
                    )
                except Exception as e:
                    self.logger.log_exception(e, f"step_{step}_action")
                    self.logger.error("Action phase failed, terminating simulation")
                    break

                action_duration = (datetime.now() - action_start).total_seconds()
                self.metrics.record_phase_time("action", action_duration)
                self.logger.log_phase_end(
                    f"step_{step}_action",
                    duration_seconds=action_duration
                )

                # Update metrics
                self.metrics.total_actions += len(validated_actions)
                for action in validated_actions.values():
                    if action.get('validation_result'):
                        self.metrics.successful_actions += 1
                    else:
                        self.metrics.failed_actions += 1

                # Phase 3: World Update (Simulation)
                self.logger.log_phase_start(f"step_{step}_simulation")
                sim_start = datetime.now()

                try:
                    new_world_state = self.conversation_manager.execute_simulation_phase(
                        validated_actions
                    )
                except Exception as e:
                    self.logger.log_exception(e, f"step_{step}_simulation")
                    self.logger.error("Simulation phase failed, terminating simulation")
                    break

                sim_duration = (datetime.now() - sim_start).total_seconds()
                self.metrics.record_phase_time("simulation", sim_duration)
                self.logger.log_phase_end(
                    f"step_{step}_simulation",
                    duration_seconds=sim_duration
                )

                # Phase 4: Reflection
                self.logger.log_phase_start(f"step_{step}_reflection")
                reflection_start = datetime.now()

                try:
                    reflection = self._execute_reflection_phase(
                        step,
                        world_state,
                        new_world_state
                    )
                    self._apply_reflection_updates(reflection)
                except Exception as e:
                    self.logger.log_exception(e, f"step_{step}_reflection")
                    # Reflection failure is not critical, continue

                reflection_duration = (datetime.now() - reflection_start).total_seconds()
                self.metrics.record_phase_time("reflection", reflection_duration)
                self.logger.log_phase_end(
                    f"step_{step}_reflection",
                    duration_seconds=reflection_duration
                )

                # Phase 5: Logging & State Management
                self.log_step(step + 1, new_world_state, selected_plan, validated_actions)

                # Update state
                world_state = new_world_state
                self.current_world_state = world_state
                self.metrics.steps_completed = step + 1

                step_duration = (datetime.now() - step_start_time).total_seconds()
                self.logger.info(
                    f"Step {step + 1} completed",
                    duration_seconds=step_duration
                )

                # Phase 6: Check termination conditions
                if self.is_simulation_complete(world_state):
                    self.logger.info("Simulation termination condition met")
                    break

            # Simulation complete
            self.logger.log_phase_end(
                "simulation",
                steps_completed=self.metrics.steps_completed
            )

            # Prepare final results
            results = {
                "final_world_state": world_state,
                "simulation_history": self.simulation_history,
                "metrics": self.metrics.to_dict(),
                "conversation_history": self.conversation_manager.get_conversation_history()
            }

            # Save results to trace file
            self._save_simulation_results(results)

            self.logger.info(
                "Simulation completed successfully",
                total_steps=self.metrics.steps_completed,
                total_actions=self.metrics.total_actions
            )

            return results

        except Exception as e:
            self.logger.log_exception(e, "run_simulation")
            raise

    def _execute_reflection_phase(
        self,
        step: int,
        old_world_state: Dict[str, Any],
        new_world_state: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Execute reflection phase with ReflectionAgent.

        Args:
            step: Current step number
            old_world_state: World state before actions
            new_world_state: World state after actions

        Returns:
            Reflection output dictionary
        """
        try:
            self.logger.info(f"Executing reflection for step {step}")

            reflection_agent = self.agents['reflection_agent']

            # Prepare reflection prompt
            reflection_prompt = f"""Reflect on the simulation step that just occurred.

Step: {step}

Previous World State:
{old_world_state}

New World State:
{new_world_state}

Simulation History:
{self.simulation_history[-3:] if len(self.simulation_history) >= 3 else self.simulation_history}

Provide insights, recommendations, and any suggested updates to agent strategies in JSON format.
"""

            reflection_response = reflection_agent.generate_reply(
                messages=[{"role": "user", "content": reflection_prompt}]
            )

            self.logger.log_agent_action(
                "ReflectionAgent",
                "reflect",
                step=step
            )

            # Parse reflection
            reflection_message = self.message_handler.parse_agent_response(
                str(reflection_response)
            )

            if not reflection_message:
                self.logger.warning("Invalid reflection message, using default")
                reflection_message = {
                    "type": "reflection_output",
                    "updates": {},
                    "insights": []
                }

            self.logger.debug(
                "Reflection completed",
                num_insights=len(reflection_message.get('insights', []))
            )

            return reflection_message

        except Exception as e:
            self.logger.log_exception(e, "_execute_reflection_phase")
            return {
                "type": "reflection_output",
                "updates": {},
                "insights": []
            }

    def _apply_reflection_updates(self, reflection: Dict[str, Any]):
        """
        Apply updates suggested by reflection.

        Args:
            reflection: Reflection output message
        """
        try:
            updates = reflection.get('updates', {})

            if not updates:
                self.logger.debug("No reflection updates to apply")
                return

            self.logger.info(
                "Applying reflection updates",
                num_updates=len(updates)
            )

            # Apply updates to agents (implementation depends on update structure)
            for agent_name, agent_updates in updates.items():
                self.logger.debug(
                    f"Applying updates to {agent_name}",
                    updates=agent_updates
                )
                # In a full implementation, you would update agent parameters here
                # For now, just log the updates

        except Exception as e:
            self.logger.log_exception(e, "_apply_reflection_updates")

    def _save_simulation_results(self, results: Dict[str, Any]):
        """
        Save simulation results to trace file.

        Args:
            results: Complete simulation results
        """
        try:
            from pathlib import Path

            # Create results file
            trace_dir = Path("trace")
            results_file = trace_dir / f"simulation_results_{self.logger.session_id}.json"

            with open(results_file, 'w') as f:
                json.dump(results, f, indent=2, default=str)

            self.logger.info(
                f"Simulation results saved to {results_file}"
            )

        except Exception as e:
            self.logger.log_exception(e, "_save_simulation_results")

    def get_current_state(self) -> Optional[Dict[str, Any]]:
        """Get current world state"""
        return self.current_world_state

    def get_simulation_history(self) -> List[Dict]:
        """Get simulation history"""
        return self.simulation_history

    def get_metrics(self) -> Dict[str, Any]:
        """Get simulation metrics"""
        return self.metrics.to_dict()
