# PDF Merger

A lightweight, self-contained web application to merge multiple PDF files into one. Built with **FastAPI** (Python) and a single-file plain HTML/JS frontend.

---

## Features

- **Drag & drop** or browse to upload multiple PDFs
- **Reorder** files by dragging them in the list (merge order = display order)
- **Remove** individual files before merging
- **Merge** all PDFs with a single click — result auto-downloads as `merged.pdf`
- **Error handling** for invalid files and server errors
- **Reset** to start a fresh session
- No database, no authentication, no data stored — fully stateless

---

## Quick Start (Docker — recommended)

```bash
# From the project root (pdf-merger/)
docker compose up --build
```

Open **http://localhost:8000** in your browser.

---

## Quick Start (Local Python)

```bash
# Create and activate a virtual environment
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate

# Install dependencies
pip install -r backend/requirements.txt

# Run the server
uvicorn backend.main:app --reload --port 8000
```

Open **http://localhost:8000** in your browser.

---

## Project Structure

```
pdf-merger/
├── backend/
│   ├── main.py              # FastAPI app — /merge endpoint + static file serving
│   ├── requirements.txt     # Python dependencies
│   ├── Dockerfile           # (reference — root Dockerfile is used by Compose)
│   └── .dockerignore
├── frontend/
│   └── index.html           # Single-file frontend (HTML + CSS + JS)
├── Dockerfile               # Root Dockerfile (used by docker-compose.yml)
├── .dockerignore
├── docker-compose.yml
└── README.md
```

---

## API

### `POST /merge`

Accepts a `multipart/form-data` request with one or more `files` fields.

| Parameter | Type | Description |
|-----------|------|-------------|
| `files`   | `UploadFile[]` | 2–50 PDF files to merge (in order) |

**Returns:** `application/pdf` binary stream with header `Content-Disposition: attachment; filename="merged.pdf"`

**Error responses:**

| Status | Condition |
|--------|-----------|
| 400    | Fewer than 2 files provided |
| 413    | Total upload exceeds 200 MB |
| 422    | A file is not a valid PDF or is corrupted |
| 500    | Merge failed unexpectedly |

### `GET /health`

Returns `{"status": "ok"}` — used by Docker healthcheck.

---

## Configuration

All configuration is via environment variables (none required for local use):

| Variable | Default | Description |
|----------|---------|-------------|
| `PORT`   | `8000`  | Listening port (set in `CMD` in Dockerfile) |

---

## Tech Stack

| Layer | Technology |
|-------|-----------|
| Backend | Python 3.12, FastAPI, uvicorn |
| PDF engine | pypdf 4.x |
| Frontend | Plain HTML5 + CSS + vanilla JS (no build step) |
| Container | Docker, Docker Compose |

---

## Limits

- Minimum 2 files, maximum 50 files per merge
- Maximum 200 MB total upload size
- All files must be valid, non-encrypted PDFs
