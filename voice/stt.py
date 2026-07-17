from __future__ import annotations

from pathlib import Path


def transcribe_audio(
    audio_path: str | Path = "sample.wav",
    *,
    model_size: str = "base",
    device: str = "cpu",
    compute_type: str = "int8",
) -> str:
    """Transcribe an audio file with faster-whisper when voice mode is used."""
    try:
        from faster_whisper import WhisperModel
    except ImportError as exc:
        raise RuntimeError("Install faster-whisper to use speech-to-text.") from exc

    model = WhisperModel(model_size, device=device, compute_type=compute_type)
    segments, _info = model.transcribe(str(audio_path))
    return " ".join(segment.text.strip() for segment in segments).strip()


if __name__ == "__main__":
    print(transcribe_audio())
