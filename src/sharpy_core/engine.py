"""Public ``Sharpy`` indexing and search API."""

from __future__ import annotations

import hashlib
import math
import os
import re
from collections.abc import Sequence
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Protocol

from sharpy_core.database import SQLiteStore
from sharpy_core.models import IndexErrorItem, IndexReport, IndexStats, SearchResult
from sharpy_core.parsers import ParserRegistry, default_registry


class EmbeddingProvider(Protocol):
    model: str

    def embed(self, texts: Sequence[str]) -> Sequence[Sequence[float]]: ...


DEFAULT_EXCLUDED_DIRS = frozenset(
    {".git", ".hg", ".svn", ".venv", "venv", "node_modules", "__pycache__", ".tox", "dist", "build"}
)
STOP_WORDS = frozenset(
    {
        "a",
        "an",
        "and",
        "are",
        "as",
        "at",
        "be",
        "by",
        "for",
        "from",
        "in",
        "is",
        "it",
        "of",
        "on",
        "or",
        "the",
        "to",
        "with",
        "where",
        "which",
        "find",
        "file",
        "document",
    }
)


def default_database_path() -> Path:
    if os.name == "nt":
        base = Path(os.environ.get("LOCALAPPDATA", Path.home() / "AppData" / "Local"))
    else:
        base = Path(os.environ.get("XDG_DATA_HOME", Path.home() / ".local" / "share"))
    return base / "sharpy-core" / "index.sqlite3"


def normalize_path(path: str | Path) -> str:
    return os.path.normcase(os.path.abspath(os.path.expanduser(os.fspath(path))))


def _tokens(query: str) -> tuple[str, ...]:
    all_tokens = re.findall(r"[\w'-]+", query.casefold(), flags=re.UNICODE)
    useful = tuple(dict.fromkeys(token for token in all_tokens if token not in STOP_WORDS and len(token) > 1))
    return useful or tuple(dict.fromkeys(token for token in all_tokens if len(token) > 1))


def _fts_query(tokens: tuple[str, ...], *, operator: str) -> str:
    safe = [f'"{token.replace(chr(34), chr(34) * 2)}"' for token in tokens]
    return f" {operator} ".join(safe)


def _timestamp_ns(value: datetime | None) -> int | None:
    if value is None:
        return None
    if value.tzinfo is None:
        value = value.replace(tzinfo=timezone.utc)
    return int(value.timestamp() * 1_000_000_000)


def _cosine(left: Sequence[float], right: Sequence[float]) -> float:
    if not left or len(left) != len(right):
        return 0.0
    dot = math.fsum(a * b for a, b in zip(left, right, strict=False))
    left_norm = math.sqrt(math.fsum(a * a for a in left))
    right_norm = math.sqrt(math.fsum(b * b for b in right))
    if not left_norm or not right_norm:
        return 0.0
    return dot / (left_norm * right_norm)


