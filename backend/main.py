import logging
import sys

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from config import settings
from database import Base, engine
import models  # ensure all models are registered before create_all
from api.creatures import router as creatures_router
from api.maps import router as maps_router
from api.encounters import router as encounters_router

# ---------------------------------------------------------------------------
# Logging
# ---------------------------------------------------------------------------
logging.basicConfig(
    level=logging.DEBUG if settings.debug else logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    handlers=[logging.StreamHandler(sys.stdout)],
)
logger = logging.getLogger(__name__)

# Create all tables on startup (fine for prototyping; use Alembic for migrations)
Base.metadata.create_all(bind=engine)
logger.info("Database tables ensured.")

app = FastAPI(
    title="D&D Combat Simulator",
    description="Simulate D&D 5E combat with player characters, monsters, and custom maps.",
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],  # Vite dev server
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(creatures_router, prefix="/api")
app.include_router(maps_router, prefix="/api")
app.include_router(encounters_router, prefix="/api")


@app.get("/api/health")
def health():
    return {"status": "ok"}
