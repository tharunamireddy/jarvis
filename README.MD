# Jarvis

Personal AI assistant with agent routing, profile memory, optional voice tools,
and fast API-backed model responses.

## Run

```powershell
venv\Scripts\python.exe main.py
```

Type `exit`, `quit`, or `bye` to stop the chat loop.

More conversational mode:

```powershell
venv\Scripts\python.exe main.py --speak
```

Voice input from an audio file:

```powershell
venv\Scripts\python.exe main.py --speak --voice-input
```

Startup helper:

```powershell
deployments\start_jarvis.ps1
```

## Environment

Jarvis loads `.env` automatically. Supported keys:

```env
GROQ_API_KEY=
GOOGLE_API_KEY=
OPENROUTER_API_KEY=
JARVIS_PROVIDER_ORDER=groq,google,openrouter,ollama
JARVIS_MAX_TOKENS=650
JARVIS_TIMEOUT=25
```

Fastest default path is Groq first, then Google, then OpenRouter, then local
Ollama. You can force one provider with `JARVIS_PROVIDER=groq`.

Optional model overrides:

```env
GROQ_MODEL=llama-3.1-8b-instant
GOOGLE_MODEL=gemini-2.0-flash
OPENROUTER_MODEL=google/gemini-2.0-flash-001
OLLAMA_MODEL=qwen3:8b
```

## Knowledge

Index local files:

```powershell
venv\Scripts\python.exe knowledge\ingest.py path\to\file-or-folder
```

PDF ingestion requires `pypdf`.

## Voice

Speech-to-text and text-to-speech are lazy-loaded so normal chat startup stays
fast. Voice mode requires the optional packages used by `voice/stt.py` and
`voice/tts.py`.

## Storage

- `memory/user_memory.json`: short chat memory.
- `memory/profile.json`: durable user profile and preferences.
- `data/jarvis_graph.db`: graph memory for relationships and project events.
- `data/projects/<project>/events.json`: project-specific loopback memory.
- `knowledge/index.json`: local knowledge index.

## Capabilities

Jarvis knows about filesystem, terminal, voice, screenshot, UI control, browser,
messaging, and deployment capabilities through `tools/capability_registry.py`.
Risky or account-affecting actions should be confirmed before execution.
