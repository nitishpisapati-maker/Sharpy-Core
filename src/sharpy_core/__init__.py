"""Privacy-first local file indexing and search."""

from sharpy_core.engine import Sharpy, default_database_path
from sharpy_core.models import DuplicateGroup, IndexErrorItem, IndexReport, IndexStats, SearchResult

__version__ = "0.1.0.dev0"
__all__ = [
    "Sharpy",
    "SearchResult",
    "IndexReport",
    "IndexErrorItem",
    "IndexStats",
    "DuplicateGroup",
    "default_database_path",
]
