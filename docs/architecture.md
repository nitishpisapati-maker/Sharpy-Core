# Architecture

## Data flow

`Sharpy.index()` walks a user-provided directory without following symbolic links by default. It skips known generated directories and configured glob patterns, dispatches supported extensions to a parser, hashes the source bytes for duplicate reporting, then stores metadata and extracted text in a local SQLite database. A separate FTS5 table provides BM25 retrieval.

An optional embedding provider can add one document-level vector per file. The built-in Ollama provider is disabled unless an application explicitly passes it to `Sharpy`. The default provider URL is loopback, and remote hosts require an explicit opt-in.

## Incremental behavior

The index stores file size and modification time. If both are unchanged, parsing is skipped. Changed files are re-read and their FTS row is replaced. When a root is rescanned, stale root-to-file associations are removed; a file shared by another indexed root remains in the database until its last association is removed.

Files that change during extraction or fail to parse are not returned as current matches. The current implementation uses stat metadata for quick unchanged detection, so a program that changes bytes while preserving both size and modification time can evade detection; a future content-verification mode is tracked in `docs/ISSUE_CANDIDATES.md`.

## Boundaries

- No desktop UI, account system, payment/credit flow, updater, or Sharpy commercial API is included.
- No source documents or model weights ship in this repository.
- The index is plain local SQLite, not encrypted.
- FTS5 is required; builds of Python SQLite without FTS5 fail with a clear exception.
- OCR and Office/PDF parsers are optional extras and load their dependencies only when used.
