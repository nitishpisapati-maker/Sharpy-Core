"""Small, typed result objects used by the public API."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime


@dataclass(frozen=True, slots=True)
class ParseResult:
    text: str
    pages: int | None = None
    metadata: dict[str, str | int | float | bool] = field(default_factory=dict)


@dataclass(frozen=True, slots=True)
class SearchResult:
    path: str
    filename: str
    extension: str
    size_bytes: int
    modified_at: datetime
    score: float
    snippet: str
    matched_terms: tuple[str, ...] = ()
    search_method: str = "fts5"
    duplicate_of: str | None = None


@dataclass(frozen=True, slots=True)
class IndexErrorItem:
    path: str
    stage: str
    message: str


@dataclass(slots=True)
class IndexReport:
    root: str
    discovered: int = 0
    indexed: int = 0
    unchanged: int = 0
    skipped: int = 0
    removed: int = 0
    errors: list[IndexErrorItem] = field(default_factory=list)
    warnings: list[IndexErrorItem] = field(default_factory=list)


@dataclass(frozen=True, slots=True)
class DuplicateGroup:
    sha256: str
    paths: tuple[str, ...]
    size_bytes: int


@dataclass(frozen=True, slots=True)
class IndexStats:
    files: int
    roots: int
    total_bytes: int
    embedded_files: int
