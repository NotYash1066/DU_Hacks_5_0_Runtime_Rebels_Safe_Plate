# Safe Plate

Safe Plate is a food label intelligence app built with a FastAPI backend and a React/Vite frontend. It accepts manual text, structured ingredient lists, or product label images, then classifies ingredients, flags dietary conflicts, scores overall health impact, and stores a persistent scan history for a local profile.

## Implemented Now

- Canonical analysis contract: exactly one input source per request
- Persistent local profile with saved preferences and SQLite-backed scan history
- Image-first analysis pipeline:
  - ResNet50 ingredient model first
  - OCR fallback when model confidence is insufficient
  - Gemini enrichment for unknown ingredients when configured
- Unified ingredient payloads across analysis, history, and lookup endpoints
- Explicit frontend modes: Manual Text, Ingredient List, Image Scan
- Backend health reporting for database, OCR, model, and Gemini availability
- Docker and native local setup paths

## Degraded Behavior

- If Gemini is unavailable, unknown ingredients fall back to heuristics and the app adds warnings.
- If the ResNet50 model is unavailable, image scans fall back to OCR.
- If Tesseract is unavailable, backend OCR preview reports that state instead of crashing.

## Quickstart

### Native Local Setup

Backend:

```bash
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
python main.py
```

Frontend:

```bash
cd frontend
npm install
npm run dev
```

The frontend runs on `http://localhost:5173` and the backend runs on `http://localhost:8000`.

### Docker Setup

```bash
cp backend/.env.example backend/.env
docker compose up --build
```

The Docker frontend runs on `http://localhost:4173` and talks to the backend on `http://localhost:8000`.

## Public API

- `POST /api/analyze`
  - accepts exactly one of `text`, `ingredients`, or `image_base64`
  - accepts `user_preferences`
- `POST /api/ocr`
  - returns OCR preview text, confidence, parsed ingredients, and warnings
- `GET /api/history`
  - returns persisted scans with stable IDs and timestamps
- `GET /api/preferences`
  - returns saved local profile preferences
- `PUT /api/preferences`
  - updates saved local profile preferences
- `GET /api/ingredients/{ingredient}`
  - returns the unified ingredient schema
- `GET /health`
  - returns overall backend status and service availability

## Model Notes

The image analysis path uses a ResNet50-based ingredient predictor loaded from the repository’s local weight artifact. See [docs/MODEL.md](docs/MODEL.md) for architecture, artifact location, inference policy, and limitations.

## Repo Layout

```text
backend/       FastAPI app, persistence, OCR/model orchestration, tests
frontend/      React app, explicit submission modes, history/preferences UI
ingredient_test/  ResNet50 model artifact, vocab, and standalone inference script
docs/          Model notes and supporting project documentation
```
