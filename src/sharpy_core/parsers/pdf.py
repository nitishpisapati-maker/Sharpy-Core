"""PDF text extraction with optional OCR for image-only pages."""

from __future__ import annotations

from pathlib import Path

from sharpy_core.exceptions import MissingDependencyError
from sharpy_core.models import ParseResult


class PdfParser:
    def __init__(self, *, ocr_timeout: int = 15, render_scale: float = 1.5) -> None:
        self.ocr_timeout = ocr_timeout
        self.render_scale = render_scale

    def parse(self, path: Path, *, ocr: bool = False) -> ParseResult:
        try:
            from pypdf import PdfReader
        except ImportError as exc:
            raise MissingDependencyError(
                "PDF parsing needs the 'documents' extra: pip install sharpy-core[documents]"
            ) from exc

        reader = PdfReader(str(path), strict=False)
        pages_text = [(page.extract_text() or "").strip() for page in reader.pages]
        used_ocr = False
        if ocr:
            blank_pages = [index for index, text in enumerate(pages_text) if not text]
            if blank_pages:
                ocr_text = self._ocr_pages(path, blank_pages)
                for index, text in zip(blank_pages, ocr_text, strict=False):
                    if text:
                        pages_text[index] = text
                        used_ocr = True
        return ParseResult(
            text="\n\n".join(text for text in pages_text if text),
            pages=len(reader.pages),
            metadata={"ocr_used": used_ocr},
        )

    def _ocr_pages(self, path: Path, page_indices: list[int]) -> list[str]:
        try:
            import pypdfium2 as pdfium
            import pytesseract
            from PIL import Image
        except ImportError as exc:
            raise MissingDependencyError(
                "Scanned-PDF OCR needs the 'ocr' extra and a local Tesseract installation: "
                "pip install sharpy-core[ocr]"
            ) from exc

        extracted: list[str] = []
        with pdfium.PdfDocument(str(path)) as document:
            for index in page_indices:
                page = document[index]
                bitmap = page.render(scale=self.render_scale)
                image = bitmap.to_pil()
                try:
                    if not isinstance(image, Image.Image):
                        raise TypeError("PDF renderer did not return a Pillow image")
                    extracted.append(pytesseract.image_to_string(image, timeout=self.ocr_timeout).strip())
                finally:
                    image.close()
                    bitmap.warn_on_close = False
                    bitmap.close()
                    page.close()
        return extracted
