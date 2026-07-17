from __future__ import annotations

import json
import os
import re
import urllib.error
import urllib.request
from functools import lru_cache
from pathlib import Path
from typing import Iterable

ROOT_DIR = Path(__file__).resolve().parents[1]
ENV_FILE = ROOT_DIR / ".env"
MODELS_CONFIG_FILE = ROOT_DIR / "configs" / "models.json"

DEFAULT_PROVIDER_ORDER = ("openrouter", "groq", "google", "ollama")
DEFAULT_TIMEOUT = 120000
DEFAULT_MAX_TOKENS = 650
DEFAULT_TEMPERATURE = 0.35
OPENROUTER_FALLBACK_MODELS = (
    "openai/gpt-5-mini",
    "openai/gpt-4.1-mini",
    "openai/gpt-4o-mini",
    "google/gemini-2.5-flash",
    "google/gemini-2.0-flash",
    "meta-llama/llama-3.1-8b-instruct:free",
)


def load_environment(env_file: Path = ENV_FILE) -> None:
    """Load simple KEY=VALUE pairs without requiring python-dotenv."""
    if not env_file.exists():
        return

    for raw_line in env_file.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue

        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")

        if key and key not in os.environ:
            os.environ[key] = value


def preferred_provider() -> str:
    return _provider_candidates()[0]


def ask_model(
    prompt: str,
    model: str | None = None,
    *,
    agent: str = "general",
    system: str | None = None,
    provider: str | None = None,
    max_tokens: int | None = None,
    temperature: float | None = None,
    timeout: int | None = None,
) -> str:
    """Ask the fastest configured model provider, falling back when needed."""
    load_environment()

    errors: list[str] = []
    for candidate in _provider_candidates(provider):
        try:
            return _ask_provider(
                candidate,
                prompt,
                model=model,
                agent=agent,
                system=system,
                max_tokens=max_tokens,
                temperature=temperature,
                timeout=timeout,
            )
        except Exception as exc:
            errors.append(f"{candidate}: {exc}")

    raise RuntimeError("No model provider responded. " + " | ".join(errors))


def stream_model(
    prompt: str,
    model: str | None = None,
    *,
    agent: str = "general",
    system: str | None = None,
    provider: str | None = None,
    max_tokens: int | None = None,
    temperature: float | None = None,
    timeout: int | None = None,
) -> Iterable[str]:
    """Yield response chunks when the provider supports streaming."""
    load_environment()

    candidates = _provider_candidates(provider)
    if not candidates:
        yield ask_model(
            prompt,
            model=model,
            agent=agent,
            system=system,
            provider=provider,
            max_tokens=max_tokens,
            temperature=temperature,
            timeout=timeout,
        )
        return

    first_provider = candidates[0]
    errors: list[str] = []
    yielded = False
    try:
        for chunk in _stream_provider(
            first_provider,
            prompt,
            model=model,
            agent=agent,
            system=system,
            max_tokens=max_tokens,
            temperature=temperature,
            timeout=timeout,
        ):
            yielded = True
            yield chunk

        if yielded:
            return
    except Exception as exc:
        if yielded:
            raise
        errors.append(f"{first_provider}: {exc}")

    for candidate in candidates[1:]:
        try:
            yield _ask_provider(
                candidate,
                prompt,
                model=model,
                agent=agent,
                system=system,
                max_tokens=max_tokens,
                temperature=temperature,
                timeout=timeout,
            )
            return
        except Exception as exc:
            errors.append(f"{candidate}: {exc}")

    raise RuntimeError("No model provider responded. " + " | ".join(errors))


def _provider_candidates(provider: str | None = None) -> list[str]:
    load_environment()

    forced = provider or os.getenv("JARVIS_PROVIDER")
    if forced:
        return [forced.strip().lower()]

    configured_order = os.getenv("JARVIS_PROVIDER_ORDER")
    if configured_order:
        order = tuple(item.strip().lower() for item in configured_order.split(",") if item.strip())
    else:
        order = tuple(_models_config().get("provider_order", DEFAULT_PROVIDER_ORDER))

    candidates = [name for name in order if _provider_available(name)]
    return candidates or ["ollama"]


