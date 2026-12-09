from __future__ import annotations

import json
from pathlib import Path
from unittest.mock import patch

import pytest

from sharpy_core import Sharpy
from sharpy_core.integrations.ollama import OllamaEmbeddings


class FakeEmbeddings:
    model = "fixture-model"

    def embed(self, texts: list[str]):
        return [
            (1.0, 0.0) if "nebula" in text.casefold() or "space" in text.casefold() else (0.0, 1.0)
            for text in texts
        ]


def test_remote_ollama_requires_explicit_permission() -> None:
    with pytest.raises(ValueError, match="allow_remote=True"):
        OllamaEmbeddings(base_url="https://example.invalid")
    assert OllamaEmbeddings(base_url="https://example.invalid", allow_remote=True)


def test_ollama_embedding_request_parses_response() -> None:
    class Response:
        def __enter__(self):
            return self

        def __exit__(self, *_args):
            return False

        def read(self):
            return json.dumps({"embeddings": [[0.25, 0.75]]}).encode()

    with patch("sharpy_core.integrations.ollama.urlopen", return_value=Response()) as request:
        vectors = OllamaEmbeddings().embed(["local test"])
    assert vectors == [(0.25, 0.75)]
    assert request.call_args.kwargs["timeout"] == 30.0


def test_optional_semantic_search_finds_related_text(engine: Sharpy, tmp_path: Path) -> None:
    root = tmp_path / "docs"
    root.mkdir()
    (root / "astronomy.md").write_text("A nebula is a cloud of gas and dust in space.", encoding="utf-8")
    (root / "cooking.md").write_text("A recipe describes ingredients and cooking steps.", encoding="utf-8")
    semantic = Sharpy(tmp_path / "semantic.sqlite3", embedding_provider=FakeEmbeddings())
    semantic.index(root)

    results = semantic.search("nebula astronomy", limit=2)
    assert results[0].filename == "astronomy.md"
    assert results[0].search_method == "hybrid"


def test_failed_ollama_request_falls_back_to_fts(tmp_path: Path) -> None:
    class Broken:
        model = "broken"

        def embed(self, _texts: list[str]):
            raise RuntimeError("local service stopped")

    engine = Sharpy(tmp_path / "index.sqlite3", embedding_provider=Broken())
    root = tmp_path / "docs"
    root.mkdir()
    (root / "notes.md").write_text("copper forest notes", encoding="utf-8")
    engine.index(root)
    results = engine.search("copper forest")
    assert results[0].filename == "notes.md"
    assert results[0].search_method == "fts5"
    assert engine.last_warnings


def test_index_update_without_embeddings_removes_stale_vector(tmp_path: Path) -> None:
    root = tmp_path / "docs"
    root.mkdir()
    path = root / "notes.md"
    path.write_text("nebula notes", encoding="utf-8")
    engine = Sharpy(tmp_path / "index.sqlite3", embedding_provider=FakeEmbeddings())
    engine.index(root)
    assert engine.stats().embedded_files == 1
    path.write_text("different content and more words", encoding="utf-8")
    lexical_only = Sharpy(tmp_path / "index.sqlite3")
    lexical_only.index(root)
    assert lexical_only.stats().embedded_files == 0
