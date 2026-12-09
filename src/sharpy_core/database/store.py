"""SQLite persistence and full-text search using the standard-library driver."""

from __future__ import annotations

import sqlite3
import struct
from collections.abc import Iterator, Sequence
from contextlib import contextmanager
from pathlib import Path
from typing import Any

from sharpy_core.exceptions import IndexUnavailableError
from sharpy_core.models import DuplicateGroup, IndexStats


class SQLiteStore:
    """Small local index. Every operation opens its own short-lived connection."""

    def __init__(self, path: str | Path) -> None:
        self.path = str(path)
        if self.path != ":memory:":
            Path(self.path).expanduser().parent.mkdir(parents=True, exist_ok=True)
        self._initialize()

    @contextmanager
    def _connection(self) -> Iterator[sqlite3.Connection]:
        connection = sqlite3.connect(self.path, timeout=15)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        try:
            yield connection
            connection.commit()
        except Exception:
            connection.rollback()
            raise
        finally:
            connection.close()

    def _initialize(self) -> None:
        try:
            with self._connection() as db:
                db.execute("PRAGMA journal_mode = WAL")
                db.executescript(
                    """
                    CREATE TABLE IF NOT EXISTS roots (
                        path TEXT PRIMARY KEY
                    );
                    CREATE TABLE IF NOT EXISTS files (
                        id INTEGER PRIMARY KEY,
                        path TEXT NOT NULL UNIQUE,
                        filename TEXT NOT NULL,
                        extension TEXT NOT NULL,
                        size_bytes INTEGER NOT NULL,
                        mtime_ns INTEGER NOT NULL,
                        modified_ns INTEGER NOT NULL,
                        sha256 TEXT NOT NULL,
                        content TEXT NOT NULL,
                        indexed_at TEXT NOT NULL,
                        status TEXT NOT NULL DEFAULT 'indexed',
                        duplicate_of TEXT
                    );
                    CREATE INDEX IF NOT EXISTS files_sha256_idx ON files(sha256);
                    CREATE INDEX IF NOT EXISTS files_extension_idx ON files(extension);
                    CREATE TABLE IF NOT EXISTS root_files (
                        root_path TEXT NOT NULL REFERENCES roots(path) ON DELETE CASCADE,
                        file_path TEXT NOT NULL REFERENCES files(path) ON DELETE CASCADE,
                        PRIMARY KEY(root_path, file_path)
                    );
                    CREATE TABLE IF NOT EXISTS embeddings (
                        file_id INTEGER PRIMARY KEY REFERENCES files(id) ON DELETE CASCADE,
                        model TEXT NOT NULL,
                        dimensions INTEGER NOT NULL,
                        vector BLOB NOT NULL
                    );
                    """
                )
                db.execute(
                    "CREATE VIRTUAL TABLE IF NOT EXISTS files_fts USING "
                    "fts5(filename, path UNINDEXED, content, tokenize='unicode61 remove_diacritics 2')"
                )
        except sqlite3.OperationalError as exc:
            if "fts5" in str(exc).lower() or "no such module" in str(exc).lower():
                raise IndexUnavailableError("This Python SQLite build has no FTS5 support.") from exc
            raise

    def get_file(self, path: str) -> sqlite3.Row | None:
        with self._connection() as db:
            return db.execute("SELECT * FROM files WHERE path = ?", (path,)).fetchone()

    def add_root(self, root: str) -> None:
        with self._connection() as db:
            db.execute("INSERT OR IGNORE INTO roots(path) VALUES (?)", (root,))

    def associate(self, root: str, path: str) -> None:
        with self._connection() as db:
            db.execute("INSERT OR IGNORE INTO root_files(root_path, file_path) VALUES (?, ?)", (root, path))

    def upsert_file(
        self,
        *,
        path: str,
        filename: str,
        extension: str,
        size_bytes: int,
        mtime_ns: int,
        modified_ns: int,
        sha256: str,
        content: str,
        indexed_at: str,
        status: str = "indexed",
    ) -> int:
        with self._connection() as db:
            existing = db.execute("SELECT id, sha256 FROM files WHERE path = ?", (path,)).fetchone()
            if existing:
                file_id = int(existing["id"])
                old_sha256 = str(existing["sha256"])
                db.execute("DELETE FROM files_fts WHERE rowid = ?", (file_id,))
                db.execute("DELETE FROM embeddings WHERE file_id = ?", (file_id,))
                db.execute(
                    "UPDATE files SET filename=?, extension=?, size_bytes=?, mtime_ns=?, modified_ns=?, "
                    "sha256=?, content=?, indexed_at=?, status=? WHERE id=?",
                    (
                        filename,
                        extension,
                        size_bytes,
                        mtime_ns,
                        modified_ns,
                        sha256,
                        content,
                        indexed_at,
                        status,
                        file_id,
                    ),
                )
            else:
                old_sha256 = ""
                cursor = db.execute(
                    "INSERT INTO files(path, filename, extension, size_bytes, mtime_ns, modified_ns, "
                    "sha256, content, indexed_at, status) "
                    "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                    (
                        path,
                        filename,
                        extension,
                        size_bytes,
                        mtime_ns,
                        modified_ns,
                        sha256,
                        content,
                        indexed_at,
                        status,
                    ),
                )
                if cursor.lastrowid is None:
                    raise RuntimeError("SQLite did not return an id for the new indexed file")
                file_id = int(cursor.lastrowid)
            if content and status == "indexed":
                db.execute(
                    "INSERT INTO files_fts(rowid, filename, path, content) VALUES (?, ?, ?, ?)",
                    (file_id, filename, path, content),
                )
            if old_sha256 and old_sha256 != sha256:
                self._refresh_duplicate_group(db, old_sha256)
            self._refresh_duplicate_group(db, sha256)
            return file_id

    def invalidate(self, path: str) -> None:
        """Remove stale searchable text and embeddings after a failed reread."""
        with self._connection() as db:
            row = db.execute("SELECT id, sha256 FROM files WHERE path=?", (path,)).fetchone()
            if not row:
                return
            db.execute("DELETE FROM files_fts WHERE rowid=?", (row["id"],))
            db.execute("DELETE FROM embeddings WHERE file_id=?", (row["id"],))
            db.execute("UPDATE files SET content='', status='error' WHERE id=?", (row["id"],))
            self._refresh_duplicate_group(db, row["sha256"])

    @staticmethod
    def _refresh_duplicate_group(db: sqlite3.Connection, sha256: str) -> None:
        rows = db.execute(
            "SELECT path FROM files WHERE sha256=? AND status='indexed' ORDER BY path", (sha256,)
        ).fetchall()
        canonical = rows[0]["path"] if rows else None
        db.execute("UPDATE files SET duplicate_of=NULL WHERE sha256=?", (sha256,))
        if canonical and len(rows) > 1:
            db.executemany(
                "UPDATE files SET duplicate_of=? WHERE path=?",
                [(canonical, row["path"]) for row in rows[1:]],
            )

    def set_embedding(self, path: str, model: str, vector: Sequence[float]) -> None:
        payload = struct.pack(f"<{len(vector)}f", *vector)
        with self._connection() as db:
            row = db.execute("SELECT id FROM files WHERE path=?", (path,)).fetchone()
            if row is None:
                return
            db.execute(
                "INSERT INTO embeddings(file_id, model, dimensions, vector) VALUES (?, ?, ?, ?) "
                "ON CONFLICT(file_id) DO UPDATE SET model=excluded.model, "
                "dimensions=excluded.dimensions, vector=excluded.vector",
                (row["id"], model, len(vector), payload),
            )

    def get_embeddings(self, model: str) -> list[dict[str, Any]]:
        with self._connection() as db:
            rows = db.execute(
                "SELECT f.id, f.path, f.filename, f.extension, f.size_bytes, f.modified_ns, "
                "substr(f.content,1,4000) AS content_preview, f.duplicate_of, "
                "e.dimensions, e.vector FROM embeddings e JOIN files f ON f.id=e.file_id "
                "WHERE e.model=? AND f.status='indexed'",
                (model,),
            ).fetchall()
        output: list[dict[str, Any]] = []
        for row in rows:
            dimensions = int(row["dimensions"])
            values = struct.unpack(f"<{dimensions}f", row["vector"])
            output.append({**dict(row), "vector_values": values})
        return output

    def delete_embedding(self, path: str) -> None:
        with self._connection() as db:
            db.execute("DELETE FROM embeddings WHERE file_id=(SELECT id FROM files WHERE path=?)", (path,))

    def remove_stale(self, root: str, seen_paths: set[str]) -> int:
        with self._connection() as db:
            rows = db.execute("SELECT file_path FROM root_files WHERE root_path=?", (root,)).fetchall()
            stale = [row["file_path"] for row in rows if row["file_path"] not in seen_paths]
            if not stale:
                return 0
            db.executemany(
                "DELETE FROM root_files WHERE root_path=? AND file_path=?", [(root, path) for path in stale]
            )
            for path in stale:
                if not Path(path).exists():
                    db.execute("DELETE FROM root_files WHERE file_path=?", (path,))
                remaining = db.execute(
                    "SELECT 1 FROM root_files WHERE file_path=? LIMIT 1", (path,)
                ).fetchone()
                if remaining is None:
                    row = db.execute("SELECT id, sha256 FROM files WHERE path=?", (path,)).fetchone()
                    if row:
                        db.execute("DELETE FROM files_fts WHERE rowid=?", (row["id"],))
                        db.execute("DELETE FROM files WHERE id=?", (row["id"],))
                        self._refresh_duplicate_group(db, row["sha256"])
            return len(stale)

    def search_fts(
        self,
        match_query: str,
        *,
        limit: int,
        folder: str | None = None,
        extensions: tuple[str, ...] = (),
        modified_after_ns: int | None = None,
        modified_before_ns: int | None = None,
    ) -> list[dict[str, Any]]:
        where = ["files_fts MATCH ?", "f.status='indexed'"]
        params: list[Any] = [match_query]
        if folder:
            folder = folder.rstrip("/\\")
            where.append("(f.path=? OR (substr(f.path,1,?)=? AND substr(f.path,?,1) IN ('/', '\\'))) ")
            params.extend([folder, len(folder), folder, len(folder) + 1])
        if extensions:
            marks = ",".join("?" for _ in extensions)
            where.append(f"f.extension IN ({marks})")
            params.extend(extensions)
        if modified_after_ns is not None:
            where.append("f.modified_ns>=?")
            params.append(modified_after_ns)
        if modified_before_ns is not None:
            where.append("f.modified_ns<=?")
            params.append(modified_before_ns)
        params.append(limit)
        sql = (
            "SELECT f.id, f.path, f.filename, f.extension, f.size_bytes, f.modified_ns, f.duplicate_of, "
            "bm25(files_fts, 8.0, 0.0, 1.0) AS rank, snippet(files_fts, 2, '[', ']', ' … ', 18) AS snippet "
            "FROM files_fts JOIN files f ON f.id=files_fts.rowid WHERE "
            + " AND ".join(where)
            + " ORDER BY rank ASC LIMIT ?"
        )
        with self._connection() as db:
            rows = db.execute(sql, params).fetchall()
        return [dict(row) for row in rows]

    def files_for_semantic_search(
        self,
        *,
        folder: str | None = None,
        extensions: tuple[str, ...] = (),
        modified_after_ns: int | None = None,
        modified_before_ns: int | None = None,
        model: str,
    ) -> list[dict[str, Any]]:
        conditions = ["e.model=?", "f.status='indexed'"]
        params: list[Any] = [model]
        if folder:
            folder = folder.rstrip("/\\")
            conditions.append("(f.path=? OR (substr(f.path,1,?)=? AND substr(f.path,?,1) IN ('/', '\\'))) ")
            params.extend([folder, len(folder), folder, len(folder) + 1])
        if extensions:
            conditions.append("f.extension IN (" + ",".join("?" for _ in extensions) + ")")
            params.extend(extensions)
        if modified_after_ns is not None:
            conditions.append("f.modified_ns>=?")
            params.append(modified_after_ns)
        if modified_before_ns is not None:
            conditions.append("f.modified_ns<=?")
            params.append(modified_before_ns)
        sql = (
            "SELECT f.id, f.path, f.filename, f.extension, f.size_bytes, f.modified_ns, "
            "substr(f.content,1,4000) AS content_preview, f.duplicate_of, "
            "e.dimensions, e.vector FROM embeddings e JOIN files f ON f.id=e.file_id WHERE "
            + " AND ".join(conditions)
        )
        with self._connection() as db:
            rows = db.execute(sql, params).fetchall()
        output: list[dict[str, Any]] = []
        for row in rows:
            item = dict(row)
            dimensions = int(item["dimensions"])
            item["vector_values"] = struct.unpack(f"<{dimensions}f", item["vector"])
            output.append(item)
        return output

    def get_file_content(self, path: str) -> str | None:
        with self._connection() as db:
            row = db.execute(
                "SELECT content FROM files WHERE path=? AND status='indexed'", (path,)
            ).fetchone()
            return str(row["content"]) if row else None

    def stats(self) -> IndexStats:
        with self._connection() as db:
            row = db.execute(
                "SELECT COUNT(*) AS files, COALESCE(SUM(size_bytes),0) AS bytes "
                "FROM files WHERE status='indexed'"
            ).fetchone()
            roots = db.execute("SELECT COUNT(*) FROM roots").fetchone()[0]
            embedded = db.execute("SELECT COUNT(*) FROM embeddings").fetchone()[0]
        return IndexStats(int(row["files"]), int(roots), int(row["bytes"]), int(embedded))

    def duplicates(self) -> list[DuplicateGroup]:
        with self._connection() as db:
            rows = db.execute(
                "SELECT sha256, GROUP_CONCAT(path, char(10)) AS paths, MIN(size_bytes) AS size_bytes "
                "FROM files WHERE status='indexed' GROUP BY sha256 HAVING COUNT(*)>1 ORDER BY sha256"
            ).fetchall()
        return [
            DuplicateGroup(row["sha256"], tuple(row["paths"].split("\n")), int(row["size_bytes"]))
            for row in rows
        ]

    def clear(self) -> None:
        with self._connection() as db:
            db.execute("DELETE FROM files_fts")
            db.execute("DELETE FROM embeddings")
            db.execute("DELETE FROM root_files")
            db.execute("DELETE FROM files")
            db.execute("DELETE FROM roots")

    def close(self) -> None:
        """Compatibility no-op; connections are not held open."""
