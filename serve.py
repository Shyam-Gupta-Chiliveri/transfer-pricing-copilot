"""HTML desk. The browser is a static page. This process only answers the case."""

from __future__ import annotations

import base64
import json
from functools import lru_cache
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

import pandas as pd

from tp_copilot.agents.critic_agent import critique_retrieval
from tp_copilot.agents.kg_agent import run_kg
from tp_copilot.agents.orchestrator import run_case
from tp_copilot.agents.rag_agent import answer_question
from tp_copilot.agents.screening_agent import evaluate, screen_text
from tp_copilot.eval.run_eval import run_eval
from tp_copilot.ingest.chunker import chunks_from_bytes
from tp_copilot.knowledge.graph import relation_label

ROOT = Path(__file__).resolve().parent / "web"
MAX_UPLOAD = 8_000_000
FILES = {
    "/": ("index.html", "text/html; charset=utf-8"),
    "/index.html": ("index.html", "text/html; charset=utf-8"),
    "/styles.css": ("styles.css", "text/css; charset=utf-8"),
    "/app.js": ("app.js", "application/javascript; charset=utf-8"),
}


def _plain(value):
    if isinstance(value, dict):
        return {str(key): _plain(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [_plain(item) for item in value]
    if isinstance(value, pd.DataFrame):
        return _plain(value.to_dict(orient="records"))
    if hasattr(value, "item") and callable(value.item):
        try:
            return value.item()
        except (ValueError, AttributeError):
            pass
    if isinstance(value, float):
        return float(value)
    if isinstance(value, int) and not isinstance(value, bool):
        return int(value)
    return value


@lru_cache(maxsize=8)
def case_payload(year: int) -> dict:
    case = run_case(year)
    return _plain(case)


@lru_cache(maxsize=1)
def eval_payload() -> dict:
    return _plain(run_eval())


@lru_cache(maxsize=1)
def screen_payload() -> dict:
    return _plain(evaluate())


def _uploads(files: list) -> tuple[list[dict], list[dict]]:
    chunks: list[dict] = []
    notes: list[dict] = []
    for item in files or []:
        name = str(item.get("name") or "upload")
        try:
            raw = base64.b64decode(item.get("content") or "", validate=True)
        except (ValueError, TypeError):
            notes.append({"name": name, "sections": 0, "status": "empty"})
            continue
        if len(raw) > MAX_UPLOAD:
            notes.append({"name": name, "sections": 0, "status": "big"})
            continue
        parsed = chunks_from_bytes(name, raw)
        if not parsed:
            notes.append({"name": name, "sections": 0, "status": "empty"})
            continue
        chunks.extend(parsed)
        notes.append({"name": name, "sections": len(parsed), "status": "ok"})
    return chunks, notes


def ask_payload(body: dict) -> dict:
    question = str(body.get("question") or "").strip()
    lang = body.get("lang") if body.get("lang") in ("de", "en") else "en"
    if not question:
        return {"error": "empty"}
    extra, notes = _uploads(body.get("files") or [])
    rag = answer_question(question, lang=lang, extra_chunks=extra or None)
    graph = run_kg(question)
    critic = critique_retrieval(rag["citations"], rag["hits"])
    edges = []
    for edge in (graph or {}).get("edges") or []:
        edges.append(
            {
                "src": edge["src"],
                "dst": edge["dst"],
                "label": relation_label(edge["relation"], lang),
                "note": edge["note_de"] if lang == "de" else edge["note_en"],
            }
        )
    return {
        "answer": rag["answer"],
        "citations": [
            {"source": item["source"], "paragraph": item["paragraph"], "title": item["title"]}
            for item in rag["citations"]
        ],
        "edges": edges,
        "critic": critic["notes"] if lang == "de" else critic["notes_en"],
        "uploads": notes,
    }


class DeskHandler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.0"

    def log_message(self, fmt: str, *args) -> None:
        return

    def _send(self, status: int, body: bytes, content_type: str) -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def _json(self, status: int, payload: dict) -> None:
        self._send(status, json.dumps(payload).encode("utf-8"), "application/json; charset=utf-8")

    def _read_json(self) -> dict:
        length = int(self.headers.get("Content-Length") or 0)
        if length > 12_000_000:
            raise ValueError("too large")
        raw = self.rfile.read(length) if length else b"{}"
        data = json.loads(raw.decode("utf-8"))
        if not isinstance(data, dict):
            raise ValueError("object required")
        return data

    def do_GET(self) -> None:  # noqa: N802
        path = urlparse(self.path).path
        if path in ("/health", "/_stcore/health"):
            self._send(200, b"ok", "text/plain; charset=utf-8")
            return
        if path == "/api/case":
            query = parse_qs(urlparse(self.path).query)
            try:
                year = int((query.get("year") or ["2025"])[0])
            except ValueError:
                year = 2025
            if year not in (2023, 2024, 2025):
                year = 2025
            self._json(200, case_payload(year))
            return
        if path == "/api/eval":
            self._json(200, eval_payload())
            return
        if path == "/api/screen":
            self._json(200, screen_payload())
            return
        spec = FILES.get(path)
        if spec is None:
            self._send(404, b"Not found", "text/plain; charset=utf-8")
            return
        name, content_type = spec
        self._send(200, (ROOT / name).read_bytes(), content_type)

    def do_POST(self) -> None:  # noqa: N802
        path = urlparse(self.path).path
        try:
            body = self._read_json()
        except (ValueError, json.JSONDecodeError):
            self._json(400, {"error": "bad request"})
            return
        if path == "/api/ask":
            self._json(200, ask_payload(body))
            return
        if path == "/api/classify":
            description = str(body.get("description") or "").strip()
            if not description:
                self._json(200, {"error": "empty"})
                return
            self._json(200, _plain(screen_text(description)))
            return
        self._send(404, b"Not found", "text/plain; charset=utf-8")


def main() -> None:
    server = ThreadingHTTPServer(("0.0.0.0", 8501), DeskHandler)
    server.serve_forever()


if __name__ == "__main__":
    main()
