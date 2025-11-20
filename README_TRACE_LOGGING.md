# Trace Logging System

## Overview

This AutoGen integration uses a **comprehensive trace logging system** instead of console.log for debugging. All runtime logs are stored in the `trace/` directory for post-execution analysis.

## Why Trace Logging?

❌ **Console logs are lost** after execution
✅ **Trace logs are persistent** and can be reviewed anytime
✅ **Structured data** in both text and JSON formats
✅ **Complete debugging history** for issue analysis

## Trace Directory Structure

```
trace/
├── agent_factory_YYYYMMDD_HHMMSS.log      # Agent creation logs
├── agent_factory_YYYYMMDD_HHMMSS.json     # Structured agent data
├── conversation_manager_*.log              # Conversation flow logs
├── conversation_manager_*.json             # Message exchanges
├── message_protocol_*.log                  # Message parsing/validation
├── message_protocol_*.json                 # Message history
├── simulation_loop_*.log                   # Main simulation logs
├── simulation_loop_*.json                  # Structured simulation data
└── simulation_results_*.json               # Final results
```

## Log Levels

- **DEBUG**: Detailed information for diagnosing problems
- **INFO**: General information about execution flow
- **WARNING**: Warning messages about potential issues
- **ERROR**: Error messages when something fails
- **CRITICAL**: Critical issues that stop execution

## Using Trace Logs for Debugging

### 1. Find the Issue

When you report a bug, include:
- What you were trying to do
- What went wrong
- Approximate time of the issue

### 2. Locate Relevant Logs

```bash
# List all logs sorted by time
ls -lt trace/

# Find logs from a specific component
ls trace/conversation_manager_*.log

# Search for errors across all logs
grep -r "ERROR" trace/

# Search for specific keywords
grep -r "validation failed" trace/
```

### 3. Analyze Log Files

**Text logs** (`*.log`):
- Human-readable format
- Includes timestamps, log levels, and context
- Good for reading execution flow

**JSON logs** (`*.json`):
- Structured data format
- Machine-readable
- Good for programmatic analysis

### 4. Common Debugging Patterns

#### Check Phase Execution
```bash
# See which phases completed successfully
grep "PHASE START" trace/simulation_loop_*.log
grep "PHASE END" trace/simulation_loop_*.log
```

#### Check Message Exchanges
```bash
# See all agent communications
grep "Message Exchange" trace/message_protocol_*.log
```

#### Find Validation Failures
```bash
# Find action validation issues
grep "validation_result.*false" trace/conversation_manager_*.json
```

#### Check Exceptions
```bash
# Find all exceptions
grep "Exception" trace/*.log
```

## Example: Debugging a Failed Simulation

### Step 1: Identify the Problem
You notice the simulation fails at step 3.

### Step 2: Check Simulation Logs
```bash
cat trace/simulation_loop_YYYYMMDD_HHMMSS.log
```

Look for:
- `=== STEP 3 ===`
- Errors or warnings around that step
- Which phase failed

### Step 3: Check Component Logs

If planning phase failed:
```bash
cat trace/conversation_manager_YYYYMMDD_HHMMSS.log | grep -A 10 "planning_phase"
```

If message parsing failed:
```bash
cat trace/message_protocol_YYYYMMDD_HHMMSS.log | grep "ERROR"
```

### Step 4: Review JSON Traces

For structured data analysis:
```bash
# View conversation history
cat trace/conversation_manager_YYYYMMDD_HHMMSS.json | jq '.[] | select(.phase == "planning")'

# View all error messages
cat trace/*_YYYYMMDD_HHMMSS.json | jq '.[] | select(.level == "ERROR")'
```

### Step 5: Check Final Results

```bash
# View complete simulation results
cat trace/simulation_results_YYYYMMDD_HHMMSS.json | jq .
```

## Logging in Your Own Code

If you extend this system, use the trace logger:

```python
from trace_logger import TraceLoggerFactory

# Get logger for your component
logger = TraceLoggerFactory.get_logger("my_component")

# Log at different levels
logger.debug("Detailed debug info", variable=value)
logger.info("General information", status="running")
logger.warning("Something unusual", issue="timeout")
logger.error("An error occurred", error_code=500)
logger.critical("Critical failure", system="database")

# Log exceptions with full traceback
try:
    risky_operation()
except Exception as e:
    logger.log_exception(e, "risky_operation")

# Log agent actions
logger.log_agent_action("AgentName", "action_type", param1=value1)

# Log state changes
logger.log_state_change(old_state, new_state, reason="update")

# Log message exchanges
logger.log_message_exchange("sender", "receiver", message_dict)

# Log phase boundaries
logger.log_phase_start("phase_name", **kwargs)
logger.log_phase_end("phase_name", **kwargs)
```

## Tips for Effective Debugging

1. **Always include timestamps** when reporting issues
2. **Search across all log files** - issues may span components
3. **Check JSON logs** for structured data analysis
4. **Look for patterns** - similar errors may indicate root cause
5. **Review phase boundaries** - know where things went wrong
6. **Compare successful vs failed runs** - find the difference

## Cleaning Up Logs

Logs can accumulate over time. To clean up:

```bash
# Remove logs older than 7 days
find trace/ -name "*.log" -mtime +7 -delete
find trace/ -name "*.json" -mtime +7 -delete

# Remove all logs (careful!)
rm -rf trace/*.log trace/*.json
```

## Important Notes

- **NO console.log()** is used in this codebase
- **ALL logs go to trace/** directory
- **Logs persist** across sessions
- **Both formats** (text + JSON) are always created
- **Session IDs** in filenames help track related logs

## Reporting Issues

When reporting a bug, please provide:

1. **Description** of what you were trying to do
2. **Error message** or unexpected behavior
3. **Relevant log files** from trace/ directory
4. **Timestamp** of when the issue occurred
5. **Configuration** you were using

Example:
```
Issue: Simulation fails during planning phase
Time: 2024-01-15 14:30:00
Logs: trace/simulation_loop_20240115_143000.log
      trace/conversation_manager_20240115_143000.log
Error: "Manager produced invalid plans message"
```

This allows for efficient root cause analysis using the trace logs!
