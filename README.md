# MiniURL

A tiny Bitly-like URL shortener that runs locally.

## Features

- Shorten URLs
- Redirect by short code
- Click counter
- QR code per short URL
- Optional expiry (days)

## Run locally (no Docker)

From this `miniurl/` folder:

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

Open http://localhost:8000

## Run with Docker

From this `miniurl/` folder:

```bash
docker build -t miniurl .
docker run --rm -p 8000:8000 miniurl
```

Open http://localhost:8000

### Persist the SQLite DB (optional)

```bash
mkdir -p data
docker run --rm -p 8000:8000 -e MINIURL_DB_PATH=/data/miniurl.db -v "$PWD/data:/data" miniurl
```
