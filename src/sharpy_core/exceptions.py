"""Public exceptions raised by Sharpy Core."""


class SharpyError(Exception):
    """Base class for expected Sharpy Core errors."""


class MissingDependencyError(SharpyError):
    """Raised when a parser's optional dependency is not installed."""


class UnsupportedFileError(SharpyError):
    """Raised when no parser is registered for a file extension."""


class IndexUnavailableError(SharpyError):
    """Raised when SQLite was built without FTS5 support."""
