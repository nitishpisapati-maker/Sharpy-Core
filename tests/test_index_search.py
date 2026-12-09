from __future__ import annotations

import os
from datetime import datetime, timezone
from pathlib import Path

from sharpy_core import Sharpy


def test_recursive_index_search_and_incremental_scan(engine: Sharpy, tmp_path: Path) -> None:
    root = tmp_path / "docs"
    nested = root / "class"
    nested.mkdir(parents=True)
    target = nested / "physics.md"
    target.write_text("Wave functions describe quantum probability density.", encoding="utf-8")

    first = engine.index(root)
    assert first.indexed == 1
    assert first.unchanged == 0
    result = engine.search("quantum probability", limit=3)
    assert result[0].filename == "physics.md"
    assert result[0].score == 1.0
    assert "probability" in result[0].snippet
    assert result[0].search_method == "fts5"

    second = engine.index(root)
    assert second.indexed == 0
    assert second.unchanged == 1

    target.write_text("Class notes explain cellular respiration and ATP.", encoding="utf-8")
    third = engine.index(root)
    assert third.indexed == 1
    assert engine.search("quantum probability") == []
    assert engine.search("cellular respiration")[0].filename == "physics.md"


def test_directory_exclusions_hidden_and_glob(engine: Sharpy, tmp_path: Path) -> None:
    root = tmp_path / "docs"
    (root / "node_modules").mkdir(parents=True)
    (root / ".private").mkdir()
    root.mkdir(exist_ok=True)
    (root / "kept.md").write_text("amber river notebook", encoding="utf-8")
    (root / "skip.tmp").write_text("amber river private", encoding="utf-8")
    (root / "node_modules" / "package.md").write_text("amber river vendor", encoding="utf-8")
    (root / ".private" / "hidden.md").write_text("amber river hidden", encoding="utf-8")

    report = engine.index(root, exclude_patterns=["*.tmp"])
    assert report.indexed == 1
    assert report.skipped == 1
    assert [item.filename for item in engine.search("amber river")] == ["kept.md"]

    include_hidden = engine.index(root, include_hidden=True, exclude_patterns=["*.tmp"])
    assert include_hidden.indexed == 1
    assert {item.filename for item in engine.search("amber river")} == {"kept.md", "hidden.md"}


def test_query_falls_back_from_all_terms_to_any_term(engine: Sharpy, tmp_path: Path) -> None:
    root = tmp_path / "docs"
    root.mkdir()
    (root / "exact.md").write_text("alpha beta evidence", encoding="utf-8")
    (root / "partial.md").write_text("alpha evidence", encoding="utf-8")
    engine.index(root)

    results = engine.search("alpha beta gamma")
    assert [item.filename for item in results] == ["exact.md", "partial.md"]


def test_filters_by_folder_extension_and_dates(engine: Sharpy, tmp_path: Path) -> None:
    root = tmp_path / "docs"
    nested = root / "recent"
    nested.mkdir(parents=True)
    old = root / "old.txt"
    new = nested / "new.md"
    old.write_text("copper telescope records", encoding="utf-8")
    new.write_text("copper telescope records", encoding="utf-8")
    old_time = 1_650_000_000
    new_time = 1_750_000_000
    os.utime(old, (old_time, old_time))
    os.utime(new, (new_time, new_time))
    engine.index(root)

    assert [r.filename for r in engine.search("copper telescope", extensions=["md"])] == ["new.md"]
    assert [r.filename for r in engine.search("copper telescope", folder=nested)] == ["new.md"]
    after = datetime.fromtimestamp(1_700_000_000, tz=timezone.utc)
    assert [r.filename for r in engine.search("copper telescope", modified_after=after)] == ["new.md"]


def test_non_recursive_index_and_unsupported_files(engine: Sharpy, tmp_path: Path) -> None:
    root = tmp_path / "docs"
    (root / "child").mkdir(parents=True)
    (root / "one.md").write_text("frontlayer material", encoding="utf-8")
    (root / "child" / "two.md").write_text("subfolderunique essence", encoding="utf-8")
    (root / "image.bin").write_bytes(b"not parsed")

    report = engine.index(root, recursive=False)
    assert report.indexed == 1
    assert report.skipped == 1
    assert [r.filename for r in engine.search("frontlayer material")] == ["one.md"]
    assert engine.search("subfolderunique essence") == []


def test_prunes_deleted_files_but_only_when_last_root_is_removed(engine: Sharpy, tmp_path: Path) -> None:
    parent = tmp_path / "parent"
    child = parent / "child"
    child.mkdir(parents=True)
    shared = child / "shared.md"
    shared.write_text("violet forest report", encoding="utf-8")
    engine.index(parent)
    engine.index(child)
    assert engine.stats().files == 1

    shared.unlink()
    report = engine.index(child)
    assert report.removed == 1
    assert engine.stats().files == 0
    assert engine.search("violet forest") == []


def test_changed_file_that_cannot_be_parsed_does_not_leave_stale_text(tmp_path: Path) -> None:
    from sharpy_core.models import ParseResult
    from sharpy_core.parsers import ParserRegistry

    class Flaky:
        fail = False

        def parse(self, path: Path, *, ocr: bool = False) -> ParseResult:
            if self.fail:
                raise ValueError("synthetic parser failure")
            return ParseResult(path.read_text(encoding="utf-8"))

    registry = ParserRegistry()
    parser = Flaky()
    registry.register((".txt",), parser)
    engine = Sharpy(tmp_path / "index.sqlite3", parsers=registry)
    root = tmp_path / "docs"
    root.mkdir()
    path = root / "record.txt"
    path.write_text("old searchable text", encoding="utf-8")
    engine.index(root)
    path.write_text("new searchable text that is longer", encoding="utf-8")
    parser.fail = True

    report = engine.index(root)
    assert report.errors
    assert engine.search("old searchable") == []


def test_missing_folder_is_an_error(engine: Sharpy, tmp_path: Path) -> None:
    try:
        engine.index(tmp_path / "absent")
    except FileNotFoundError:
        pass
    else:
        raise AssertionError("expected missing folder to fail")


def test_empty_query_limit_and_modified_before(engine: Sharpy, tmp_path: Path) -> None:
    root = tmp_path / "docs"
    root.mkdir()
    old = root / "old.md"
    old.write_text("silver meadow entry", encoding="utf-8")
    os.utime(old, (1_650_000_000, 1_650_000_000))
    engine.index(root)

    assert engine.search("   ") == []
    try:
        engine.search("silver", limit=0)
    except ValueError as exc:
        assert "limit must be between" in str(exc)
    else:
        raise AssertionError("expected invalid result limit to fail")
    before = datetime.fromtimestamp(1_700_000_000, tz=timezone.utc)
    assert [result.filename for result in engine.search("silver meadow", modified_before=before)] == [
        "old.md"
    ]
