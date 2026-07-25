"""Configuration de l'application, lue depuis l'environnement."""

from __future__ import annotations

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Paramètres d'exécution.

    Les origines autorisées sont configurables : l'URL du frontend
    déployé n'est pas connue au moment du développement.
    """

    app_name: str = "Connect4 Arena API"
    cors_origins: list[str] = ["http://localhost:5173", "http://127.0.0.1:5173"]
    max_time_limit: float = 5.0

    class Config:
        env_file = ".env"


settings = Settings()