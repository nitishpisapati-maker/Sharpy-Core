from pathlib import Path

from sharpy_core import Sharpy


def test_detects_duplicate_content_and_keeps_both_paths(engine: Sharpy, tmp_path: Path) -> None:
    root = tmp_path / "docs"
    root.mkdir()
    first = root / "a.md"
    second = root / "b.md"
    first.write_text("same exact contents", encoding="utf-8")
    second.write_text("same exact contents", encoding="utf-8")
    engine.index(root)

    groups = engine.duplicates()
    assert len(groups) == 1
    expected_paths = {str(first.resolve()), str(second.resolve())}
    if __import__("os").name == "nt":
        expected_paths = {path.lower() for path in expected_paths}
    assert set(groups[0].paths) == expected_paths
    results = engine.search("same exact contents", limit=10)
    assert {item.filename for item in results} == {"a.md", "b.md"}


def test_clear_deletes_only_index(engine: Sharpy, tmp_path: Path) -> None:
    root = tmp_path / "docs"
    root.mkdir()
    source = root / "keep.md"
    source.write_text("will remain on disk", encoding="utf-8")
    engine.index(root)
    engine.clear()

    assert source.exists()
    assert engine.stats().files == 0
    assert engine.search("remain on disk") == []


def test_duplicate_group_refreshes_after_content_changes(engine: Sharpy, tmp_path: Path) -> None:
    root = tmp_path / "docs"
    root.mkdir()
    first = root / "a.md"
    second = root / "b.md"
    first.write_text("shared text", encoding="utf-8")
    second.write_text("shared text", encoding="utf-8")
    engine.index(root)
    assert len(engine.duplicates()) == 1

    second.write_text("unique text after change", encoding="utf-8")
    engine.index(root)
    assert engine.duplicates() == []
    assert [result.filename for result in engine.search("unique text after change")] == ["b.md"]
