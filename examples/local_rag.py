"""Minimal local retrieval loop; deliberately does not call a hosted LLM."""

from sharpy_core import Sharpy

engine = Sharpy("./local-rag-index.sqlite3")
engine.index("./examples/sample_documents")
question = "What does Sharpy Core do with file contents?"
matches = engine.search(question, limit=3)
context = "\n\n".join(f"[{item.filename}] {item.snippet}" for item in matches)
print("Question:", question)
print("Retrieved context for a local model or application:")
print(context or "No matching passages found.")
