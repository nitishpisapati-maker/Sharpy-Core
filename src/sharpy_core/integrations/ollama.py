"""Optional local Ollama embedding integration. No remote host is allowed by default."""

from __future__ import annotations

import json
from collections.abc import Sequence
from urllib.error import URLError
from urllib.parse import urlparse
from urllib.request import Request, urlopen

from sharpy_core.exceptions import SharpyError


class OllamaError(SharpyError):
    """Raised when the local Ollama embedding endpoint fails."""


class OllamaEmbeddings:
    """Generate embeddings through Ollama's ``/api/embed`` endpoint.

    ``base_url`` must resolve to localhost unless ``allow_remote=True`` is
    explicitly provided. Sharpy Core never contacts Ollama unless this class
    is configured by the application using it.
    """

    def __init__(
        self,
        model: str = "nomic-embed-text",
        *,
        base_url: str = "http://127.0.0.1:11434",
        timeout: float = 30.0,
        allow_remote: bool = False,
    ) -> None:
        host = (urlparse(base_url).hostname or "").lower()
        if host not in {"localhost", "127.0.0.1", "::1"} and not allow_remote:
            raise ValueError(
                "Remote embedding hosts require allow_remote=True; document text would leave this computer."
            )
        if not model.strip():
            raise ValueError("model must not be empty")
        self.model = model.strip()
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout

    def embed(self, texts: Sequence[str]) -> list[tuple[float, ...]]:
        if not texts:
            return []
        body = json.dumps({"model": self.model, "input": list(texts)}).encode("utf-8")
        request = Request(
            f"{self.base_url}/api/embed",
            data=body,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urlopen(request, timeout=self.timeout) as response:
                payload = json.loads(response.read().decode("utf-8"))
        except (OSError, URLError, TimeoutError, json.JSONDecodeError) as exc:
            raise OllamaError(f"Ollama embedding request failed: {exc}") from exc
        vectors = payload.get("embeddings")
        if not isinstance(vectors, list) or len(vectors) != len(texts):
            raise OllamaError("Ollama returned an unexpected embedding response")
        try:
            return [tuple(float(value) for value in vector) for vector in vectors]
        except (TypeError, ValueError) as exc:
            raise OllamaError("Ollama returned a malformed embedding vector") from exc
