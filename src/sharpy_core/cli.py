"""Command-line interface for Sharpy Core."""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import asdict
from pathlib import Path

from sharpy_core import Sharpy
from sharpy_core.integrations.ollama import OllamaEmbeddings


def _engine(args: argparse.Namespace) -> Sharpy:
    provider = None
    if getattr(args, "ollama_model", None):
        provider = OllamaEmbeddings(
            args.ollama_model,
            base_url=getattr(args, "ollama_url", "http://127.0.0.1:11434"),
            allow_remote=getattr(args, "allow_remote_ollama", False),
        )
    return Sharpy(args.db, embedding_provider=provider)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="sharpy", description="Index and search local files with Sharpy Core"
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    index = subparsers.add_parser("index", help="recursively index a folder")
    index.add_argument("path", type=Path)
    index.add_argument("--db", default=None, help="index database path (defaults to the user data directory)")
    index.add_argument(
        "--exclude", action="append", default=[], help="additional glob pattern to skip; may be repeated"
    )
    index.add_argument("--non-recursive", action="store_true", help="index only files directly in the folder")
    index.add_argument("--include-hidden", action="store_true", help="include hidden files and folders")
    index.add_argument(
        "--ocr", action="store_true", help="OCR scanned PDF pages (requires the ocr extra and Tesseract)"
    )
    index.add_argument(
        "--ollama-model", default=None, help="opt in to local Ollama embeddings, e.g. nomic-embed-text"
    )
    index.add_argument("--ollama-url", default="http://127.0.0.1:11434")
    index.add_argument(
        "--allow-remote-ollama",
        action="store_true",
        help="explicitly allow document text to be sent to a non-local Ollama host",
    )

    search = subparsers.add_parser("search", help="search indexed file contents")
    search.add_argument("query")
    search.add_argument("--db", default=None)
    search.add_argument("--limit", type=int, default=10)
    search.add_argument("--folder", default=None, help="limit results to this folder")
    search.add_argument(
        "--extension", action="append", default=[], help="filter extension, e.g. .pdf; may be repeated"
    )
    search.add_argument(
        "--ollama-model", default=None, help="opt in to semantic search with local Ollama embeddings"
    )
    search.add_argument("--ollama-url", default="http://127.0.0.1:11434")
    search.add_argument(
        "--allow-remote-ollama",
        action="store_true",
        help="explicitly allow query text to be sent to a non-local Ollama host",
    )

    stats = subparsers.add_parser("stats", help="show index size and folder count")
    stats.add_argument("--db", default=None)

    clear = subparsers.add_parser("clear", help="delete the index database contents (not source files)")
    clear.add_argument("--db", default=None)
    clear.add_argument("--yes", action="store_true", help="confirm clearing without an interactive prompt")

    duplicates = subparsers.add_parser("duplicates", help="list groups of identical file contents")
    duplicates.add_argument("--db", default=None)
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    engine = _engine(args)
    try:
        if args.command == "index":
            report = engine.index(
                args.path,
                recursive=not args.non_recursive,
                include_hidden=args.include_hidden,
                exclude_patterns=args.exclude,
                ocr=args.ocr,
            )
            print(
                json.dumps(
                    {
                        "root": report.root,
                        "discovered": report.discovered,
                        "indexed": report.indexed,
                        "unchanged": report.unchanged,
                        "skipped": report.skipped,
                        "removed": report.removed,
                        "errors": [asdict(item) for item in report.errors],
                        "warnings": [asdict(item) for item in report.warnings],
                    },
                    indent=2,
                )
            )
            return 1 if report.errors else 0
        if args.command == "search":
            results = engine.search(
                args.query, limit=args.limit, folder=args.folder, extensions=args.extension
            )
            for result in results:
                print(f"{result.score:.3f}\t{result.filename}\t{result.path}")
                if result.snippet:
                    print(f"  {result.snippet}")
            if not results:
                print("No matching files found.")
            return 0
        if args.command == "stats":
            print(json.dumps(asdict(engine.stats()), indent=2))
            return 0
        if args.command == "duplicates":
            print(json.dumps([asdict(group) for group in engine.duplicates()], indent=2))
            return 0
        if args.command == "clear":
            if not args.yes:
                answer = input(
                    "Clear the Sharpy Core index? Original files will not be deleted. "
                    "Type 'clear' to continue: "
                )
                if answer.strip().casefold() != "clear":
                    print("Cancelled.")
                    return 0
            engine.clear()
            print("Index cleared. Original files were not changed.")
            return 0
    except (OSError, ValueError) as exc:
        print(f"sharpy: {exc}", file=sys.stderr)
        return 2
    finally:
        engine.close()
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
