# Jarvis Architecture

## Overview
Jarvis is a local AI assistant framework built around a conversational loop, specialized agent routing, memory, model provider fallback, capability-aware tooling, and optional voice/knowledge integration.

The system is designed to keep the main shell lightweight while supporting specialist prompts, project memory, graph relationships, and adapters for system interactions.

## Key Components

- `main.py`
  - Entry point. Parses CLI flags and starts the chat loop.
- `core/jarvis.py`
  - Central orchestration: user input, local short-circuit commands, prompt assembly, model streaming, error handling, and memory writes.
- `jarvis_agents/orchestrator.py`
  - Selects the right agent for each query and builds the combined system prompt.
- `models/ollama_client.py`
  - Multi-provider model interface and provider fallback logic.
- `memory/memory_manager.py`
  - Short-term conversation memory, profile persistence, and memory formatting for prompts.
- `memory/graph_store.py`
  - Graph persistence with SQLite to store entities, edges, and project events.
- `memory/project_store.py`
  - Per-project event memory stored in JSON files under `data/projects/`.
- `tools/capability_registry.py`
  - Declares available capabilities and returns context strings for the prompt.

## Agent Routing

The router in `jarvis_agents/orchestrator.py` maps query content to these agents:

- `system` — system actions, automation, browser, screenshot, deployment, messaging.
- `coder` — coding, debugging, deployment, architecture, APIs.
- `teacher` — explanations, learning, tutorials.
- `planner` — planning, roadmaps, schedules, tasks.
- `researcher` — search, current information, research work.
- `memory` — personal memory, profile updates, goals.
- `reflection` and `daily_brief` — specialized assistant modes.
- `general` — default fallback if no explicit category matches.

## Storage Model

Jarvis stores state in three primary layers:

- `memory/user_memory.json`
  - Recent conversation history. Kept to the latest configured limit.
- `memory/profile.json`
  - User profile, preferences, current project, company, goals.
- `data/jarvis_graph.db`
  - Graph data for relationships like `user -> project`, `project -> goal`, and project events.
- `data/projects/<project>/events.json`
  - Project-specific event timeline and notes.

## Component Diagram

```mermaid
flowchart TB
  User[User]
  CLI[CLI / main.py]
  Core[Jarvis Core / core/jarvis.py]
  Router[Agent Router / jarvis_agents/orchestrator.py]
  Model[Model Client / models/ollama_client.py]
  Memory[Memory Layer]
  Graph[Graph Store / memory/graph_store.py]
  Project[Project Store / memory/project_store.py]
  Capabilities[Capability Registry]
  Voice[Voice Adapter]
  Knowledge[Knowledge Ingestor]

  User --> CLI
  CLI --> Core
  Core --> Router
  Router --> Core
  Core --> Model
  Core --> Memory
  Memory --> Graph
  Memory --> Project
  Core --> Capabilities
  Core --> Voice
  Core --> Knowledge

  subgraph "Memory Layer"
    Graph
    Project
  end
```

## UML Class Diagram

```mermaid
classDiagram
  class JarvisCore {
    +run_jarvis(stream, speak, voice_input, proactive)
    +respond_to_user(user_input, stream)
    -_local_response(user_input)
    -_fallback_response(user_input, error)
    -_listen_once()
    -_speak_if_enabled(text, enabled)
  }

  class AgentRouter {
    +route_query(query)
    +build_system_prompt(agent, profile)
    +get_agent_prompt(agent)
    -_load_prompt_file(agent)
    -_format_profile(profile)
  }

  class ModelClient {
    +preferred_provider()
    +ask_model(prompt, model, agent, system, provider, max_tokens, temperature, timeout)
    +stream_model(prompt, model, agent, system, provider, max_tokens, temperature, timeout)
  }

  class MemoryManager {
    +initialize_memory()
    +load_memory()
    +save_memory(memory)
    +add_memory(item)
    +get_recent_memories(limit)
    +format_recent_memories(limit, max_chars)
    +format_graph_memories(project, limit)
    +format_project_memories(project, limit)
    +load_profile()
    +save_profile(profile)
  }

  class GraphStore {
    +init_graph(db_path)
    +upsert_node(label, kind, properties, db_path)
    +link_nodes(source_label, relation, target_label, source_kind, target_kind, properties, db_path)
    +add_project_event(project, event_type, summary, details, db_path)
    +graph_context(project, limit, db_path)
  }

  class ProjectStore {
    +project_dir(project)
    +add_project_note(project, note_type, summary, details)
    +project_context(project, limit)
  }

  class CapabilityRegistry {
    +capability_context()
  }

  JarvisCore --> AgentRouter
  JarvisCore --> ModelClient
  JarvisCore --> MemoryManager
  JarvisCore --> CapabilityRegistry
  MemoryManager --> GraphStore
  MemoryManager --> ProjectStore
```

