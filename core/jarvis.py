from jarvis_agents.orchestrator import build_system_prompt, route_query
from models.ollama_client import preferred_provider, stream_model
from memory.memory_manager import (
    add_memory,
    format_graph_memories,
    format_project_memories,
    format_recent_memories,
    initialize_memory,
)

from memory.fact_extractor import extract_fact
from memory.memory_manager import load_profile
from tools.capability_registry import capability_context
from tools.system.performance import is_performance_query, performance_summary


WAKE_PROMPT = "Jarvis is listening. Say something or type a message."


def run_jarvis(stream=True, speak=False, voice_input=False, proactive=True):
    initialize_memory()

    print("===================================")
    print("Jarvis Started")
    print("Type 'exit' to quit")
    print(f"Provider: {preferred_provider()}")
    print("===================================")
    if proactive:
        greeting = "I'm here, Tharun. What are we working on?"
        print(f"\nJarvis: {greeting}")
        _speak_if_enabled(greeting, speak)

    while True:

        if voice_input:
            user_input = _listen_once()
            print(f"\nYou: {user_input}")
        else:
            user_input = input("\nYou: ")
        
        if user_input.lower() in {"exit", "quit", "bye"}:
            print("\nJarvis: Goodbye!")
            break

        if not user_input.strip():
            if proactive:
                print(f"\n{WAKE_PROMPT}")
            continue

        response = respond_to_user(user_input, stream=stream)
        _speak_if_enabled(response, speak)


def respond_to_user(user_input, stream=True):
    extract_fact(user_input)
    profile = load_profile()
    agent = route_query(user_input)
    project = profile.get("current_project")

    local_response = _local_response(user_input)
    if local_response:
        print("\nJarvis: ", end="", flush=True)
        print(local_response)
        add_memory(
            {
                "question": user_input,
                "response": local_response,
                "agent": "system",
                "project": project,
            }
        )
        return local_response

    system_prompt = build_system_prompt(agent, profile)
    memory_context = format_recent_memories()
    graph_memory = format_graph_memories(project=project)
    project_memory = format_project_memories(project=project)
    capabilities = capability_context()

    prompt = f"""
Recent conversation:
{memory_context}

Graph and project memory:
{graph_memory}

Project file memory:
{project_memory}

Available capability context:
{capabilities}

Current user query:
{user_input}

Answer directly. Keep it concise unless the user asks for detail.
""".strip()

    try:
        print("\nJarvis: ", end="", flush=True)
        chunks = []
        for chunk in stream_model(prompt, agent=agent, system=system_prompt):
            chunks.append(chunk)
            if stream:
                print(chunk, end="", flush=True)

        response = "".join(chunks).strip()
        if not stream:
            print(response, end="", flush=True)
        print()

        add_memory(
            {
                "question": user_input,
                "response": response,
                "agent": agent,
                "project": project,
            }
        )
        return response

    except Exception as e:
        error_message = _fallback_response(user_input, e)
        print(f"\n{error_message}")
        return error_message


def _local_response(user_input):
    if is_performance_query(user_input):
        return performance_summary()

    text = user_input.strip().lower()
    if text in {"what is python", "what is python?", "explain python", "explain python?"}:
        return (
            "Python is a general-purpose programming language. People use it for automation, "
            "web apps, data work, AI tools, scripting, and quick prototypes because its syntax "
            "is readable and it has a huge library ecosystem."
        )

    return ""


def _fallback_response(user_input, error):
    text = user_input.strip().lower()

    return (
        "I could not reach any model provider right now. Groq looks forbidden, Google is out "
        "of quota, OpenRouter did not return a usable model response, and Ollama did not answer in time. "
        "I can still handle local actions like PC performance checks, but general chat needs at "
        "least one working model provider."
    )


def _listen_once():
    audio_path = input("\nAudio file path, or type message directly: ").strip()
    if audio_path and audio_path.lower().endswith((".wav", ".mp3", ".m4a", ".flac")):
        try:
            from voice.stt import transcribe_audio

            return transcribe_audio(audio_path)
        except Exception as exc:
            return input(f"\nVoice input unavailable ({exc}). Type instead: ")
    return audio_path


def _speak_if_enabled(text, enabled):
    if not enabled or not text:
        return

    try:
        from voice.tts import synthesize_speech

        path = synthesize_speech(text)
        print(f"Spoken audio saved: {path}")
        try:
            import winsound

            winsound.PlaySound(str(path), winsound.SND_FILENAME)
        except Exception:
            pass
    except Exception as exc:
        print(f"Voice output unavailable: {exc}")


if __name__ == "__main__":
    run_jarvis()
