# Privacy and data handling

## What is stored

For indexed files, Sharpy Core stores the normalized absolute path, filename, extension, byte size, modified time, SHA-256 digest, extracted text, and optional embedding vector in the configured SQLite database. This can include sensitive information from the documents you choose.

## Where data goes

- Default indexing, extraction, duplicate checks, and FTS5 search run locally.
- The package makes no telemetry or update requests.
- `OllamaEmbeddings` sends the supplied text to its configured endpoint. Its default is `http://127.0.0.1:11434`; non-local endpoints are rejected unless the integrator explicitly passes `allow_remote=True`.
- The FastAPI example exposes operations over HTTP. It should bind to loopback unless the integrator adds authentication, TLS, and an access policy.

## Controls and limitations

Choose the roots and exclusions deliberately. `clear()` deletes index contents, not original files. SQLite is not encrypted by this package; use operating-system account protections and full-device encryption when appropriate. Backups of the database also contain indexed text.

The library does not currently implement per-file deletion commands, redaction, encrypted databases, or a filesystem watcher. Those are documented future contributions, not present features.
