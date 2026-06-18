from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    database_url: str = "sqlite:///./dnd_sim.db"
    debug: bool = True

    class Config:
        env_file = ".env"


settings = Settings()
