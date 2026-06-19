# D&D Combat Simulator

A full-stack D&D 5E combat simulation web app.

## Quick Start

### Backend

```bash
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn main:app --reload
```

The API will be available at http://localhost:8000  
Interactive API docs: http://localhost:8000/docs

### Frontend

```bash
cd frontend
npm install
npm run dev
```

The app will be available at http://localhost:5173

---

## Features

- **Creatures**: Full D&D 5E player character sheets and monster stat blocks
- **Maps**: Canvas-based grid editor with blocking objects and difficult terrain
- **Encounters**: Place creatures on maps with team assignments
- **Combat Simulation**: Seeded, reproducible combat runs with three AI modes:
  - **Simple** — creatures automatically attack the nearest/lowest-HP enemy
  - **Full 5E** — sophisticated decision-making including spells, class features, multi-attack, and flee logic
  - **Manual** — you provide each creature's action via JSON; AI mode can be switched mid-run
- **Turn-by-turn log** with a round scrubber and live grid visualization

## Configuration

Copy `.env.example` to `.env` to override defaults:

```
DATABASE_URL=sqlite:///./backend/dnd_sim.db
DEBUG=true
```

For PostgreSQL (production/Docker):
```
DATABASE_URL=postgresql://user:password@host:5432/dnd_sim
```
