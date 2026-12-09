# Contributing

Thanks for considering a contribution. This local candidate is not yet open for public contributions; its license is pending review. When the repository is approved for publication, use this guide.

## Setup

1. Use Python 3.10 or newer.
2. Create a virtual environment and run `python -m pip install -e '.[dev,documents,api]'`.
3. Run `pytest --cov=sharpy_core`, `ruff check .`, `ruff format --check .`, and `mypy src/sharpy_core`.
4. Keep tests self-contained in temporary directories. Never index personal files in tests or benchmarks.

## Changes

- Open an issue for substantial changes and describe the user problem first.
- Keep optional integrations optional; importing the core package must not import Ollama, OCR, Office, or FastAPI dependencies.
- Include tests for behavior and failure cases. Do not weaken existing assertions to make a change pass.
- Document privacy/network behavior and performance assumptions.
- Do not include credentials, private documents, generated databases, or model weights.
- Use a focused pull request with a clear summary, tests run, and known limitations.

## Review checklist

- Scope and compatibility are clear.
- Error paths preserve or invalidate stale index rows safely.
- Paths and filters behave on Windows, macOS, and Linux.
- Any new network access is opt-in and documented.
- Third-party license and notice requirements are recorded.
- Tests use temporary data and have deterministic expectations.

## Code review

Reviewers should check API behavior, privacy implications, deletion boundaries, path traversal, parser resource limits, dependency changes, and test evidence. A maintainer must review third-party contributions before merge.
