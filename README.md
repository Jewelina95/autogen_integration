# AutoGen Integration

## Overview
Contains AutoGen framework integration components including conversation management, message passing, and the main simulation loop.

## Components

### 1. Multi-Agent Conversation Manager
**Purpose**: Orchestrates AutoGen conversation flow between agents
**Location**: `conversation_manager.py`

```python
class ConversationManager:
    """
    Manages AutoGen conversation flow for multi-agent simulation.
    
    Key Functions:
    1. setup_agent_conversations() -> Dict[str, autogen.GroupChat]
       - Create Manager -> ManagerEvaluator conversation
       - Setup Executor -> ExecutionSupervisor conversations  
       - Configure WorldSimulator message handling
    
    2. execute_planning_phase(world_state) -> selected_plan
       - Manager generates candidate plans
       - ManagerEvaluator selects best plan
       - Handle message passing and conversation flow
    
    3. execute_action_phase(selected_plan) -> validated_actions
       - Assign tasks to executors
       - Supervisor validation loops
       - Retry and escalation handling
    
    4. execute_simulation_phase(validated_actions) -> new_world_state
       - Apply actions via WorldSimulator
       - Update world state
       - Generate step summary
    
    Required AutoGen Components:
    - autogen.ConversableAgent for all agents
    - autogen.GroupChat for multi-agent conversations
    - autogen.UserProxyAgent for human oversight (optional)
    - Message termination and flow control
    """
```

### 2. Message Protocol Handler
**Purpose**: Manages structured message passing between agents
**Location**: `message_protocol.py`

```python
class MessageProtocolHandler:
    """
    Handles structured JSON message passing between AutoGen agents.
    
    Message Types:
    1. Manager -> ManagerEvaluator:
       {"type": "candidate_plans", "plans": [...]}
    
    2. ManagerEvaluator -> Manager: 
       {"type": "selected_plan", "plan": {...}, "scores": [...]}
    
    3. Manager -> Executors:
       {"type": "assigned_task", "task": {...}, "context": {...}}
    
    4. Executor -> ExecutionSupervisor:
       {"type": "executor_action", "action": {...}}
    
    5. ExecutionSupervisor -> WorldSimulator:
       {"type": "validated_action", "action": {...}}
    
    6. WorldSimulator -> System:
       {"type": "env_response", "result": "...", "world_state": {...}}
    
    7. ReflectionAgent -> System:
       {"type": "reflection_output", "updates": {...}}
    
    Functions:
    - validate_message_schema(message, expected_type) -> bool
    - parse_agent_response(response_text) -> Dict
    - format_message_for_agent(data, target_agent) -> str
    - handle_message_errors(error, context) -> str
    """
```

### 3. Simulation Loop Controller
**Purpose**: Main simulation execution loop
**Location**: `simulation_loop.py`

```python
class SimulationLoop:
    """
    Main execution loop for multi-step simulation.
    
    Core Loop Implementation:
    
    def run_simulation(max_steps=10, initial_world_state=None):
        world_state = initial_world_state or create_initial_state()
        
        for step in range(max_steps):
            # Phase 1: Planning
            candidate_plans = manager.generate_candidates(world_state)
            selected_plan = manager_evaluator.evaluate(candidate_plans, world_state)
            
            # Phase 2: Task Assignment  
            tasks = assign_to_executors(selected_plan)
            
            # Phase 3: Action Execution & Validation
            validated_actions = {}
            for executor_id, task in tasks.items():
                action = executors[executor_id].execute(task)
                validated = supervisors[executor_id].validate(action)
                validated_actions[executor_id] = validated
            
            # Phase 4: World Update
            new_world_state = world_simulator.step(validated_actions)
            
            # Phase 5: Reflection
            reflection = reflection_agent.reflect(history, world_state)
            apply_updates(reflection.updates)
            
            # Phase 6: Logging & State Management
            log_step(step, world_state, selected_plan, validated_actions)
            world_state = new_world_state
            
            # Check termination conditions
            if is_simulation_complete(world_state):
                break
    
    State Management:
    - Persistent state tracking across steps
    - History logging for reflection
    - Error recovery and graceful degradation
    - Performance monitoring and metrics
    """
```

### 4. Agent Registry and Factory
**Purpose**: Agent instantiation and management
**Location**: `agent_factory.py`

```python
class AgentFactory:
    """
    Creates and configures all AutoGen agents for the simulation.
    
    Agent Creation:
    def create_all_agents(world_spec, config) -> Dict[str, autogen.ConversableAgent]:
        agents = {}
        
        # Core planning agents
        agents['manager'] = create_manager_agent(world_spec)
        agents['manager_evaluator'] = create_evaluator_agent(config.rubrics)
        
        # Executor agents  
        agents['navigation_robot'] = create_navigation_agent(world_spec)
        agents['info_collection_robot'] = create_info_agent(world_spec)
        agents['info_display_robot'] = create_display_agent(world_spec)
        
        # Supervision agents
        agents['nav_supervisor'] = create_supervisor_agent('navigation')
        agents['info_supervisor'] = create_supervisor_agent('info_collection')
        agents['display_supervisor'] = create_supervisor_agent('info_display')
        
        # Environment and reflection
        agents['world_simulator'] = create_world_sim_agent(world_spec)
        agents['reflection_agent'] = create_reflection_agent()
        
        return agents
    
    Agent Configuration:
    - System prompts and role definitions
    - Message handling and termination criteria
    - Tool access and permissions
    - Error handling and recovery behaviors
    """
```

## Dependencies
- AutoGen framework
- Core agents (from core_agents/)
- World environment (from world_environment/)
- Utils (from utils/)

## Key Features
- Structured message passing protocol
- Error handling and recovery
- State persistence across simulation steps
- Comprehensive logging and tracing
- Performance monitoring