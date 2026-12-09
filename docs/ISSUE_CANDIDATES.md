# Contribution opportunities

These are proposed, non-filed issues based on the current local candidate. They are not public GitHub issues and should be reviewed before posting.

## good first issue

1. **Add a parser contract test helper** (`good first issue`, `testing`) — Problem: third-party parser authors have no shared fixture helper. Outcome: reusable temporary fixture utilities. Acceptance: tests cover empty text, metadata, and parser errors without reading outside temp directories.
2. **Improve Windows path-filter fixtures** (`good first issue`, `testing`) — Problem: platform path behavior needs dedicated cases. Outcome: tests for separators, drive letters, and nested folder boundaries. Acceptance: Windows CI confirms `C:\docs` does not match `C:\docs-old`.
3. **Add a `.sharpyignore` example** (`good first issue`, `documentation`) — Problem: exclusions are constructor/CLI arguments only. Outcome: docs showing current configuration. Acceptance: examples match implemented glob behavior and are tested.
4. **Document score interpretation with examples** (`good first issue`, `documentation`) — Problem: scores are query-relative. Outcome: clear examples in API docs. Acceptance: docs explicitly say they are not probabilities.
5. **Add empty and whitespace query examples** (`good first issue`, `testing`) — Problem: callers need predictable behavior. Outcome: tests and docs. Acceptance: no SQL error; empty query returns an empty list.

## help wanted

6. **Implement content-based unchanged detection** (`help wanted`, `enhancement`) — Problem: preserving file size and mtime can hide edits. Outcome: optional verification hash mode. Acceptance: same-size edit with restored mtime is detected; default indexing cost is measured.
7. **Add per-file unindex API** (`help wanted`, `enhancement`) — Problem: users currently clear all data or rescan roots. Outcome: `remove(path)` with overlap-safe associations. Acceptance: shared-root files remain until the last association is removed.
8. **Add a parser for EPUB** (`help wanted`, `integration`) — Problem: e-books are not currently supported. Outcome: optional parser extra. Acceptance: known fixture extracts chapter text and absent extra raises `MissingDependencyError`.
9. **Add a parser for ODT** (`help wanted`, `integration`) — Problem: open-document files are not supported. Outcome: optional ODT extraction. Acceptance: text extraction test and licensing audit.
10. **Add index migration tooling** (`help wanted`, `enhancement`) — Problem: schema upgrades need explicit migration tests. Outcome: versioned migrations and backup instructions. Acceptance: migration keeps searchable text and can recover from interruption.

## documentation

11. **Write a parser author tutorial** (`documentation`, `help wanted`) — Problem: parser registration needs a complete walkthrough. Outcome: new extension example. Acceptance: tutorial is executable in CI.
12. **Add installation troubleshooting for FTS5** (`documentation`) — Problem: uncommon Python builds may lack FTS5. Outcome: platform-specific remedy guide. Acceptance: tested install commands for supported platforms.
13. **Document Tesseract installation per OS** (`documentation`, `help wanted`) — Problem: Python OCR packages do not install the Tesseract executable. Outcome: accurate external install guide. Acceptance: no bundled binaries or unverified download links.

## enhancement / performance

14. **Add chunked document embeddings** (`enhancement`, `performance`) — Problem: one vector per long file can miss localized topics. Outcome: configurable chunks with page/slide references. Acceptance: long synthetic docs show improved recall and memory/timing are reported.
15. **Add optional vector index backend** (`enhancement`, `performance`) — Problem: semantic search currently scans stored vectors. Outcome: backend protocol for ANN. Acceptance: lexical-only install remains dependency-free and a reproducible benchmark compares both.
16. **Batch database writes during indexing** (`performance`) — Problem: current per-file transactions add write overhead. Outcome: bounded transaction batches. Acceptance: crash-recovery tests and before/after benchmark on identical data.
17. **Add parser time and memory limits** (`enhancement`, `security`) — Problem: malformed documents can consume resources. Outcome: configurable extraction limits. Acceptance: timeout/oversized fixtures fail safely without locking future indexing.
18. **Add language-aware tokenization** (`enhancement`, `testing`) — Problem: FTS5's default tokenizer is not ideal for every language. Outcome: measured optional tokenizer strategy. Acceptance: multilingual fixture benchmark and no English regression.

## testing / integration

19. **Add public-domain PDF regression fixtures** (`testing`, `help wanted`) — Problem: current tests generate most fixtures. Outcome: tiny openly licensed PDFs with attribution. Acceptance: license text checked into test data and extraction expectations reviewed.
20. **Add a Haystack or LangChain adapter** (`integration`, `help wanted`) — Problem: developers must convert results themselves. Outcome: optional adapter. Acceptance: extras remain optional and a local integration example runs offline.
21. **Add cancellation to long indexing jobs** (`enhancement`, `testing`) — Problem: current indexing call is synchronous and cannot be cancelled. Outcome: progress/cancellation API. Acceptance: cancellation closes files/connections and leaves a consistent index.
22. **Add an index export/import format** (`enhancement`, `privacy`) — Problem: moving an index between machines needs manual handling. Outcome: documented export with explicit sensitive-text warning. Acceptance: round-trip test and no source files copied.
23. **Add duplicate policy options** (`enhancement`, `testing`) — Problem: duplicates are detected but always searchable. Outcome: `include_duplicates` filter. Acceptance: duplicate groups and counts remain stable through moves/deletes.
24. **Add optional file watcher integration** (`integration`, `enhancement`) — Problem: updates currently require rescanning. Outcome: opt-in watchdog adapter. Acceptance: no watcher in core deps; add/modify/delete tests and clean shutdown.
25. **Measure OCR performance and language accuracy** (`testing`, `performance`) — Problem: OCR behavior is not benchmarked with a public corpus. Outcome: opt-in public-domain OCR benchmark. Acceptance: disclose Tesseract version, language packs, hardware, accuracy metric, and runtime.
