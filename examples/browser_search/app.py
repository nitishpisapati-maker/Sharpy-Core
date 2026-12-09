"""Local-only browser demo over synthetic sample documents."""

from pathlib import Path
from tempfile import gettempdir

from fastapi.responses import HTMLResponse

from sharpy_core import Sharpy
from sharpy_core.integrations.fastapi import create_app

ROOT = Path(__file__).resolve().parents[2]
engine = Sharpy(Path(gettempdir()) / "sharpy-core-browser-example.sqlite3")
engine.index(ROOT / "examples" / "sample_documents")
app = create_app(engine)


@app.get("/", response_class=HTMLResponse)
def home():
    return """<!doctype html>
<html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width">
<title>Sharpy Core local search</title>
<style>
body {
  font: 16px system-ui;
  max-width: 760px;
  margin: 4rem auto;
  padding: 0 1rem;
  color: #173b2d;
  background: #f5f8f3;
}
input, button { font: inherit; padding: .7rem; border: 1px solid #9cb5a3; border-radius: .5rem; }
input { width: min(70%, 32rem); }
button { background: #174b37; color: white; }
li { margin: 1.2rem 0; }
.snippet { color: #496052; }
</style>
<h1>Sharpy Core</h1><p>This demo searches bundled synthetic sample documents on this computer.</p>
<form id="form">
  <input id="query" placeholder="Describe the file" required>
  <button>Search</button>
</form>
<ol id="results"></ol>
<script>
document.querySelector('#form').addEventListener('submit', async event => {
  event.preventDefault();
  const query = document.querySelector('#query').value;
  const response = await fetch('/search', {
    method: 'POST',
    headers: {'content-type': 'application/json'},
    body: JSON.stringify({query, limit: 10})
  });
  const data = await response.json();
  const results = document.querySelector('#results');
  results.replaceChildren(...data.results.map(item => {
    const entry = document.createElement('li');
    const filename = document.createElement('b');
    const snippet = document.createElement('div');
    filename.textContent = item.filename;
    snippet.className = 'snippet';
    snippet.textContent = item.snippet;
    entry.append(filename, snippet);
    return entry;
  }));
  if (!data.results.length) results.textContent = 'No matches';
});
</script>
</html>"""
