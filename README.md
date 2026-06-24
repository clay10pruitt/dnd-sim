# D&D Combat Simulator

[![CI](https://github.com/clay10pruitt/dnd-sim/actions/workflows/ci.yml/badge.svg)](https://github.com/clay10pruitt/dnd-sim/actions/workflows/ci.yml)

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

### Tests

```bash
cd backend
source .venv/bin/activate
pip install -r requirements-dev.txt
pytest
```

---

## Features

- **Creatures**: Full D&D 5E player character sheets and monster stat blocks
- **Maps**: Canvas-based grid editor with blocking objects and difficult terrain
- **Encounters**: Place creatures on maps with team assignments
- **Combat Simulation**: Seeded, reproducible combat runs with two AI difficulties:
  - **Simple** (difficulty 1) — move toward target, attack, bonus action
  - **Tactical** (difficulty 2) — threat-based targeting, spells, class features, flanking, survivability-aware movement
- **Turn-by-turn log** with a round scrubber and live grid visualization

## Configuration

Copy `backend/.env.example` to `backend/.env` when running uvicorn from the `backend/` directory:

```
DATABASE_URL=sqlite:///./dnd_sim.db
DEBUG=true
```

For PostgreSQL (production/Docker):
```
DATABASE_URL=postgresql://user:password@host:5432/dnd_sim
```
