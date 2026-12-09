from __future__ import annotations

from pathlib import Path
from unittest.mock import patch

import pytest

from sharpy_core.exceptions import UnsupportedFileError
from sharpy_core.parsers import default_registry


def test_text_and_markdown_parser(tmp_path: Path) -> None:
    path = tmp_path / "notes.md"
    path.write_bytes(b"\xef\xbb\xbfWave\r\nfunctions")
    parsed = default_registry().parse(path)
    assert parsed.text == "Wave\r\nfunctions"


def test_csv_parser_preserves_row_boundaries(tmp_path: Path) -> None:
    path = tmp_path / "marks.csv"
    path.write_text("subject,marks\nEnglish,83\n", encoding="utf-8")
    parsed = default_registry().parse(path)
    assert "English | 83" in parsed.text


def test_tsv_parser_uses_tab_delimiter(tmp_path: Path) -> None:
    path = tmp_path / "marks.tsv"
    path.write_text("subject\tmarks\nEnglish\t83\n", encoding="utf-8")
    parsed = default_registry().parse(path)
    assert "English | 83" in parsed.text


def test_unsupported_parser_is_clear(tmp_path: Path) -> None:
    path = tmp_path / "archive.zip"
    path.write_bytes(b"x")
    with pytest.raises(UnsupportedFileError):
        default_registry().parse(path)


def test_docx_and_pptx_extraction(tmp_path: Path) -> None:
    docx = pytest.importorskip("docx")
    pptx = pytest.importorskip("pptx")
    from sharpy_core.parsers.office import DocxParser, PptxParser

    docx_path = tmp_path / "notes.docx"
    document = docx.Document()
    document.add_paragraph("Algebra revision")
    table = document.add_table(rows=1, cols=2)
    table.cell(0, 0).text = "English"
    table.cell(0, 1).text = "83"
    document.save(docx_path)
    assert "Algebra revision" in DocxParser().parse(docx_path).text
    assert "English | 83" in DocxParser().parse(docx_path).text

    pptx_path = tmp_path / "slides.pptx"
    presentation = pptx.Presentation()
    slide = presentation.slides.add_slide(presentation.slide_layouts[5])
    slide.shapes.title.text = "Networking rules"
    presentation.save(pptx_path)
    parsed = PptxParser().parse(pptx_path)
    assert parsed.pages == 1
    assert "Networking rules" in parsed.text


def test_pdf_text_and_scanned_ocr(tmp_path: Path) -> None:
    pypdf = pytest.importorskip("pypdf")
    pytest.importorskip("pypdfium2")
    pytest.importorskip("PIL")
    pytest.importorskip("pytesseract")
    from sharpy_core.parsers.pdf import PdfParser

    text_pdf = tmp_path / "text.pdf"
    # Generate a blank PDF with pypdf to cover page metadata without relying on fixture PDFs.
    writer = pypdf.PdfWriter()
    writer.add_blank_page(width=300, height=200)
    with text_pdf.open("wb") as stream:
        writer.write(stream)
    parser = PdfParser()
    assert parser.parse(text_pdf).pages == 1

    scanned_pdf = tmp_path / "scan.pdf"
    scanned_pdf.write_bytes(text_pdf.read_bytes())
    with patch("pytesseract.image_to_string", return_value="synthetic OCR phrase") as ocr:
        parsed = parser.parse(scanned_pdf, ocr=True)
    assert parsed.metadata["ocr_used"] is True
    assert "synthetic OCR phrase" in parsed.text
    ocr.assert_called_once()
