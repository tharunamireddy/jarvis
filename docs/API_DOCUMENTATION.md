# API Documentation

## `main.py`

### `parse_args()`
- Parses CLI arguments.
- Supported flags:
  - `--no-stream`: disable incremental response streaming.
  - `--speak`: enable text-to-speech playback.
  - `--voice-input`: accept an audio file path for speech input.
  - `--quiet-start`: suppress the startup greeting.

### `run_jarvis(stream=True, speak=False, voice_input=False, proactive=True)`
- Initializes memory.
- Prints startup status.
- Starts the prompt loop.
- Handles exit commands: `exit`, `quit`, `bye`.
- Reads user input from text or optional audio path.
- Calls `respond_to_user()`.
- Optionally plays speech for responses.

## `core/jarvis.py`

### `run_jarvis(stream=True, speak=False, voice_input=False, proactive=True)`
- Starting point for the chat service.
- Initializes memory and prints the shell interface.
- Handles user text and optional voice input.

### `respond_to_user(user_input, stream=True)`
- Extracts facts from the user query.
- Loads current profile.
- Routes the query to an agent via `route_query()`.
- Reads project context from profile.
- Handles local system responses such as performance checks.
- Builds prompt context from recent memory, graph memory, project memory, and capabilities.
- Streams model responses and appends them into conversation memory.

### `_local_response(user_input)`
- Recognizes performance query phrases.
- Returns a static explanation for Python-related queries.

### `_fallback_response(user_input, error)`
- Returns a fallback message when model providers fail.

### `_listen_once()`
- Reads an audio file path or direct message string.
- Uses `voice.stt.transcribe_audio()` if the path is an audio file.

### `_speak_if_enabled(text, enabled)`
- Uses `voice.tts.synthesize_speech()` when speech is enabled.
- Attempts to play the generated audio with `winsound` on Windows.

## `jarvis_agents/orchestrator.py`

### `route_query(query)`
- Returns an agent string based on keywords in user input.
- Agents include: `system`, `coder`, `teacher`, `planner`, `researcher`, `memory`, and `general`.

### `build_system_prompt(agent, profile)`
- Loads a specialized agent prompt.
- Prepends a general system prompt.
- Adds formatted user profile context.

### `get_agent_prompt(agent)`
- Returns a prompt from the prompt files or agent module definitions.

### `_load_prompt_file(agent)`
- Reads prompt text from `configs/prompts/`.

### `_format_profile(profile)`
- Formats saved profile values into bullet lines.

## `models/ollama_client.py`

### `load_environment(env_file=ENV_FILE)`
- Loads `KEY=VALUE` pairs from `.env` into `os.environ`.

### `preferred_provider()`
- Returns the first available provider based on configuration and available API keys.

### `ask_model(prompt, model=None, agent='general', system=None, provider=None, max_tokens=None, temperature=None, timeout=None)`
- Asks a chat model using the first available provider.
- Falls back through Groq, OpenRouter, Google, or Ollama.
- Raises `RuntimeError` if no provider responds.

### `stream_model(prompt, model=None, agent='general', system=None, provider=None, max_tokens=None, temperature=None, timeout=None)`
- Attempts streaming from the fastest provider.
- If streaming is unavailable, gracefully falls back to a non-streaming request.

### `_provider_candidates(provider=None)`
- Resolves provider order from `JARVIS_PROVIDER`, `JARVIS_PROVIDER_ORDER`, or `configs/models.json`.

### `_provider_available(provider)`
- Checks credential availability for external providers.

### `_ask_provider(...)` and `_stream_provider(...)`
- Internal dispatch to provider-specific request implementations.

## `memory/memory_manager.py`

### `load_memory()`
- Returns the most recent saved conversation memory from `memory/user_memory.json`.

### `initialize_memory()`
- Initializes graph storage.
- Synchronizes profile data into the graph.

### `save_memory(memory)`
- Writes conversation memory to disk, capped by `JARVIS_SAVED_MEMORY_LIMIT`.

### `add_memory(item)`
- Appends a new memory item with timestamp.
- Saves memory and optionally writes project events and project notes.

### `get_recent_memories(limit=3)`
- Returns the latest conversation entries.

### `format_recent_memories(limit=3, max_chars=1600)`
- Formats recent conversation memory into a prompt-ready text block.

### `format_graph_memories(project=None, limit=8)`
- Returns graph relationship context and project events.

### `format_project_memories(project=None, limit=6)`
- Returns recent project event summaries.

### `load_profile()`
- Reads `memory/profile.json`.

### `save_profile(profile)`
- Updates the profile JSON and syncs graph relationships.

## `memory/graph_store.py`

### `init_graph(db_path=GRAPH_DB)`
- Creates SQLite tables for nodes, edges, and project events.

### `upsert_node(label, kind, properties, db_path)`
- Inserts or updates a graph node.

### `link_nodes(source_label, relation, target_label, source_kind, target_kind, properties, db_path)`
- Creates or reuses nodes and links them with an edge.

### `add_project_event(project, event_type, summary, details, db_path)`
- Appends a project event record.

### `graph_context(project=None, limit=8, db_path)`
- Returns a text summary of recent graph edges and project events.

## `memory/project_store.py`

### `project_dir(project)`
- Normalizes a project name and ensures the directory exists.

### `add_project_note(project, note_type, summary, details)`
- Adds a JSON event record to the project events file.

### `project_context(project, limit=6)`
- Reads the most recent project notes and formats them as text.

## `tools/capability_registry.py`

### `capability_context()`
- Returns a list of capability status lines for inclusion in model prompts.

## `tools/system/performance.py`

### `performance_summary()`
- Returns CPU, RAM, disk, battery, and top process memory usage on Windows.

### `is_performance_query(text)`
- Detects common system performance queries.

## `knowledge/ingest.py`

### `ingest_path(path, index_file=INDEX_FILE)`
- Indexes files or directories into a local knowledge JSON index.
- Supports text, markdown, Python, JSON, CSV, SQL, and PDF files.

### `search_knowledge(query, index_file=INDEX_FILE, limit=5)`
- Performs keyword scoring search over the knowledge index.

### `load_environment(env_file=ENV_FILE)`
- Loads environment variables from `.env`.

## Optional Voice Modules

### `voice/stt.py`
- Provides speech-to-text transcription from audio files.

### `voice/tts.py`
- Provides text-to-speech synthesis and saving of spoken audio.

## `configs/` Overview

- `configs/agents.json` — high-level agent configuration.
- `configs/models.json` — provider priority and model defaults.
- `configs/personality.json` — persona and user-facing assistant style.
- `configs/tools.json` — tool and adapter configuration.
- `configs/prompts/` — agent prompt templates for specialized contexts.
