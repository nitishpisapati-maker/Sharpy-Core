# Runtime dependency license review

This is an initial inventory of the direct optional runtime packages declared
in `pyproject.toml`, checked against package metadata on 9 December 2026. It is
not legal advice or a substitute for reviewing the exact distributions used in
a public release. Core search itself uses only the Python standard library
and SQLite FTS5.

| Optional feature | Package/version checked | License reported in package metadata | Review note |
|---|---|---|---|
| PDF text extraction | pypdf 7.3.1 | BSD-3-Clause | Recheck the selected release and notice file. |
| DOCX extraction | python-docx 1.2.0 | MIT | Recheck the selected release and notice file. |
| PPTX extraction | python-pptx 1.0.2 | MIT | Recheck the selected release and notice file. |
| OCR PDF rendering | pypdfium2 5.15.2 | BSD-3-Clause / Apache-2.0 plus dependency licenses | PDFium and its bundled native dependencies have additional notice requirements. Check the exact wheel/build license bundle before redistribution. |
| OCR image conversion | Pillow 13.0.0 | MIT-CMU | Keep its included notice if redistributed. |
| Python OCR adapter | pytesseract 0.3.13 | Apache-2.0 | The Tesseract executable is external and is not installed or bundled by this library. |
| Optional HTTP API | FastAPI 0.166.0 | MIT | Only needed for the adapter. |
| Optional HTTP server | Uvicorn 0.56.0 | BSD-3-Clause | Only needed when running the example server. |

The versions above describe the local verification environment, not pinned
runtime requirements. `pyproject.toml` intentionally uses minimum versions.
Before releasing a wheel, source bundle, or desktop app, generate a fresh
dependency inventory for the exact lock/distribution and include notices for
all bundled code, native libraries, fonts, and OCR language data. Do not bundle
Tesseract or language packs until their individual license terms are checked.

## Important renderer choice

PyMuPDF was removed from the OCR extra because its official documentation says
PyMuPDF/MuPDF are offered under AGPL or a commercial license. The optional
renderer is now pypdfium2; its official project describes Apache-2.0/BSD-3-Clause
terms for its bindings and identifies additional licenses for PDFium's bundled
dependencies. This reduces one strong-copyleft concern, but it does not replace
the required wheel-level notice review.

## Sources

- [pypdfium2 licensing and bundled PDFium license guidance](https://pypdfium2.readthedocs.io/en/stable/readme.html#licensing)
- [PyMuPDF license information](https://pymupdf.readthedocs.io/en/latest/about.html#license-and-copyright)
- [Tesseract license file](https://github.com/tesseract-ocr/tesseract/blob/main/LICENSE)
- [pypdf on PyPI](https://pypi.org/project/pypdf/)
- [python-docx on PyPI](https://pypi.org/project/python-docx/)
- [python-pptx on PyPI](https://pypi.org/project/python-pptx/)
- [Pillow on PyPI](https://pypi.org/project/pillow/)
- [pytesseract on PyPI](https://pypi.org/project/pytesseract/)
- [FastAPI on PyPI](https://pypi.org/project/fastapi/)
- [Uvicorn on PyPI](https://pypi.org/project/uvicorn/)
