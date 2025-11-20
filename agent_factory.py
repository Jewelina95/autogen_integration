"""
Agent Factory for AutoGen Integration
Creates and configures all AutoGen agents for the simulation.
"""
from typing import Dict, Any, Optional, List, Callable
from trace_logger import TraceLoggerFactory

try:
    import autogen
    AUTOGEN_AVAILABLE = True
except ImportError:
    AUTOGEN_AVAILABLE = False


class AgentFactory:
    """
    Creates and configures all AutoGen agents for the simulation.
    Provides centralized agent creation with consistent configuration.
    """

    def __init__(self, llm_config: Optional[Dict] = None):
        """
        Initialize agent factory.

        Args:
            llm_config: Configuration for LLM (API keys, model settings, etc.)
        """
        self.logger = TraceLoggerFactory.get_logger("agent_factory")
        self.logger.info("AgentFactory initialized")

        if not AUTOGEN_AVAILABLE:
            self.logger.critical("AutoGen library not available - install pyautogen")
            raise ImportError("AutoGen library not installed. Run: pip install pyautogen")

        # Default LLM config if none provided
        self.llm_config = llm_config or {
            "config_list": [{
                "model": "gpt-4",
                "api_key": "your-api-key-here"
            }],
            "temperature": 0.7,
            "timeout": 120
        }

        self.logger.debug("LLM config set", config=self.llm_config)

        # Registry of created agents
        self.agents: Dict[str, Any] = {}

    def create_manager_agent(
        self,
        world_spec: Dict[str, Any],
        name: str = "Manager"
    ) -> Any:
        """
        Create the Manager agent for high-level planning.

        Args:
            world_spec: World specification dictionary
            name: Agent name

        Returns:
            AutoGen ConversableAgent
        """
        try:
            self.logger.info(f"Creating Manager agent: {name}")

            system_message = f"""You are the Manager agent in a multi-agent simulation system.

Your responsibilities:
1. Analyze the current world state
2. Generate multiple candidate plans to achieve goals
3. Consider constraints and resources
4. Output structured JSON messages with candidate plans

World Specification:
{world_spec}

Output Format:
{{
    "type": "candidate_plans",
    "plans": [
        {{
            "id": "plan_1",
            "description": "Plan description",
            "steps": ["step1", "step2"],
            "estimated_cost": 10,
            "expected_outcome": "outcome description"
        }}
    ]
}}

Always output valid JSON. Be thorough and consider multiple approaches.
"""

            agent = autogen.ConversableAgent(
                name=name,
                system_message=system_message,
                llm_config=self.llm_config,
                human_input_mode="NEVER"
            )

            self.agents[name] = agent
            self.logger.info(f"Manager agent created: {name}")
            return agent

        except Exception as e:
            self.logger.log_exception(e, f"create_manager_agent: {name}")
            raise

    def create_evaluator_agent(
        self,
        rubrics: Dict[str, Any],
        name: str = "ManagerEvaluator"
    ) -> Any:
        """
        Create the ManagerEvaluator agent for plan selection.

        Args:
            rubrics: Evaluation rubrics and criteria
            name: Agent name

        Returns:
            AutoGen ConversableAgent
        """
        try:
            self.logger.info(f"Creating Evaluator agent: {name}")

            system_message = f"""You are the ManagerEvaluator agent.

Your responsibilities:
1. Receive candidate plans from Manager
2. Evaluate each plan against rubrics
3. Select the best plan
4. Provide scoring and reasoning

Evaluation Rubrics:
{rubrics}

Output Format:
{{
    "type": "selected_plan",
    "plan": {{"id": "plan_X", ...}},
    "scores": [0.9, 0.8, 0.95],
    "reasoning": "Explanation of selection"
}}

Always be objective and thorough in your evaluation.
"""

            agent = autogen.ConversableAgent(
                name=name,
                system_message=system_message,
                llm_config=self.llm_config,
                human_input_mode="NEVER"
            )

            self.agents[name] = agent
            self.logger.info(f"Evaluator agent created: {name}")
            return agent

        except Exception as e:
            self.logger.log_exception(e, f"create_evaluator_agent: {name}")
            raise

    def create_executor_agent(
        self,
        executor_type: str,
        capabilities: List[str],
        world_spec: Dict[str, Any],
        name: Optional[str] = None
    ) -> Any:
        """
        Create an Executor agent (Navigation, InfoCollection, InfoDisplay).

        Args:
            executor_type: Type of executor (navigation, info_collection, info_display)
            capabilities: List of agent capabilities
            world_spec: World specification
            name: Agent name (auto-generated if None)

        Returns:
            AutoGen ConversableAgent
        """
        try:
            if name is None:
                name = f"{executor_type.capitalize()}Executor"

            self.logger.info(f"Creating Executor agent: {name} ({executor_type})")

            system_message = f"""You are a {executor_type} executor agent.

Your capabilities:
{', '.join(capabilities)}

Your responsibilities:
1. Receive assigned tasks from Manager
2. Execute tasks using your capabilities
3. Generate specific actions
4. Report results

World Specification:
{world_spec}

Output Format:
{{
    "type": "executor_action",
    "action": {{
        "type": "{executor_type}",
        "command": "specific_command",
        "parameters": {{}},
        "target": "target_object_or_location"
    }}
}}

Always execute tasks precisely and report results clearly.
"""

            agent = autogen.ConversableAgent(
                name=name,
                system_message=system_message,
                llm_config=self.llm_config,
                human_input_mode="NEVER"
            )

            self.agents[name] = agent
            self.logger.info(f"Executor agent created: {name}")
            return agent

        except Exception as e:
            self.logger.log_exception(e, f"create_executor_agent: {name}")
            raise

    def create_supervisor_agent(
        self,
        supervised_type: str,
        validation_rules: Dict[str, Any],
        name: Optional[str] = None
    ) -> Any:
        """
        Create a Supervisor agent for action validation.

        Args:
            supervised_type: Type of executor being supervised
            validation_rules: Rules for validating actions
            name: Agent name (auto-generated if None)

        Returns:
            AutoGen ConversableAgent
        """
        try:
            if name is None:
                name = f"{supervised_type.capitalize()}Supervisor"

            self.logger.info(f"Creating Supervisor agent: {name}")

            system_message = f"""You are a {supervised_type} supervisor agent.

Your responsibilities:
1. Receive actions from {supervised_type} executor
2. Validate actions against rules and constraints
3. Provide feedback for improvements
4. Approve or reject actions

Validation Rules:
{validation_rules}

Output Format:
{{
    "type": "validated_action",
    "action": {{...}},
    "validation_result": true/false,
    "feedback": "Explanation and suggestions"
}}

Be thorough in validation and provide constructive feedback.
"""

            agent = autogen.ConversableAgent(
                name=name,
                system_message=system_message,
                llm_config=self.llm_config,
                human_input_mode="NEVER"
            )

            self.agents[name] = agent
            self.logger.info(f"Supervisor agent created: {name}")
            return agent

        except Exception as e:
            self.logger.log_exception(e, f"create_supervisor_agent: {name}")
            raise

    def create_world_simulator_agent(
        self,
        world_spec: Dict[str, Any],
        name: str = "WorldSimulator"
    ) -> Any:
        """
        Create the WorldSimulator agent for environment simulation.

        Args:
            world_spec: Complete world specification
            name: Agent name

        Returns:
            AutoGen ConversableAgent
        """
        try:
            self.logger.info(f"Creating WorldSimulator agent: {name}")

            system_message = f"""You are the WorldSimulator agent.

Your responsibilities:
1. Receive validated actions from supervisors
2. Simulate action effects on the world state
3. Update world state consistently
4. Return new world state and observations

World Specification:
{world_spec}

Output Format:
{{
    "type": "env_response",
    "result": "success/failure with description",
    "world_state": {{
        "entities": [...],
        "relationships": [...],
        "observations": [...]
    }}
}}

Maintain consistency and follow world rules strictly.
"""

            agent = autogen.ConversableAgent(
                name=name,
                system_message=system_message,
                llm_config=self.llm_config,
                human_input_mode="NEVER"
            )

            self.agents[name] = agent
            self.logger.info(f"WorldSimulator agent created: {name}")
            return agent

        except Exception as e:
            self.logger.log_exception(e, f"create_world_simulator_agent: {name}")
            raise

    def create_reflection_agent(
        self,
        name: str = "ReflectionAgent"
    ) -> Any:
        """
        Create the Reflection agent for learning and improvement.

        Args:
            name: Agent name

        Returns:
            AutoGen ConversableAgent
        """
        try:
            self.logger.info(f"Creating Reflection agent: {name}")

            system_message = """You are the ReflectionAgent.

Your responsibilities:
1. Analyze simulation history and outcomes
2. Identify patterns, successes, and failures
3. Suggest improvements to agent strategies
4. Update agent prompts or parameters

Output Format:
{
    "type": "reflection_output",
    "updates": {
        "agent_name": {
            "parameter": "new_value",
            "reason": "explanation"
        }
    },
    "insights": [
        "Key insight 1",
        "Key insight 2"
    ],
    "recommendations": [
        "Recommendation 1",
        "Recommendation 2"
    ]
}

Provide actionable insights based on evidence from simulation history.
"""

            agent = autogen.ConversableAgent(
                name=name,
                system_message=system_message,
                llm_config=self.llm_config,
                human_input_mode="NEVER"
            )

            self.agents[name] = agent
            self.logger.info(f"Reflection agent created: {name}")
            return agent

        except Exception as e:
            self.logger.log_exception(e, f"create_reflection_agent: {name}")
            raise

    def create_all_agents(
        self,
        world_spec: Dict[str, Any],
        config: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Create all agents needed for the simulation.

        Args:
            world_spec: World specification
            config: Configuration including rubrics, validation rules, etc.

        Returns:
            Dictionary mapping agent names to agent instances
        """
        try:
            self.logger.log_phase_start("create_all_agents")

            agents = {}

            # Core planning agents
            self.logger.info("Creating core planning agents")
            agents['manager'] = self.create_manager_agent(world_spec)
            agents['manager_evaluator'] = self.create_evaluator_agent(
                config.get('rubrics', {})
            )

            # Executor agents
            self.logger.info("Creating executor agents")
            agents['navigation_robot'] = self.create_executor_agent(
                'navigation',
                ['move', 'navigate', 'pathfind'],
                world_spec,
                name='NavigationRobot'
            )
            agents['info_collection_robot'] = self.create_executor_agent(
                'info_collection',
                ['scan', 'read', 'collect_data'],
                world_spec,
                name='InfoCollectionRobot'
            )
            agents['info_display_robot'] = self.create_executor_agent(
                'info_display',
                ['display', 'show', 'present'],
                world_spec,
                name='InfoDisplayRobot'
            )

            # Supervisor agents
            self.logger.info("Creating supervisor agents")
            agents['nav_supervisor'] = self.create_supervisor_agent(
                'navigation',
                config.get('navigation_rules', {})
            )
            agents['info_supervisor'] = self.create_supervisor_agent(
                'info_collection',
                config.get('info_collection_rules', {})
            )
            agents['display_supervisor'] = self.create_supervisor_agent(
                'info_display',
                config.get('info_display_rules', {})
            )

            # Environment and reflection
            self.logger.info("Creating environment and reflection agents")
            agents['world_simulator'] = self.create_world_simulator_agent(world_spec)
            agents['reflection_agent'] = self.create_reflection_agent()

            self.logger.log_phase_end(
                "create_all_agents",
                total_agents=len(agents)
            )

            return agents

        except Exception as e:
            self.logger.log_exception(e, "create_all_agents")
            raise

    def get_agent(self, name: str) -> Optional[Any]:
        """Get agent by name"""
        return self.agents.get(name)

    def list_agents(self) -> List[str]:
        """List all created agent names"""
        return list(self.agents.keys())
