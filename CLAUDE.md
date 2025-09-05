# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Overview

TaskWeaver is a code-first agent framework for seamlessly planning and executing data analytics tasks. It interprets user requests through code snippets and efficiently coordinates plugins to execute tasks in a stateful manner while preserving both chat history and code execution history.

## Development Commands

### Installation and Setup
```bash
# Clone and install dependencies
git clone https://github.com/microsoft/TaskWeaver.git
cd TaskWeaver
pip install -r requirements.txt

# Install in development mode
pip install -e .
```

### Testing
```bash
# Run tests using the provided script (sets PYTHONPATH correctly)
./scripts/run_pytest.sh

# Or run pytest directly from project root
export PYTHONPATH=$(pwd):$PYTHONPATH
pytest
```

### Running TaskWeaver
```bash
# Command line interface
python -m taskweaver -p ./project/

# Web UI (if available)
python -m taskweaver.cli.web -p ./project/

# Run as library
python -c "from taskweaver.app.app import TaskWeaverApp; app = TaskWeaverApp('./project')"
```

### Configuration
- Main config file: `project/taskweaver_config.json`
- Configure LLM settings (API key, model, etc.) before first use
- Default uses OpenAI GPT-4, supports multiple LLM providers

## Core Architecture

### Key Components

**TaskWeaverApp** (`taskweaver/app/app.py`)
- Main application entry point using dependency injection (Injector)
- Manages sessions and initializes core modules
- Discovers project directory and loads configuration

**Session Management** (`taskweaver/session/session.py`)
- Handles individual user sessions with unique workspaces
- Manages memory (chat + execution history) and role orchestration
- Default roles: `planner` and `code_interpreter`

**Core Roles:**
- **Planner** (`taskweaver/planner/planner.py`): Decomposes tasks, creates execution plans, coordinates between roles
- **CodeInterpreter** (`taskweaver/code_interpreter/`): Generates and executes Python code, handles data processing

**Memory System** (`taskweaver/memory/`)
- Preserves conversation history (Post/Round structure)
- Maintains execution state and in-memory data
- Supports experience learning and compression
- Shared memory between roles

**Plugin System** (`taskweaver/plugin/`)
- Base Plugin class for extending functionality
- Plugins defined in `project/plugins/` directory
- YAML configuration + Python implementation
- Examples: anomaly_detection, sql_pull_data, image2text

**Code Execution Service** (`taskweaver/ces/`)
- Containerized code execution (default mode)
- Supports local and remote execution environments
- Kernel management and session isolation

### Key Directories

- `taskweaver/`: Core framework code
- `project/`: Default project template with config, plugins, sample data
- `tests/unit_tests/`: Test suite
- `playground/UI/`: Web interface demo
- `auto_eval/`: Evaluation framework and test cases
- `docker/`: Container configurations
- `website/`: Documentation site

### Configuration System

Configuration is hierarchical:
1. `project/taskweaver_config.json` (main config)
2. Environment variables  
3. Runtime parameters

Key config areas:
- LLM settings (`llm.*`)
- Role configurations
- Plugin settings
- Execution environment (container vs local)
- Memory and experience settings

### Plugin Development

Plugins consist of:
- `plugin_name.yaml`: Schema definition and configuration
- `plugin_name.py`: Python implementation inheriting from Plugin base class
- Located in `project/plugins/` directory

### Memory and Experience

- **Conversation Memory**: Structured as Sessions → Rounds → Posts
- **Experience System**: Learns from interactions to improve future performance
- **Compression**: Handles long conversation contexts
- **Shared Memory**: Cross-role information sharing

### Extension Points

- **Custom Roles**: Extend Role base class for specialized agents
- **LLM Providers**: Add support for new LLM APIs in `taskweaver/llm/`
- **Execution Environments**: Extend code execution backends
- **Memory Adapters**: Custom storage and retrieval mechanisms

## Important Notes

- Requires Python >= 3.10
- Uses container mode by default for code execution (requires Docker)
- Stateful execution preserves variables across code generations
- Built-in code verification to detect potential issues
- Session isolation prevents cross-user interference
- Supports vision input for the Planner role