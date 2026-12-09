"""Reproducible synthetic baseline for indexing and FTS5 search."""

from __future__ import annotations

import argparse
import json
import platform
import sqlite3
import statistics
import sys
import tempfile
import time
import tracemalloc
from pathlib import Path

from sharpy_core import Sharpy


def run(file_count: int) -> dict[str, object]:
    with tempfile.TemporaryDirectory(prefix="sharpy-core-bench-") as temp:
        root = Path(temp) / "corpus"
        root.mkdir()
        corpus_bytes = 0
        for index in range(file_count):
            text = (
                f"Document {index:06d}. Research topic cobalt meadow. "
                f"This synthetic record is used for deterministic full text search. "
                f"Subject tag: topic-{index % 31}. Reference number: {index}.\n"
            ) * 4
            data = text.encode("utf-8")
            (root / f"document-{index:06d}.md").write_bytes(data)
            corpus_bytes += len(data)

        engine = Sharpy(Path(temp) / "index.sqlite3")
        tracemalloc.start()
        started = time.perf_counter()
        first = engine.index(root)
        indexing_seconds = time.perf_counter() - started
        _, peak_bytes = tracemalloc.get_traced_memory()
        tracemalloc.stop()

        started = time.perf_counter()
        second = engine.index(root)
        incremental_seconds = time.perf_counter() - started

        queries = ["cobalt meadow", "topic-7", "synthetic full text", "reference number 31", "research topic"]
        latencies: list[float] = []
        for query in queries:
            started = time.perf_counter()
            engine.search(query, limit=10)
            latencies.append(time.perf_counter() - started)
        stats = engine.stats()
        return {
            "benchmark": "synthetic-markdown-fts5-v1",
            "python": sys.version.split()[0],
            "sqlite": sqlite3.sqlite_version,
            "platform": platform.platform(),
            "files_requested": file_count,
            "files_indexed": first.indexed,
            "files_unchanged_second_scan": second.unchanged,
            "corpus_bytes": corpus_bytes,
            "indexing_seconds": round(indexing_seconds, 6),
            "indexing_files_per_second": round(first.indexed / indexing_seconds, 3)
            if indexing_seconds
            else None,
            "incremental_scan_seconds": round(incremental_seconds, 6),
            "search_queries": queries,
            "search_latency_seconds": [round(value, 6) for value in latencies],
            "search_latency_median_seconds": round(statistics.median(latencies), 6),
            "python_tracemalloc_peak_bytes_during_initial_index": peak_bytes,
            "index_database_bytes": Path(engine.database_path).stat().st_size,
            "indexed_files_in_stats": stats.files,
            "notes": "Synthetic small Markdown files; not an OCR, large-PDF, or every-hardware benchmark.",
        }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--files", type=int, default=1000)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    if args.files < 1 or args.files > 100_000:
        parser.error("--files must be between 1 and 100000")
    result = run(args.files)
    output = json.dumps(result, indent=2)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(output + "\n", encoding="utf-8")
    print(output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