def _provider_available(provider: str) -> bool:
    if provider == "groq":
        return bool(os.getenv("GROQ_API_KEY"))
    if provider == "google":
        return bool(os.getenv("GOOGLE_API_KEY"))
    if provider == "openrouter":
        return bool(os.getenv("OPENROUTER_API_KEY"))
    if provider == "ollama":
        return True
    return False


def _ask_provider(
    provider: str,
    prompt: str,
    *,
    model: str | None,
    agent: str,
    system: str | None,
    max_tokens: int | None,
    temperature: float | None,
    timeout: int | None,
) -> str:
    if provider == "groq":
        return _ask_openai_compatible(
            "https://api.groq.com/openai/v1/chat/completions",
            os.environ["GROQ_API_KEY"],
            model or _model_name("groq", agent, "llama-3.1-8b-instant"),
            prompt,
            system,
            max_tokens,
            temperature,
            timeout,
            provider_name="groq",
        )

    if provider == "openrouter":
        return _ask_openrouter(
            model or _model_name("openrouter", agent, "openai/gpt-5-mini"),
            prompt,
            system,
            max_tokens,
            temperature,
            timeout,
        )

    if provider == "google":
        return _ask_google(
            model or _model_name("google", agent, "gemini-2.0-flash"),
            prompt,
            system,
            max_tokens,
            temperature,
            timeout,
        )

    if provider == "ollama":
        return _ask_ollama(
            model or _model_name("ollama", agent, "qwen3:8b"),
            prompt,
            system,
            max_tokens,
            temperature,
            timeout,
        )

    raise ValueError(f"Unknown provider: {provider}")


def _stream_provider(
    provider: str,
    prompt: str,
    *,
    model: str | None,
    agent: str,
    system: str | None,
    max_tokens: int | None,
    temperature: float | None,
    timeout: int | None,
) -> Iterable[str]:
    if provider == "groq":
        yield from _stream_openai_compatible(
            "https://api.groq.com/openai/v1/chat/completions",
            os.environ["GROQ_API_KEY"],
            model or _model_name("groq", agent, "llama-3.1-8b-instant"),
            prompt,
            system,
            max_tokens,
            temperature,
            timeout,
            provider_name="groq",
        )
        return

    if provider == "openrouter":
        yield from _stream_openrouter(
            model or _model_name("openrouter", agent, "openai/gpt-5-mini"),
            prompt,
            system,
            max_tokens,
            temperature,
            timeout,
        )
        return

    if provider == "ollama":
        yield from _stream_ollama(
            model or _model_name("ollama", agent, "qwen3:8b"),
            prompt,
            system,
            max_tokens,
            temperature,
            timeout,
        )
        return

    yield _ask_provider(
        provider,
        prompt,
        model=model,
        agent=agent,
        system=system,
        max_tokens=max_tokens,
        temperature=temperature,
        timeout=timeout,
    )


def _model_name(provider: str, agent: str, default: str) -> str:
    provider_key = provider.upper()
    agent_key = agent.upper()

    return (
        os.getenv(f"{provider_key}_{agent_key}_MODEL")
        or os.getenv(f"{provider_key}_MODEL")
        or os.getenv(f"JARVIS_{agent_key}_MODEL")
        or _configured_model(provider, agent)
        or default
    )


