"""Run with: uvicorn examples.fastapi_app:app --host 127.0.0.1 --port 8765"""

import os
from pathlib import Path

from sharpy_core import Sharpy
from sharpy_core.integrations.fastapi import create_app

engine = Sharpy(Path.home() / ".sharpy-core" / "example.sqlite3")
folder = os.environ.get("SHARPY_DEMO_FOLDER")
if folder:
    engine.index(folder)

app = create_app(engine, api_key=os.environ.get("SHARPY_API_KEY"), allow_clear=False)
