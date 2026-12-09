# Sharpy Core

**Local-first file indexing and full-text search for Python applications.** Sharpy Core extracts text from files you select, stores an index in SQLite FTS5, and lets an application retrieve likely matches without sending file contents to a Sharpy service.

> **Early local candidate.** This repository is not licensed for public reuse yet. A parent/guardian and the copyright holder must review the license choice before publication. The AI, OCR, and Office parsers are optional. The local synthetic benchmark is recorded in `docs/benchmarking.md`; it is not a real-world performance guarantee.

## What it helps build

Sharpy Core is a reusable building block for local AI assistants, document managers, offline knowledge tools, RAG prototypes, and personal knowledge applications. It handles folder traversal, file extraction, an incremental local index, duplicate detection, query filters, and optional local Ollama embeddings.

| Need | Sharpy Core | Filename-only search | Cloud search service |
|---|---|---|---|
| Search inside selected files | Yes, for supported formats | Usually limited | Usually |
| Store the index on the same computer | Yes, SQLite | Depends on platform | No |
| Work without an AI model | Yes, FTS5 | Yes | Often no |
| Optional semantic search | Local Ollama embeddings | No | Usually remote |
| User controls the indexed folders | Yes | Platform dependent | Varies |

Sharpy Core is not a replacement for system file search, a document viewer, or a hosted vector database. Its ranking is a practical hybrid baseline, not a claim of universal semantic understanding.

## Measured local baseline

On one Windows 10 machine, the synthetic benchmark indexed 1,000 small Markdown
files in 16.87 seconds. Median lexical search latency across five test queries
was 6.60 ms. See [the benchmark notes](docs/benchmarking.md) and the raw
[benchmark JSON](benchmarks/results/synthetic-windows-python311-20261209.json)
for the environment and limitations. These numbers do not predict OCR or large,
real-world folder performance.

## Five-minute quick start

```bash
python -m venv .venv
# Windows PowerShell: .venv\Scripts\Activate.ps1
# macOS/Linux:       source .venv/bin/activate
python -m pip install -e .
```

```python
from sharpy_core import Sharpy

engine = Sharpy(database_path="./sharpy-index.sqlite3")
report = engine.index("./documents")
print(f"Indexed {report.indexed}; unchanged {report.unchanged}; skipped {report.skipped}")

for result in engine.search("machine learning notes", limit=5):
    print(result.filename, result.score, result.snippet)
```

Install optional parsers when needed:

```bash
python -m pip install -e '.[documents]'  # PDF, DOCX, PPTX
python -m pip install -e '.[ocr]'        # scanned-PDF OCR; Tesseract executable is separate
python -m pip install -e '.[api]'        # optional FastAPI adapter
```

The default core package has no third-party runtime dependencies. It requires a Python build with SQLite FTS5.

## CLI

```bash
sharpy index ./documents
sharpy search "physics wave functions"
sharpy search "exam results" --extension .pdf --folder ./documents/school
sharpy stats
sharpy duplicates
sharpy clear --yes
```

`clear` removes the index only; it does not delete source documents. Use `--ocr` with `sharpy index` to OCR scanned PDFs. Add `--ollama-model nomic-embed-text` to opt into local embeddings. Remote Ollama hosts are rejected unless you explicitly pass `--allow-remote-ollama`.

## Supported formats

TXT, Markdown, CSV/TSV, JSON, XML, HTML, YAML, TOML, INI, RST, common source-code files, PDF, DOCX, and PPTX. PDF/DOCX/PPTX parsing needs `.[documents]`. OCR is available for image-only PDF pages with `.[ocr]` and a locally installed Tesseract executable. Extraction can be incomplete for malformed, encrypted, unusual, or image-based files.

## Search and ranking

FTS5 searches all query terms first, then falls back to any-term matching when there is no exact all-term candidate. SQLite BM25 weights filename matches more than body matches. The returned `score` is a query-relative reciprocal-rank value; it is not a probability or calibrated confidence. Optional Ollama embeddings blend cosine similarity with lexical rank. The provider is disabled unless explicitly configured.

## Architecture

```mermaid
flowchart LR
    A[Chosen folder] --> B[Walker and exclusions]
    B --> C[Parser registry]
    C --> D[Extracted text and metadata]
    D --> E[SQLite files and root associations]
    E --> F[SQLite FTS5]
    D -. optional .-> G[Local Ollama embeddings]
    G --> H[Local vector rows]
    I[Python API or CLI] --> F
    I -. optional .-> H
    F --> J[Ranked results with snippets]
    H --> J
```

## Privacy and security

- Indexing is local by default. The core library performs no telemetry or automatic network calls.
- Optional Ollama integration defaults to `127.0.0.1`. A non-local host requires the explicit `allow_remote=True` setting.
- The SQLite index is **not encrypted by Sharpy Core**. Use an account-protected location and device encryption when needed.
- Choose only folders you want indexed; configure exclusions for private, generated, or large data.
- The FastAPI adapter must be bound to loopback unless the integrator adds authentication and a network access policy. Its clear endpoint is disabled by default.
- `clear()` removes indexed text and vectors, not the original files.

See [privacy and threat notes](docs/privacy.md) and [security reporting](SECURITY.md).

## Examples

- [FastAPI service](examples/fastapi_app.py)
- [Local Ollama embeddings](examples/ollama_search.py)
- [Minimal local RAG loop](examples/local_rag.py)
- [Browser interface](examples/browser_search/README.md)
- [Synthetic sample documents](examples/sample_documents/)

## Benchmarks

Run the reproducible synthetic benchmark with:

```bash
python benchmarks/benchmark.py --files 1000 --output benchmarks/results/local-run.json
```

The committed benchmark report records the environment and exact command. It is a small local baseline, not a universal speed promise. See [benchmark methodology](docs/benchmarking.md).

## Development

```bash
python -m pip install -e '.[dev,documents,api]'
pytest --cov=sharpy_core --cov-report=term-missing
ruff check .
ruff format --check .
mypy src/sharpy_core
python -m build
pip-audit --skip-editable
```

See [CONTRIBUTING.md](CONTRIBUTING.md), [the architecture guide](docs/architecture.md), the [contribution opportunities](docs/ISSUE_CANDIDATES.md), the [dependency license review](docs/DEPENDENCY_LICENSE_REVIEW.md), and the [publication checklist](docs/PUBLICATION_CHECKLIST.md). The project is alpha-quality and APIs may change before a first stable release.

## License status

No project license has been selected. Review [LICENSE-CHOICE-PENDING.md](LICENSE-CHOICE-PENDING.md). Do not call this repository open source or publish it until an approved license is added and component licensing is checked.
