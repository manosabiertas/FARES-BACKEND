# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

This is a FastAPI backend that integrates an OpenAI Assistant with Google Drive search functionality for Diego Fares content. The API provides chat capabilities with automatic citation extraction and Google Drive file search across specific folders.

## Architecture

**Core Components:**
- `main.py` - FastAPI application with CORS middleware and API endpoints
- `openai_service.py` - OpenAI Responses API integration (Assistants API was shut down on 2026-08-26) with citation processing
- `drive_service.py` - Google Drive API service for file search
- `json.json` - Reference data mapping filenames to download links (980 references)
- `calendario/` - Liturgical calendar CLI (`python -m calendario`): scrapes daily readings from the source of truth (aciprensa.com → now redirects to EWTN News) and builds `calendario/dist/ids.json` (date → contemplation IDs). See `calendario/README.md`

**Key Services:**
- **OpenAIService**: Manages chat threads, processes assistant responses, extracts citations with automatic numbering
- **DriveSearchService**: Handles Google Drive authentication and file search across multiple folders
- **SourceLinker**: Maps file citations to download links using reference data

## Development Commands

**Run the server:**
```bash
python main.py
# or
uvicorn main:app --host 127.0.0.1 --port 8000
```

**With Docker (docker-compose.yml + Makefile):**
```bash
docker compose build
docker compose up -d api                          # API on :8000 (.env mounted read-only, loaded by python-dotenv)
docker compose run --rm calendario <comando>      # calendar tools (profile "herramientas", not started by `up`)
make help                                         # list shortcuts (make up, make calendario-actualizar, ...)
```

**Liturgical calendar (calendario/):**
```bash
python -m calendario estado        # loaded date range, today's cycle/season
python -m calendario actualizar    # scrape new days until the last published one + rebuild ids.json
python -m calendario descargar DESDE [HASTA] [--forzar]
python -m calendario indice        # rebuild dist/ids.json
python -m calendario agrupar       # rebuild contemplaciones by ciclo / tiempo litúrgico
python -m calendario revisar [FECHA]
```
- A GitHub Actions workflow (`.github/workflows/calendario-actualizar.yml`) runs `actualizar` monthly (day 1) and commits new readings + `ids.json` to `main`, which triggers the Railway redeploy.
- Source publishes only up to the end of the current liturgical year; later dates return 200 with no readings (treated as "not published"). Update yearly around the 1st Sunday of Advent.
- Parser depends on EWTN HTML: `<h2>` title + `span.scripture-ref` citation + `<p>` with `<sup>` verse number. No liturgical color is published (`"color": null`).
- `.env` must stay parseable by Docker Compose (it reads it for interpolation): properly quoted values, no stray quotes (e.g. `GOOGLE_SERVICE_ACCOUNT_JSON='{...}'`).

**Install dependencies:**
```bash
pip install -r requirements.txt
```

**File management scripts (in crud-openai/ directory):**
```bash
# List all files in OpenAI vector store
python crud-openai/listar_archivos.py

# Upload files to vector store
python crud-openai/cargar_archivos.py

# Delete all files from vector store
python crud-openai/borrar_archivos.py
```

## Configuration

**Required environment variables (.env):**
- `OPENAI_API_KEY` - OpenAI API key
- `PROMPT_ID` - OpenAI dashboard prompt (created from the old Assistant), or alternatively:
- `OPENAI_MODEL` + `VECTOR_STORE_ID` (+ optional `OPENAI_INSTRUCTIONS`) - direct Responses API config
- `GOOGLE_DRIVE_*_ID` - Google Drive folder IDs for different content categories

**Google Drive folder mapping:**
- `articulos` - Articles folder
- `audios` - Audio files folder
- `contemplaciones` - Contemplations folder
- `libros` - Books folder
- `videos` - Videos folder

## API Endpoints

- `POST /ask` - Chat with OpenAI Assistant (returns citations)
- `POST /search-drive` - Search Google Drive files by folder
- `GET /calendario/semana?fecha=AAAA-MM-DD` - Contemplations for the Sunday–Saturday week containing the date (from `calendario/dist/ids.json` + `calendario/data/contemplaciones.json`, re-read when the files change); used by the frontend's liturgical calendar
- `GET /health` - Service health check

## Key Implementation Details

- Citation system uses file annotations from OpenAI and maps them to download links
- Google Drive search supports both specific folder and global search
- Conversation continuity uses OpenAI Conversations; the `thread_id` field in `/ask` carries the `conv_...` id (legacy `thread_...` ids start a new conversation)
- Reference data in json.json provides O(1) lookup for download links
- CORS enabled for all origins