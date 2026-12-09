# Security policy

Sharpy Core is an early local candidate and has no public release yet.

## Reporting a vulnerability

Do not post a suspected vulnerability in a public issue. Before the repository is published, report it privately to the project owner. A public security contact and supported-version policy must be added before a public release.

## Security boundaries

- The local index contains extracted file text and metadata and is not encrypted by this library.
- Parser code may process untrusted documents. Use reasonable file-size limits and keep parser dependencies current.
- The optional FastAPI adapter can read/index paths supplied to it. Bind to loopback and configure an API key before any broader exposure.
- Remote Ollama embedding is denied unless explicitly enabled by the caller.
- Never run this package with administrator privileges for ordinary indexing.

See `docs/privacy.md` for the data-flow summary.
