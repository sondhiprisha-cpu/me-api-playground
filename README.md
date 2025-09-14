# Me-API Playground (Track A – Predusk Technology)

Backend: FastAPI + SQLite · Frontend: HTML/JS · CORS enabled · API-key for write ops

## Run (Local)
```
python -m venv venv
venv\Scripts\activate
pip install -r backend\requirements.txt
python -m backend.seed
uvicorn backend.app:app --reload --host 0.0.0.0 --port 8000
```
Frontend:
```
cd frontend
python -m http.server 5500
# open http://127.0.0.1:5500
```

## Endpoints
- GET /health
- GET /profile, PUT /profile (requires header: X-API-Key)
- GET /projects?skill=python
- GET /skills/top
- GET /search?q=...
- GET /work, POST /work (requires header: X-API-Key)
