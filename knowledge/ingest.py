from __future__ import annotations

import hashlib
import json
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[1]
INDEX_FILE = ROOT_DIR / "knowledge" / "index.json"
SUPPORTED_TEXT_SUFFIXES = {".txt", ".md", ".py", ".json", ".csv", ".sql"}


def ingest_path(path: str | Path, *, index_file: str | Path = INDEX_FILE) -> dict:
    """Ingest a file or directory into a lightweight local knowledge index."""
    path = Path(path)
    documents = []

    if path.is_dir():
        files = [file for file in path.rglob("*") if file.is_file()]
    else:
        files = [path]

    for file in files:
        text = _read_supported_file(file)
        if not text:
            continue

        documents.append(
            {
                "id": _document_id(file, text),
                "path": str(file),
                "title": file.name,
                "text": text,
            }
        )

    index_file = Path(index_file)
    index_file.parent.mkdir(parents=True, exist_ok=True)
    index_file.write_text(json.dumps(documents, indent=2), encoding="utf-8")
    return {"indexed": len(documents), "index_file": str(index_file)}


def search_knowledge(query: str, *, index_file: str | Path = INDEX_FILE, limit: int = 5) -> list[dict]:
    """Simple keyword search over the local knowledge index."""
    index_file = Path(index_file)
    if not index_file.exists():
        return []

    documents = json.loads(index_file.read_text(encoding="utf-8"))
    terms = [term.lower() for term in query.split() if len(term) > 2]
    scored = []

    for document in documents:
        text = document["text"].lower()
        score = sum(text.count(term) for term in terms)
        if score:
            preview = _preview(document["text"], terms)
            scored.append({**document, "score": score, "preview": preview})

    return sorted(scored, key=lambda item: item["score"], reverse=True)[:limit]


def _read_supported_file(path: Path) -> str:
    if not path.exists() or not path.is_file():
        return ""

    if path.suffix.lower() == ".pdf":
        return _read_pdf(path)

    if path.suffix.lower() in SUPPORTED_TEXT_SUFFIXES:
        return path.read_text(encoding="utf-8", errors="ignore").strip()

    return ""


def _read_pdf(path: Path) -> str:
    try:
        from pypdf import PdfReader
    except ImportError as exc:
        raise RuntimeError("Install pypdf to ingest PDF files.") from exc

    reader = PdfReader(str(path))
    pages = [page.extract_text() or "" for page in reader.pages]
    return "\n".join(pages).strip()


def _document_id(path: Path, text: str) -> str:
    digest = hashlib.sha256(f"{path}:{text[:1000]}".encode("utf-8")).hexdigest()
    return digest[:16]


def _preview(text: str, terms: list[str], size: int = 320) -> str:
    lowered = text.lower()
    positions = [lowered.find(term) for term in terms if lowered.find(term) >= 0]
    start = max(min(positions) - 80, 0) if positions else 0
    return text[start : start + size].replace("\n", " ").strip()


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Ingest files into Jarvis knowledge.")
    parser.add_argument("path", help="File or directory to ingest")
    args = parser.parse_args()

    result = ingest_path(args.path)
    print(f"Indexed {result['indexed']} document(s) into {result['index_file']}")
