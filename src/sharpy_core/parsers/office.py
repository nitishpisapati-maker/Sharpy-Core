"""Optional Microsoft Office document parsers."""

from __future__ import annotations

from pathlib import Path

from sharpy_core.exceptions import MissingDependencyError
from sharpy_core.models import ParseResult


class DocxParser:
    def parse(self, path: Path, *, ocr: bool = False) -> ParseResult:
        del ocr
        try:
            from docx import Document
        except ImportError as exc:
            raise MissingDependencyError(
                "DOCX parsing needs the 'documents' extra: pip install sharpy-core[documents]"
            ) from exc
        doc = Document(str(path))
        parts = [paragraph.text.strip() for paragraph in doc.paragraphs if paragraph.text.strip()]
        for table in doc.tables:
            for row in table.rows:
                cells = [cell.text.strip() for cell in row.cells if cell.text.strip()]
                if cells:
                    parts.append(" | ".join(cells))
        return ParseResult(text="\n".join(parts))


class PptxParser:
    def parse(self, path: Path, *, ocr: bool = False) -> ParseResult:
        del ocr
        try:
            from pptx import Presentation
        except ImportError as exc:
            raise MissingDependencyError(
                "PPTX parsing needs the 'documents' extra: pip install sharpy-core[documents]"
            ) from exc
        presentation = Presentation(str(path))
        slides: list[str] = []
        for index, slide in enumerate(presentation.slides, start=1):
            parts = [
                shape.text.strip()
                for shape in slide.shapes
                if getattr(shape, "has_text_frame", False) and shape.text.strip()
            ]
            slides.append(f"Slide {index}:\n" + "\n".join(parts))
        return ParseResult(text="\n\n".join(slides), pages=len(presentation.slides))
