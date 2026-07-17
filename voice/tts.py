from __future__ import annotations

from pathlib import Path


def synthesize_speech(
    text: str,
    output_path: str | Path = "output.wav",
    *,
    lang_code: str = "a",
    sample_rate: int = 24000,
) -> Path:
    """Create speech audio with Kokoro when voice mode is used."""
    try:
        from kokoro import KPipeline
        import soundfile as sf
    except ImportError as exc:
        raise RuntimeError("Install kokoro and soundfile to use text-to-speech.") from exc

    output_path = Path(output_path)
    pipeline = KPipeline(lang_code=lang_code)
    generator = pipeline(text)

    for _index, (_gs, _ps, audio) in enumerate(generator):
        sf.write(str(output_path), audio, sample_rate)
        break

    return output_path


if __name__ == "__main__":
    path = synthesize_speech("Hello Tharun, I am Jarvis.")
    print(f"Audio saved as {path}")
