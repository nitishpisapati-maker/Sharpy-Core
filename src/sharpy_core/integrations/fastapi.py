"""Optional FastAPI adapter. Bind to localhost and add your own network controls."""

import hmac
from datetime import datetime

from sharpy_core.engine import Sharpy


def create_app(engine: Sharpy, *, api_key: str | None = None, allow_clear: bool = False):
    """Create a small API around an existing engine.

    No server is started automatically. Callers should bind to ``127.0.0.1``
    unless they have added authentication, TLS, and an explicit access policy.
    """
    try:
        from fastapi import Depends, FastAPI, Header, HTTPException
        from pydantic import BaseModel, Field
    except ImportError as exc:
        from sharpy_core.exceptions import MissingDependencyError

        raise MissingDependencyError("FastAPI support needs pip install sharpy-core[api]") from exc

    class SearchBody(BaseModel):
        query: str = Field(min_length=1, max_length=2000)
        limit: int = Field(default=10, ge=1, le=100)
        folder: str | None = None
        extensions: list[str] = Field(default_factory=list)
        modified_after: datetime | None = None
        modified_before: datetime | None = None

    class IndexBody(BaseModel):
        path: str = Field(min_length=1, max_length=4096)
        recursive: bool = True

    app = FastAPI(title="Sharpy Core", version="0.1.0", description="Local file indexing and search API")

    key_header = Header(default=None)

    def authorize(x_sharpy_key=key_header) -> None:
        if api_key and not hmac.compare_digest(api_key, x_sharpy_key or ""):
            raise HTTPException(status_code=401, detail="Invalid API key")

    @app.get("/health")
    def health():
        return {"ok": True}

    @app.post("/index", dependencies=[Depends(authorize)])
    def index(body: IndexBody):
        try:
            report = engine.index(body.path, recursive=body.recursive)
        except (OSError, NotADirectoryError) as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        return {
            "root": report.root,
            "discovered": report.discovered,
            "indexed": report.indexed,
            "unchanged": report.unchanged,
            "skipped": report.skipped,
            "removed": report.removed,
            "errors": [
                item.__dict__
                if hasattr(item, "__dict__")
                else {"path": item.path, "stage": item.stage, "message": item.message}
                for item in report.errors
            ],
        }

    @app.post("/search", dependencies=[Depends(authorize)])
    def search(body: SearchBody):
        results = engine.search(
            body.query,
            limit=body.limit,
            folder=body.folder,
            extensions=body.extensions,
            modified_after=body.modified_after,
            modified_before=body.modified_before,
        )
        return {
            "results": [
                {
                    "path": item.path,
                    "filename": item.filename,
                    "extension": item.extension,
                    "size_bytes": item.size_bytes,
                    "modified_at": item.modified_at.isoformat(),
                    "score": item.score,
                    "snippet": item.snippet,
                    "matched_terms": item.matched_terms,
                    "search_method": item.search_method,
                }
                for item in results
            ],
            "warnings": engine.last_warnings,
        }

    @app.get("/stats", dependencies=[Depends(authorize)])
    def stats():
        value = engine.stats()
        return {
            "files": value.files,
            "roots": value.roots,
            "total_bytes": value.total_bytes,
            "embedded_files": value.embedded_files,
        }

    @app.post("/clear", dependencies=[Depends(authorize)])
    def clear():
        if not allow_clear:
            raise HTTPException(status_code=403, detail="Index clearing is disabled for this API instance")
        engine.clear()
        return {"cleared": True}

    return app
