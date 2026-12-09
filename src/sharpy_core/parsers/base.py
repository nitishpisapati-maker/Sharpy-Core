"""Parser interfaces and extension-based registry."""

from __future__ import annotations

from pathlib import Path
from typing import Protocol

from sharpy_core.exceptions import UnsupportedFileError
from sharpy_core.models import ParseResult


class Parser(Protocol):
    def parse(self, path: Path, *, ocr: bool = False) -> ParseResult: ...


class ParserRegistry:
    def __init__(self) -> None:
        self._parsers: dict[str, Parser] = {}

    def register(self, extensions: tuple[str, ...], parser: Parser) -> None:
        for extension in extensions:
            normalized = extension.lower()
            if not normalized.startswith("."):
                normalized = f".{normalized}"
            self._parsers[normalized] = parser

    def supports(self, path: Path) -> bool:
        return path.suffix.lower() in self._parsers

    def extensions(self) -> tuple[str, ...]:
        return tuple(sorted(self._parsers))

    def parse(self, path: Path, *, ocr: bool = False) -> ParseResult:
        parser = self._parsers.get(path.suffix.lower())
        if parser is None:
            raise UnsupportedFileError(f"No parser registered for {path.suffix or 'extensionless files'}")
        return parser.parse(path, ocr=ocr)
