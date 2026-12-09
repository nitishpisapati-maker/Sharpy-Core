from pathlib import Path

import pytest

from sharpy_core import Sharpy


@pytest.fixture
def engine(tmp_path: Path) -> Sharpy:
    return Sharpy(tmp_path / "index.sqlite3")
