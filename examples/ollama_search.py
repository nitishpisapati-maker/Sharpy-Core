"""Example opt-in semantic search through a local Ollama server."""

from pathlib import Path

from sharpy_core import Sharpy
from sharpy_core.integrations import OllamaEmbeddings

engine = Sharpy(
    Path.home() / ".sharpy-core" / "ollama-example.sqlite3",
    embedding_provider=OllamaEmbeddings("nomic-embed-text"),
)
report = engine.index("./documents")
print(f"Indexed {report.indexed}; embedding warnings: {len(report.warnings)}")
for result in engine.search("notes where I studied orbital mechanics", limit=5):
    print(result.score, result.filename, result.snippet)
