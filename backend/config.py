from pathlib import Path

from pydantic_settings import BaseSettings

_BACKEND_DIR = Path(__file__).resolve().parent
_DEFAULT_DB = _BACKEND_DIR / "dnd_sim.db"


class Settings(BaseSettings):
    database_url: str = f"sqlite:///{_DEFAULT_DB.as_posix()}"
    debug: bool = True

    class Config:
        env_file = ".env"


settings = Settings()