@lru_cache(maxsize=1)
def _models_config() -> dict:
    if not MODELS_CONFIG_FILE.exists():
        return {}

    try:
        return json.loads(MODELS_CONFIG_FILE.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return {}


def _configured_model(provider: str, agent: str) -> str:
    provider_config = _models_config().get(provider, {})
    if not isinstance(provider_config, dict):
        return ""

    agent_key = f"{agent}_model"
    return provider_config.get(agent_key) or provider_config.get("main_model", "")


def _messages(prompt: str, system: str | None) -> list[dict[str, str]]:
    messages: list[dict[str, str]] = []
    if system:
        messages.append({"role": "system", "content": system})
    messages.append({"role": "user", "content": prompt})
    return messages


def _ask_openai_compatible(
    url: str,
    api_key: str,
    model: str,
    prompt: str,
    system: str | None,
    max_tokens: int | None,
    temperature: float | None,
    timeout: int | None,
    *,
    provider_name: str,
) -> str:
    payload = {
        "model": model,
        "messages": _messages(prompt, system),
        "temperature": _temperature(temperature),
        "max_tokens": _max_tokens(max_tokens),
        "stream": False,
    }
    data = _post_json(
        url,
        payload,
        _headers(api_key, provider_name),
        _timeout(timeout),
    )
    content = data["choices"][0]["message"]["content"]
    return _clean_response(content)


def _ask_openrouter(
    model: str,
    prompt: str,
    system: str | None,
    max_tokens: int | None,
    temperature: float | None,
    timeout: int | None,
) -> str:
    errors: list[str] = []
    for candidate in _openrouter_model_candidates(model):
        try:
            return _ask_openai_compatible(
                "https://openrouter.ai/api/v1/chat/completions",
                os.environ["OPENROUTER_API_KEY"],
                candidate,
                prompt,
                system,
                max_tokens,
                temperature,
                timeout,
                provider_name="openrouter",
            )
        except Exception as exc:
            errors.append(f"{candidate}: {_short_error(exc)}")

    raise RuntimeError("OpenRouter failed for all configured models. " + " | ".join(errors))


def _stream_openai_compatible(
    url: str,
    api_key: str,
    model: str,
    prompt: str,
    system: str | None,
    max_tokens: int | None,
    temperature: float | None,
    timeout: int | None,
    *,
    provider_name: str,
) -> Iterable[str]:
    payload = {
        "model": model,
        "messages": _messages(prompt, system),
        "temperature": _temperature(temperature),
        "max_tokens": _max_tokens(max_tokens),
        "stream": True,
    }

    request = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers=_headers(api_key, provider_name),
        method="POST",
    )

    with urllib.request.urlopen(request, timeout=_timeout(timeout)) as response:
        for raw_line in response:
            line = raw_line.decode("utf-8", errors="replace").strip()
            if not line.startswith("data:"):
                continue

            event_data = line.removeprefix("data:").strip()
            if event_data == "[DONE]":
                break

            event = json.loads(event_data)
            delta = event["choices"][0].get("delta", {})
            chunk = delta.get("content")
            if chunk:
                yield chunk


def _stream_openrouter(
    model: str,
    prompt: str,
    system: str | None,
    max_tokens: int | None,
    temperature: float | None,
    timeout: int | None,
) -> Iterable[str]:
    errors: list[str] = []
    for candidate in _openrouter_model_candidates(model):
        yielded = False
        try:
            for chunk in _stream_openai_compatible(
                "https://openrouter.ai/api/v1/chat/completions",
                os.environ["OPENROUTER_API_KEY"],
                candidate,
                prompt,
                system,
                max_tokens,
                temperature,
                timeout,
                provider_name="openrouter",
            ):
                yielded = True
                yield chunk
            return
        except Exception as exc:
            if yielded:
                raise
            errors.append(f"{candidate}: {_short_error(exc)}")

    raise RuntimeError("OpenRouter failed for all configured models. " + " | ".join(errors))


def _openrouter_model_candidates(configured_model: str) -> list[str]:
    raw_extra = os.getenv("OPENROUTER_FALLBACK_MODELS", "")
    extra = [item.strip() for item in raw_extra.split(",") if item.strip()]
    configured = [configured_model] if configured_model else []

    available = _openrouter_available_models()
    if available:
        preferred = [model for model in OPENROUTER_FALLBACK_MODELS if model in available]
        free = [model for model in available if model.endswith(":free")]
        candidates = configured + extra + preferred + free[:3]
    else:
        candidates = configured + extra + list(OPENROUTER_FALLBACK_MODELS)

    seen = set()
    unique = []
    for candidate in candidates:
        if candidate and candidate not in seen:
            unique.append(candidate)
            seen.add(candidate)
    return unique


@lru_cache(maxsize=1)
def _openrouter_available_models() -> set[str]:
    try:
        request = urllib.request.Request(
            "https://openrouter.ai/api/v1/models",
            headers={"Content-Type": "application/json"},
            method="GET",
        )
        with urllib.request.urlopen(request, timeout=6) as response:
            data = json.loads(response.read().decode("utf-8"))
    except Exception:
        return set()

    return {
        item.get("id", "")
        for item in data.get("data", [])
        if isinstance(item, dict) and item.get("id")
    }


