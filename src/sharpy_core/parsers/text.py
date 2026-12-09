"""Parsers for plain-text, Markdown, CSV, and common source files."""

from __future__ import annotations

import csv
import io
from pathlib import Path

from sharpy_core.models import ParseResult


class TextParser:
    def parse(self, path: Path, *, ocr: bool = False) -> ParseResult:
        del ocr
        raw = path.read_bytes()
        try:
            text = raw.decode("utf-8-sig")
        except UnicodeDecodeError:
            text = raw.decode("utf-8", errors="replace")
        return ParseResult(text=text)


class CsvParser:
    def parse(self, path: Path, *, ocr: bool = False) -> ParseResult:
        del ocr
        raw = path.read_bytes()
        try:
            text = raw.decode("utf-8-sig")
        except UnicodeDecodeError:
            text = raw.decode("utf-8", errors="replace")
        delimiter = "\t" if path.suffix.lower() == ".tsv" else ","
        rows = csv.reader(io.StringIO(text), delimiter=delimiter)
        return ParseResult(text="\n".join(" | ".join(cell.strip() for cell in row) for row in rows))
