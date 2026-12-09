from __future__ import annotations

from pathlib import Path

import pytest

from sharpy_core.cli import main as cli_main


def test_cli_index_search_stats_clear(tmp_path: Path, capsys) -> None:
    root = tmp_path / "docs"
    root.mkdir()
    source = root / "note.md"
    source.write_text("forest retention notes", encoding="utf-8")
    db = tmp_path / "cli.sqlite3"

    assert cli_main(["index", str(root), "--db", str(db)]) == 0
    assert '"indexed": 1' in capsys.readouterr().out
    assert cli_main(["search", "forest retention", "--db", str(db)]) == 0
    assert "note.md" in capsys.readouterr().out
    assert cli_main(["search", "nothing matches", "--db", str(db)]) == 0
    assert "No matching files found" in capsys.readouterr().out
    assert cli_main(["stats", "--db", str(db)]) == 0
    assert '"files": 1' in capsys.readouterr().out
    assert cli_main(["clear", "--db", str(db), "--yes"]) == 0
    assert source.exists()


def test_cli_clear_prompt_can_cancel(tmp_path: Path, monkeypatch, capsys) -> None:
    monkeypatch.setattr("builtins.input", lambda _prompt: "no")
    assert cli_main(["clear", "--db", str(tmp_path / "db.sqlite3")]) == 0
    assert "Cancelled" in capsys.readouterr().out


def test_fastapi_adapter_auth_and_clear_guard(tmp_path: Path) -> None:
    pytest.importorskip("fastapi")
    pytest.importorskip("httpx2")
    from fastapi.testclient import TestClient

    from sharpy_core import Sharpy
    from sharpy_core.integrations.fastapi import create_app

    engine = Sharpy(tmp_path / "api.sqlite3")
    root = tmp_path / "docs"
    root.mkdir()
    (root / "note.md").write_text("cobalt notebook", encoding="utf-8")
    engine.index(root)
    client = TestClient(create_app(engine, api_key="test-key"))

    assert client.get("/health").status_code == 200
    assert client.get("/stats").status_code == 401
    assert client.get("/stats", headers={"X-Sharpy-Key": "test-key"}).json()["files"] == 1
    results = client.post("/search", headers={"X-Sharpy-Key": "test-key"}, json={"query": "cobalt notebook"})
    assert results.status_code == 200
    assert results.json()["results"][0]["filename"] == "note.md"
    assert client.post("/clear", headers={"X-Sharpy-Key": "test-key"}).status_code == 403


def test_fastapi_index_errors_and_opt_in_clear(tmp_path: Path) -> None:
    pytest.importorskip("fastapi")
    pytest.importorskip("httpx2")
    from fastapi.testclient import TestClient

    from sharpy_core import Sharpy
    from sharpy_core.integrations.fastapi import create_app

    engine = Sharpy(tmp_path / "api.sqlite3")
    client = TestClient(create_app(engine, api_key="key", allow_clear=True))
    assert client.post("/index", headers={"X-Sharpy-Key": "bad"}, json={"path": "missing"}).status_code == 401
    missing = client.post("/index", headers={"X-Sharpy-Key": "key"}, json={"path": str(tmp_path / "missing")})
    assert missing.status_code == 400

    root = tmp_path / "docs"
    root.mkdir()
    (root / "note.md").write_text("api indexing works", encoding="utf-8")
    indexed = client.post("/index", headers={"X-Sharpy-Key": "key"}, json={"path": str(root)})
    assert indexed.status_code == 200
    assert indexed.json()["indexed"] == 1
    cleared = client.post("/clear", headers={"X-Sharpy-Key": "key"})
    assert cleared.status_code == 200
    assert cleared.json() == {"cleared": True}


def test_browser_search_example_serves_synthetic_results() -> None:
    pytest.importorskip("fastapi")
    pytest.importorskip("httpx2")
    from fastapi.testclient import TestClient

    from examples.browser_search.app import app, engine

    client = TestClient(app)
    assert client.get("/").status_code == 200
    response = client.post("/search", json={"query": "local first file search"})
    assert response.status_code == 200
    assert response.json()["results"]
    assert engine.stats().files >= 2