## Use Case Diagram

```mermaid
flowchart LR
  User[User] --> StartJarvis((Start Jarvis))
  User --> AskQuestion((Ask a question))
  User --> RequestSystemAction((Request system action))
  User --> SpeakVoice((Speak via voice))
  User --> StoreProfileMemory((Store profile memory))
  User --> IndexKnowledge((Index local knowledge))
  User --> ReviewProjectMemory((Review project memory))

  AskQuestion -.-> RouteToAgent[Route to specialist agent]
  RequestSystemAction -.-> UseCapabilityAdapters[Use capability adapters]
  StoreProfileMemory -.-> SaveProfileJson[Save profile JSON]
  IndexKnowledge -.-> RunKnowledgeIngestion[Run knowledge ingestion]
```

## Sequence Diagram

```mermaid
sequenceDiagram
  participant User
  participant CLI
  participant Core
  participant Router
  participant Model
  participant Memory
  participant Capabilities

  User->>CLI: enter query
  CLI->>Core: run respond_to_user()
  Core->>Memory: extract_fact() / load_profile()
  Core->>Router: route_query(user_input)
  Core->>Capabilities: capability_context()
  Core->>Memory: format_recent_memories()
  Core->>Memory: format_graph_memories()
  Core->>Memory: format_project_memories()
  Core->>Model: stream_model(prompt, agent, system)
  Model-->>Core: response chunks
  Core->>Memory: add_memory(question,response,agent,project)
  Core-->>User: return answer
```

## Activity Diagram

```mermaid
flowchart TD
  A[Start] --> B{Voice input?}
  B -->|Yes| C[Listen once / transcribe]
  B -->|No| D[Prompt user for text]
  C --> E{Empty input?}
  D --> E
  E -->|Yes| F[Show wake prompt / wait]
  E -->|No| G[Route query]
  G --> H[Build system prompt]
  H --> I[Gather memory and capabilities]
  I --> J[Ask model provider stream]
  J --> K[Collect response]
  K --> L[Save memory and project event]
  L --> M[Output answer]
  M --> A
```

## Deployment Diagram

```mermaid
flowchart LR
  subgraph LocalHost
    CLI[main.py]
    Core[core/jarvis.py]
    Agents[jarvis_agents/*]
    Memory[Memory files + SQLite]
    Voice[voice/stt.py / voice/tts.py]
    Knowledge[knowledge/ingest.py]
  end

  subgraph External
    ModelProviders[Groq / Google / OpenRouter / Ollama]
    FileSystem[Local filesystem]
    Browser[Optional browser automation]
    Audio[Optional audio recorder/playback]
  end

  CLI --> Core
  Core --> Agents
  Core --> Memory
  Core --> Knowledge
  Core --> Voice
  Core --> ModelProviders
  Core --> FileSystem
  Core --> Browser
  Core --> Audio
```

## Data Flow Diagrams

### Level 0

```mermaid
flowchart TD
  User --> Jarvis[Jarvis Assistant]
  Jarvis --> ModelProvider[Model Providers]
  Jarvis --> MemoryStore[Memory Storage]
  Jarvis --> Capabilities[Capabilities / Tools]
```

### Level 1

```mermaid
flowchart TD
  User --> CLI[CLI / main.py]
  CLI --> Core[core/jarvis.py]
  Core --> Router[Agent Router]
  Core --> Memory[Memory Manager]
  Core --> Model[Model Client]
  Core --> Capabilities[Capability Registry]
  Core --> Voice[Voice Adapter]
  Core --> Knowledge[Knowledge Ingestor]
  Memory --> GraphStore[Graph SQLite]
  Memory --> ProjectStore[Project JSON Memory]
```

### Level 2

```mermaid
flowchart TD
  User --> CLI
  CLI --> Core
  Core --> LocalCheck["Local response / performance queries"]
  Core --> AgentSelect["route_query()"]
  AgentSelect --> PromptBuild["build_system_prompt()"]
  Core --> MemoryFetch["format_recent_memories(), format_graph_memories(), format_project_memories()"]
  Core --> Model
  Model --> ProviderFallback["preferred_provider()/fallback"]
  Core --> AddMemory["add_memory()"]
  AddMemory --> ProjectEvent["add_project_event()"]
  AddMemory --> ProjectNote["add_project_note()"]
```

## Notes

- Mermaid diagrams are included as text blocks for documentation and can be rendered in any Mermaid-compatible Markdown viewer.
- The architecture focuses on local workflows and configurable model providers, not on a hosted SaaS backend.
- The system is intentionally modular so new agents, tools, and providers can be added without rewriting the core loop.
