import argparse

from core.jarvis import run_jarvis


def parse_args():
    parser = argparse.ArgumentParser(description="Run Jarvis.")
    parser.add_argument("--no-stream", action="store_true", help="Print full responses after completion.")
    parser.add_argument("--speak", action="store_true", help="Generate and play spoken responses when possible.")
    parser.add_argument("--voice-input", action="store_true", help="Accept an audio file path for speech input.")
    parser.add_argument("--quiet-start", action="store_true", help="Skip Jarvis' startup greeting.")
    return parser.parse_args()


if __name__ == "__main__":
    args = parse_args()
    run_jarvis(
        stream=not args.no_stream,
        speak=args.speak,
        voice_input=args.voice_input,
        proactive=not args.quiet_start,
    )
