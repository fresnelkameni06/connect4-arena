"""Point d'entrée de l'API.

Lancement en développement :

    uvicorn app.main:app --reload

La documentation interactive est alors disponible sur /docs.
"""

from __future__ import annotations

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import ai, game, health
from app.config import settings

app = FastAPI(
    title=settings.app_name,
    description=(
        "Moteur de Puissance 4 sur grille 6x12 et agents de recherche "
        "adversariale. L'API est sans état : chaque requête décrit la "
        "partie par la suite des coups joués."
    ),
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)

app.include_router(health.router)
app.include_router(game.router)
app.include_router(ai.router)

if __name__ == "__main__":
    import os
    import uvicorn

    # Render impose le port via $PORT ; 8000 par défaut en local.
    port = int(os.environ.get("PORT", 8000))
    uvicorn.run("app.main:app", host="0.0.0.0", port=port)