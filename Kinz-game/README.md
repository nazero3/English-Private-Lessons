# Kinz Arcade

Sibling learning game for [english-tutor-react](../english-tutor-react). Teachers assign a post-lesson mission; students play only with an access code.

**v1 play shell** is React (arcade cabinet UI). Pedagogy loop (mistakes → Practice Lab → restart) is server-enforced. A Phaser booth layer can wrap the same APIs later without changing grading.

## Local demo (no Docker)

```bash
# API — port 8001
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
export PYTHONPATH=.
uvicorn app.main:app --reload --port 8001

# Web — port 5174 (proxies API)
cd frontend
npm install
npm run dev
```

Open http://127.0.0.1:5174 and enter demo code **`KINZDEMO`**.

Placement test code **`KINZ-PLACEMENT`** opens the adult English papers (grammar, vocabulary, and reading). Listening is not included. The player can go back or skip, and the mark and estimated level appear only at the end. Entering the code again starts a new sitting.

## Teacher bridge

`POST /internal/missions` with header `X-Service-Token: <SERVICE_TOKEN>`:

```json
{
  "focus": "grammar",
  "theme": "Present simple",
  "unit_label": "Unit 4",
  "student_display_name": "Sara",
  "session_id": "…",
  "items": [
    { "type": "mcq", "prompt": "She ___ here.", "options": ["go", "goes"], "correct": 1 }
  ]
}
```

Returns `{ mission_id, code, play_url_path, … }`.

## Player loop (path combat)

1. Redeem code → walk a path  
2. Each node is an **enemy** — defeat it with a correct answer  
3. Wrong answer = lose **1 soul** (you start with 3)  
4. At **0 souls** you fall → **revive exercise** → earn 1 soul → face the same foe again  
5. Clear the path → results; post-run Practice Lab still gates a full restart if there were mistakes  

## Tests

```bash
cd backend
source .venv/bin/activate
export PYTHONPATH=.
pytest -q
```

## Compose

```bash
docker compose up --build
```

API `:8001`, web `:5174`.