def _ask_google(
    model: str,
    prompt: str,
    system: str | None,
    max_tokens: int | None,
    temperature: float | None,
    timeout: int | None,
) -> str:
    api_key = os.environ["GOOGLE_API_KEY"]
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key}"
    payload: dict[str, object] = {
        "contents": [{"role": "user", "parts": [{"text": prompt}]}],
        "generationConfig": {
            "temperature": _temperature(temperature),
            "maxOutputTokens": _max_tokens(max_tokens),
        },
    }
    if system:
        payload["systemInstruction"] = {"parts": [{"text": system}]}

    data = _post_json(
        url,
        payload,
        {"Content-Type": "application/json"},
        _timeout(timeout),
    )
    parts = data["candidates"][0]["content"].get("parts", [])
    content = "".join(part.get("text", "") for part in parts)
    return _clean_response(content)


def _ask_ollama(
    model: str,
    prompt: str,
    system: str | None,
    max_tokens: int | None,
    temperature: float | None,
    timeout: int | None,
) -> str:
    payload = {
        "model": model,
        "messages": _messages(prompt, system),
        "stream": False,
        "options": {
            "temperature": _temperature(temperature),
            "num_predict": _max_tokens(max_tokens),
        },
    }
    data = _post_json(
        os.getenv("OLLAMA_CHAT_URL", "http://127.0.0.1:11434/api/chat"),
        payload,
        {"Content-Type": "application/json"},
        _timeout(timeout),
    )
    return _clean_response(data["message"]["content"])


def _stream_ollama(
    model: str,
    prompt: str,
    system: str | None,
    max_tokens: int | None,
    temperature: float | None,
    timeout: int | None,
) -> Iterable[str]:
    payload = {
        "model": model,
        "messages": _messages(prompt, system),
        "stream": True,
        "options": {
            "temperature": _temperature(temperature),
            "num_predict": _max_tokens(max_tokens),
        },
    }
    request = urllib.request.Request(
        os.getenv("OLLAMA_CHAT_URL", "http://127.0.0.1:11434/api/chat"),
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )

    with urllib.request.urlopen(request, timeout=_timeout(timeout)) as response:
        for raw_line in response:
            if not raw_line.strip():
                continue

            event = json.loads(raw_line.decode("utf-8", errors="replace"))
            chunk = event.get("message", {}).get("content")
            if chunk:
                yield chunk
            if event.get("done"):
                break


def _post_json(
    url: str,
    payload: dict[str, object],
    headers: dict[str, str],
    timeout: int,
) -> dict[str, object]:
    request = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers=headers,
        method="POST",
    )

    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            body = response.read().decode("utf-8")
            return json.loads(body)
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")[:500]
        raise RuntimeError(f"HTTP {exc.code}: {detail}") from exc


def _headers(api_key: str, provider_name: str) -> dict[str, str]:
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }
    if provider_name == "openrouter":
        headers["HTTP-Referer"] = os.getenv("OPENROUTER_SITE_URL", "http://localhost")
        headers["X-Title"] = os.getenv("OPENROUTER_APP_NAME", "Jarvis")
    return headers


def _clean_response(content: str) -> str:
    content = re.sub(r"<think>.*?</think>", "", content, flags=re.DOTALL | re.IGNORECASE)
    return content.strip()


def _short_error(error: Exception) -> str:
    message = str(error).replace("\n", " ").strip()
    message = re.sub(r"\s+", " ", message)
    return message[:220]


def _max_tokens(value: int | None) -> int:
    if value is not None:
        return value
    return int(os.getenv("JARVIS_MAX_TOKENS", DEFAULT_MAX_TOKENS))


def _temperature(value: float | None) -> float:
    if value is not None:
        return value
    return float(os.getenv("JARVIS_TEMPERATURE", DEFAULT_TEMPERATURE))


def _timeout(value: int | None) -> int:
    if value is not None:
        return value
    return int(os.getenv("JARVIS_TIMEOUT", DEFAULT_TIMEOUT))
