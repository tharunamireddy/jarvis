# Jarvis

Jarvis is a local AI assistant and productivity shell for Windows. It combines a conversational chat loop, specialized agents, persistent memory, model provider fallback, tool capability awareness, and optional voice plus local knowledge ingestion.

## Quick Start

```powershell
venv\Scripts\python.exe main.py
```

Use `exit`, `quit`, or `bye` to stop.

### Optional modes

```powershell
venv\Scripts\python.exe main.py --speak
venv\Scripts\python.exe main.py --speak --voice-input
```

### Startup helper

```powershell
deployments\start_jarvis.ps1
```

## What Jarvis Does

- Routes questions to specialized agents for code, teaching, planning, research, memory, and system actions.
- Uses prompt templates and saved profile context to shape answers.
- Stores recent conversation memory and long-term graph/project memory.
- Supports flexible model provider fallback: Groq, Google, OpenRouter, and Ollama.
- Includes local system introspection for PC performance queries.
- Provides optional voice input/output and local knowledge indexing.

## Configuration

Jarvis reads `.env` and environment variables automatically.

Supported values:

```env
GROQ_API_KEY=
GOOGLE_API_KEY=
OPENROUTER_API_KEY=
JARVIS_PROVIDER_ORDER=groq,google,openrouter,ollama
JARVIS_PROVIDER=groq
JARVIS_MAX_TOKENS=650
JARVIS_TIMEOUT=25
```

Model overrides:

```env
GROQ_MODEL=llama-3.1-8b-instant
GOOGLE_MODEL=gemini-2.0-flash
OPENROUTER_MODEL=google/gemini-2.0-flash-001
OLLAMA_MODEL=qwen3:8b
```

## Storage

- `memory/user_memory.json`: recent chat history.
- `memory/profile.json`: user profile and preferences.
- `data/jarvis_graph.db`: graph relationships and project events.
- `data/projects/<project>/events.json`: project memory and event notes.
- `knowledge/index.json`: local knowledge index for search.

## Core Files

- `main.py` — application entrypoint and CLI.
- `core/jarvis.py` — main conversational loop and orchestration.
- `jarvis_agents/orchestrator.py` — agent selection and prompt assembly.
- `models/ollama_client.py` — provider fallback and model streaming.
- `memory/memory_manager.py` — memory orchestration and profile persistence.
- `memory/graph_store.py` — graph persistence using SQLite.
- `memory/project_store.py` — project-specific event notes.
- `tools/capability_registry.py` — declared available capabilities.
- `knowledge/ingest.py` — local knowledge indexing.
- `voice/stt.py`, `voice/tts.py` — optional speech input/output.

## Help and Documentation

- `docs/ARCHITECTURE.md` — architecture diagrams, component overview, and data flow.
- `docs/API_DOCUMENTATION.md` — module-level API references.

## Knowledge Ingestion

Index files and folders into local knowledge:

```powershell
venv\Scripts\python.exe knowledge\ingest.py path\to\file-or-folder
```

PDF support requires `pypdf`.

## Notes on Capabilities

Jarvis tracks which capabilities are available through `tools/capability_registry.py`.
Some actions require adapters or explicit confirmation before they can execute, especially system automation, browser control, messaging, and deployment.

## Extending Jarvis

- Add prompt templates in `configs/prompts/`.
- Add or modify agent routing rules in `jarvis_agents/orchestrator.py`.
- Add new memory behaviors in `memory/memory_manager.py`.
- Add new tool adapters in `tools/` and update capability descriptions.