def _plain_snippet(text: str, tokens: tuple[str, ...], width: int = 240) -> str:
    normalized = " ".join(text.split())
    if len(normalized) <= width:
        return normalized
    lower = normalized.casefold()
    positions = [lower.find(token.casefold()) for token in tokens]
    positions = [position for position in positions if position >= 0]
    start = max(0, (min(positions) - width // 4) if positions else 0)
    prefix = "… " if start else ""
    end = min(len(normalized), start + width)
    suffix = " …" if end < len(normalized) else ""
    return prefix + normalized[start:end] + suffix


class Sharpy:
    """Index chosen local folders and search their extracted text.

    The default mode uses SQLite FTS5 and has no third-party runtime
    dependencies. Ollama embeddings are opt-in and always use a local endpoint
    unless a caller explicitly enables a remote host.
    """

    def __init__(
        self,
        database_path: str | Path | None = None,
        *,
        parsers: ParserRegistry | None = None,
        embedding_provider: EmbeddingProvider | None = None,
        excluded_dirs: Sequence[str] = tuple(DEFAULT_EXCLUDED_DIRS),
        exclude_patterns: Sequence[str] = (),
        max_file_bytes: int = 32 * 1024 * 1024,
        embedding_text_limit: int = 12_000,
    ) -> None:
        self.database_path = str(database_path or default_database_path())
        self.store = SQLiteStore(self.database_path)
        self.parsers = parsers or default_registry()
        self.embedding_provider = embedding_provider
        self.excluded_dirs = frozenset(name.casefold() for name in excluded_dirs)
        self.exclude_patterns = tuple(exclude_patterns)
        self.max_file_bytes = max_file_bytes
        self.embedding_text_limit = embedding_text_limit
        self.last_warnings: tuple[str, ...] = ()

    def index(
        self,
        directory: str | Path,
        *,
        recursive: bool = True,
        include_hidden: bool = False,
        exclude_patterns: Sequence[str] = (),
        ocr: bool = False,
    ) -> IndexReport:
        root_path = Path(directory).expanduser().resolve(strict=True)
        if not root_path.is_dir():
            raise NotADirectoryError(f"Index expects a directory: {root_path}")
        root = normalize_path(root_path)
        self.store.add_root(root)
        report = IndexReport(root=root)
        seen: set[str] = set()
        patterns = (*self.exclude_patterns, *exclude_patterns)
        for path in self._walk(
            root_path, recursive=recursive, include_hidden=include_hidden, patterns=patterns
        ):
            report.discovered += 1
            if self._excluded(path, root_path, include_hidden=include_hidden, patterns=patterns):
                report.skipped += 1
                continue
            if not self.parsers.supports(path):
                report.skipped += 1
                continue
            normalized = normalize_path(path)
            existing = self.store.get_file(normalized)
            stat = None
            try:
                stat = path.stat()
                if stat.st_size > self.max_file_bytes:
                    report.skipped += 1
                    continue
                if (
                    existing
                    and existing["status"] == "indexed"
                    and existing["size_bytes"] == stat.st_size
                    and existing["mtime_ns"] == stat.st_mtime_ns
                ):
                    self.store.associate(root, normalized)
                    seen.add(normalized)
                    report.unchanged += 1
                    continue

                content_hash = self._sha256(path)
                parsed = self.parsers.parse(path, ocr=ocr)
                content = self._clean_text(parsed.text)
                after = path.stat()
                if after.st_size != stat.st_size or after.st_mtime_ns != stat.st_mtime_ns:
                    report.errors.append(
                        IndexErrorItem(
                            normalized, "read", "File changed while it was being read; retry indexing it."
                        )
                    )
                    self.store.invalidate(normalized)
                    continue
                self.store.upsert_file(
                    path=normalized,
                    filename=path.name,
                    extension=path.suffix.lower(),
                    size_bytes=stat.st_size,
                    mtime_ns=stat.st_mtime_ns,
                    modified_ns=stat.st_mtime_ns,
                    sha256=content_hash,
                    content=content,
                    indexed_at=datetime.now(timezone.utc).isoformat(),
                )
                self.store.associate(root, normalized)
                seen.add(normalized)
                report.indexed += 1
                if self.embedding_provider and content:
                    try:
                        vector = self.embedding_provider.embed([content[: self.embedding_text_limit]])[0]
                        self.store.set_embedding(normalized, self.embedding_provider.model, vector)
                    except Exception as exc:  # keep lexical indexing usable when local AI is down
                        message = f"Embedding unavailable; indexed with FTS5 only: {exc}"
                        report.warnings.append(IndexErrorItem(normalized, "embedding", message))
            except Exception as exc:
                if (
                    existing
                    and stat
                    and (existing["size_bytes"] != stat.st_size or existing["mtime_ns"] != stat.st_mtime_ns)
                ):
                    self.store.invalidate(normalized)
                report.errors.append(IndexErrorItem(normalized, "extract", str(exc)))
        report.removed = self.store.remove_stale(root, seen)
        self.last_warnings = tuple(item.message for item in report.warnings)
        return report

    def _walk(self, root: Path, *, recursive: bool, include_hidden: bool, patterns: Sequence[str]):
        if recursive:
            for current, dirs, files in os.walk(root, followlinks=False):
                current_path = Path(current)
                allowed_dirs: list[str] = []
                for name in dirs:
                    candidate = current_path / name
                    relative = candidate.relative_to(root)
                    if candidate.is_symlink() or name.casefold() in self.excluded_dirs:
                        continue
                    if not include_hidden and any(part.startswith(".") for part in relative.parts):
                        continue
                    if any(relative.match(pattern) or candidate.match(pattern) for pattern in patterns):
                        continue
                    allowed_dirs.append(name)
                dirs[:] = allowed_dirs
                for filename in files:
                    path = Path(current) / filename
                    if not path.is_symlink() and path.is_file():
                        yield path
        else:
            for path in root.iterdir():
                if path.is_file() and not path.is_symlink():
                    yield path

    def _excluded(self, path: Path, root: Path, *, include_hidden: bool, patterns: Sequence[str]) -> bool:
        relative = path.relative_to(root)
        if any(part.casefold() in self.excluded_dirs for part in relative.parts):
            return True
        if not include_hidden and any(part.startswith(".") for part in relative.parts):
            return True
        return any(
            relative.match(pattern) or path.match(pattern) or Path(path.name).match(pattern)
            for pattern in patterns
        )

    @staticmethod
    def _clean_text(text: str) -> str:
        return text.replace("\x00", " ").replace("\r\n", "\n").replace("\r", "\n").strip()

    @staticmethod
    def _sha256(path: Path) -> str:
        digest = hashlib.sha256()
        with path.open("rb") as stream:
            for block in iter(lambda: stream.read(1024 * 1024), b""):
                digest.update(block)
        return digest.hexdigest()

    def search(
        self,
        query: str,
        *,
        limit: int = 10,
        folder: str | Path | None = None,
        extensions: Sequence[str] | None = None,
        modified_after: datetime | None = None,
        modified_before: datetime | None = None,
    ) -> list[SearchResult]:
        if limit < 1 or limit > 500:
            raise ValueError("limit must be between 1 and 500")
        tokens = _tokens(query)
        if not tokens:
            return []
        normalized_extensions = tuple(
            dict.fromkeys(
                ext.lower() if ext.startswith(".") else f".{ext.lower()}" for ext in (extensions or ())
            )
        )
        folder_path = normalize_path(folder) if folder is not None else None
        after_ns = _timestamp_ns(modified_after)
        before_ns = _timestamp_ns(modified_before)
        lexical_rows = self.store.search_fts(
            _fts_query(tokens, operator="AND"),
            limit=max(limit * 4, 40),
            folder=folder_path,
            extensions=normalized_extensions,
            modified_after_ns=after_ns,
            modified_before_ns=before_ns,
        )
        if not lexical_rows:
            lexical_rows = self.store.search_fts(
                _fts_query(tokens, operator="OR"),
                limit=max(limit * 4, 40),
                folder=folder_path,
                extensions=normalized_extensions,
                modified_after_ns=after_ns,
                modified_before_ns=before_ns,
            )

        lexical: dict[str, tuple[int, dict[str, Any]]] = {
            row["path"]: (rank, row) for rank, row in enumerate(lexical_rows)
        }
        combined: dict[str, tuple[float, dict[str, Any], str]] = {
            path: (1.0 / (rank + 1), row, "fts5") for path, (rank, row) in lexical.items()
        }
        self.last_warnings = ()
        if self.embedding_provider:
            try:
                query_vector = self.embedding_provider.embed([query])[0]
                semantic_rows = self.store.files_for_semantic_search(
                    folder=folder_path,
                    extensions=normalized_extensions,
                    modified_after_ns=after_ns,
                    modified_before_ns=before_ns,
                    model=self.embedding_provider.model,
                )
                semantic_rows.sort(key=lambda row: _cosine(query_vector, row["vector_values"]), reverse=True)
                for _rank, row in enumerate(semantic_rows[: max(limit * 4, 40)]):
                    lexical_score = 1.0 / (lexical[row["path"]][0] + 1) if row["path"] in lexical else 0.0
                    semantic_score = max(0.0, _cosine(query_vector, row["vector_values"]))
                    score = 0.55 * semantic_score + 0.45 * lexical_score
                    snippet = lexical.get(row["path"], (0, {}))[1].get("snippet") or _plain_snippet(
                        row["content_preview"], tokens
                    )
                    semantic_record = {
                        "path": row["path"],
                        "filename": row["filename"],
                        "extension": row["extension"],
                        "size_bytes": row["size_bytes"],
                        "modified_ns": row["modified_ns"],
                        "duplicate_of": row["duplicate_of"],
                        "snippet": snippet,
                    }
                    combined[row["path"]] = (score, semantic_record, "hybrid")
            except Exception as exc:  # feature degrades to FTS5 if local Ollama is stopped
                self.last_warnings = (f"Ollama search was unavailable; returned FTS5 results: {exc}",)

        ordered = sorted(combined.items(), key=lambda item: item[1][0], reverse=True)[:limit]
        results: list[SearchResult] = []
        for path, (score, row, method) in ordered:
            modified = datetime.fromtimestamp(row["modified_ns"] / 1_000_000_000, tz=timezone.utc)
            snippet = str(row.get("snippet") or "")
            matched = tuple(term for term in tokens if term.casefold() in snippet.casefold())
            results.append(
                SearchResult(
                    path=path,
                    filename=row["filename"],
                    extension=row["extension"],
                    size_bytes=row["size_bytes"],
                    modified_at=modified,
                    score=round(max(0.0, min(score, 1.0)), 6),
                    snippet=snippet,
                    matched_terms=matched,
                    search_method=method,
                    duplicate_of=row["duplicate_of"],
                )
            )
        return results

    def stats(self) -> IndexStats:
        return self.store.stats()

    def duplicates(self):
        return self.store.duplicates()

    def clear(self) -> None:
        """Delete Sharpy Core's index only; original files are never removed."""
        self.store.clear()

    def close(self) -> None:
        self.store.close()
