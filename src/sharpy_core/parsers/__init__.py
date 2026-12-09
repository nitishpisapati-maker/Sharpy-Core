"""Built-in parser registry; optional dependencies are imported on use."""

from sharpy_core.parsers.base import Parser, ParserRegistry
from sharpy_core.parsers.office import DocxParser, PptxParser
from sharpy_core.parsers.pdf import PdfParser
from sharpy_core.parsers.text import CsvParser, TextParser

TEXT_EXTENSIONS = (
    ".txt",
    ".md",
    ".markdown",
    ".csv",
    ".tsv",
    ".json",
    ".xml",
    ".html",
    ".htm",
    ".yaml",
    ".yml",
    ".toml",
    ".ini",
    ".py",
    ".js",
    ".jsx",
    ".ts",
    ".tsx",
    ".css",
    ".sql",
    ".rst",
    ".log",
)


def default_registry() -> ParserRegistry:
    registry = ParserRegistry()
    registry.register(tuple(ext for ext in TEXT_EXTENSIONS if ext not in {".csv", ".tsv"}), TextParser())
    registry.register((".csv", ".tsv"), CsvParser())
    registry.register((".pdf",), PdfParser())
    registry.register((".docx",), DocxParser())
    registry.register((".pptx",), PptxParser())
    return registry


__all__ = ["Parser", "ParserRegistry", "default_registry"]
