# Browser search example

This small FastAPI app serves a local HTML search box and the optional Sharpy Core API. It indexes only `examples/sample_documents` by default. Run it from the repository root with:

```bash
python -m pip install -e '.[api]'
uvicorn examples.browser_search.app:app --host 127.0.0.1 --port 8765
```

Open `http://127.0.0.1:8765`. Keep it bound to `127.0.0.1`; the example has no login screen and is not designed for network exposure.
