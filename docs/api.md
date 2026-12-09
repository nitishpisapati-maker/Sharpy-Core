# API guide

## Python

```python
from sharpy_core import Sharpy

with_index = Sharpy("./index.sqlite3")
report = with_index.index("./documents", exclude_patterns=["**/private/**", "*.tmp"])
results = with_index.search("photosynthesis class notes", extensions=[".pdf", ".md"], limit=5)
```

`IndexReport` shows indexed, unchanged, skipped, removed, and error counts. A search result has an absolute `path`, `filename`, `score`, excerpt, matched terms, and the ranking method. Scores are query-relative.

## Filters

`search(query, limit=10, folder=None, extensions=None, modified_after=None, modified_before=None)` accepts an optional path boundary, extension list, and timezone-aware date range. Naive datetimes are interpreted as UTC.

## Parser extensions

Pass a `ParserRegistry` to `Sharpy(parsers=...)` and register an object with a `parse(Path, *, ocr=False) -> ParseResult` method. See `src/sharpy_core/parsers/base.py`.

## Ollama

```python
from sharpy_core import Sharpy
from sharpy_core.integrations import OllamaEmbeddings

engine = Sharpy("./index.sqlite3", embedding_provider=OllamaEmbeddings("nomic-embed-text"))
engine.index("./documents")
results = engine.search("notes where I studied orbital mechanics")
```

Index with and search using the same embedding model. If Ollama is stopped, indexing reports an embedding warning and search falls back to FTS5. Embeddings are one vector per file in this alpha release.
