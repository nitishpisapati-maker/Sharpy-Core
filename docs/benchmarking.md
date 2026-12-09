# Benchmarking

The benchmark uses generated plain-text files with fixed-size synthetic content. It measures end-to-end initial indexing, incremental re-indexing of an unchanged tree, and warmed FTS5 queries. It records Python/SQLite/platform information, file count, corpus bytes, elapsed time, throughput, peak Python allocation, and per-query latencies.

Run it from the repository root:

```bash
python benchmarks/benchmark.py --files 1000 --output benchmarks/results/local-run.json
```

Numbers depend on storage, antivirus, Python build, and operating system. The benchmark does not represent OCR, large PDFs, cloud-synced folders, or every user's hardware. Never compare results from different machines without recording their environment. No benchmark should be presented as an indexing-time guarantee.

## Recorded local baseline

The checked-in `benchmarks/results/synthetic-windows-python311-20261209.json`
was recorded on Windows 10 with Python 3.11.4 and SQLite 3.42.0, using 1,000
generated Markdown files (about 634 KB total). Initial indexing took 16.87 s,
an unchanged second scan took 5.09 s, and median latency across five lexical
queries was 6.60 ms. These are measurements from one machine and a synthetic
small-file corpus. They do not establish OCR speed, semantic-search speed, or
performance on a real Downloads folder.
