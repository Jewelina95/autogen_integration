"""
Example usage of the AutoGen Integration system.
Demonstrates how to set up and run a simulation with trace logging.
"""

from simulation_loop import SimulationLoop
from trace_logger import TraceLoggerFactory


def example_world_spec():
    """Create an example world specification"""
    return {
        "entities": [
            {
                "id": "robot1",
                "type": "navigation_robot",
                "position": {"x": 0, "y": 0},
                "status": "idle"
            },
            {
                "id": "robot2",
                "type": "info_collection_robot",
                "position": {"x": 5, "y": 5},
                "status": "idle"
            },
            {
                "id": "target",
                "type": "location",
                "position": {"x": 10, "y": 10}
            }
        ],
        "relationships": [],
        "goals": [
            {
                "id": "goal1",
                "description": "Navigate robot1 to target location",
                "target_entity": "target",
                "completion_criteria": {
                    "type": "proximity",
                    "threshold": 1.0
                }
            }
        ],
        "constraints": [
            {
                "type": "movement_speed",
                "max_speed": 2.0
            }
        ]
    }


def example_config():
    """Create an example configuration"""
    return {
        "rubrics": {
            "efficiency": {
                "weight": 0.4,
                "description": "Minimize steps and resources"
            },
            "safety": {
                "weight": 0.3,
                "description": "Avoid collisions and errors"
            },
            "goal_achievement": {
                "weight": 0.3,
                "description": "Successfully complete goals"
            }
        },
        "navigation_rules": {
            "collision_avoidance": True,
            "max_speed": 2.0,
            "path_planning": "A*"
        },
        "info_collection_rules": {
            "accuracy_threshold": 0.95,
            "data_format": "json"
        },
        "info_display_rules": {
            "format": "text",
            "max_length": 500
        }
    }


def example_llm_config():
    """
    Create example LLM configuration.

    NOTE: Replace with your actual API key and configuration.
    """
    return {
        "config_list": [{
            "model": "gpt-4",
            "api_key": "your-api-key-here"
        }],
        "temperature": 0.7,
        "timeout": 120
    }


def run_example_simulation():
    """Run an example simulation with trace logging"""

    # Get logger for main execution
    logger = TraceLoggerFactory.get_logger("example_main")

    try:
        logger.info("Starting example simulation")

        # Create world spec and config
        world_spec = example_world_spec()
        config = example_config()
        llm_config = example_llm_config()

        logger.info("World spec and config created")

        # Create simulation loop
        simulation = SimulationLoop(
            world_spec=world_spec,
            config=config,
            llm_config=llm_config
        )

        logger.info("SimulationLoop created, starting simulation")

        # Run simulation
        results = simulation.run_simulation(
            max_steps=5,
            initial_world_state=None  # Use default initial state
        )

        logger.info(
            "Simulation completed",
            steps=results['metrics']['steps_completed'],
            total_actions=results['metrics']['total_actions']
        )

        # Print summary
        print("\n" + "="*80)
        print("SIMULATION COMPLETE")
        print("="*80)
        print(f"Steps completed: {results['metrics']['steps_completed']}")
        print(f"Total actions: {results['metrics']['total_actions']}")
        print(f"Successful actions: {results['metrics']['successful_actions']}")
        print(f"Failed actions: {results['metrics']['failed_actions']}")
        print("\nCheck trace/ directory for detailed logs")
        print("="*80)

        return results

    except Exception as e:
        logger.log_exception(e, "run_example_simulation")
        raise

    finally:
        # Close all loggers
        TraceLoggerFactory.close_all()


if __name__ == "__main__":
    """
    Run the example simulation.

    BEFORE RUNNING:
    1. Install requirements: pip install -r requirements.txt
    2. Update LLM config with your API key in example_llm_config()
    3. Run: python example_usage.py

    AFTER RUNNING:
    - Check trace/ directory for detailed logs
    - Review JSON trace files for structured data
    - Use logs to debug any issues
    """

    print("AutoGen Integration - Example Simulation")
    print("="*80)
    print("\nNOTE: This example requires:")
    print("1. pyautogen installed (pip install pyautogen)")
    print("2. Valid API key configured in example_llm_config()")
    print("\nAll execution will be logged to trace/ directory")
    print("="*80 + "\n")

    # Run the simulation
    run_example_simulation()
