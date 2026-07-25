"""Modèles d'échange relatifs aux agents."""

from __future__ import annotations

from pydantic import BaseModel, Field


class AgentInfo(BaseModel):
    """Description d'un agent, destinée aux menus du client."""

    name: str
    label: str
    description: str
    honours_time_limit: bool


class MoveRequest(BaseModel):
    """Demande de coup adressée à un agent."""

    moves: list[int] = Field(default_factory=list)
    agent: str = Field(description="Identifiant de l'agent, cf. GET /api/agents.")
    difficulty: str | None = Field(
        default=None, description="easy, medium, hard ou expert."
    )
    time_limit: float | None = Field(
        default=None, ge=0.05, le=5.0, description="Budget explicite, en secondes."
    )


class MoveResponse(BaseModel):
    """Coup choisi et métriques de la recherche.

    Les métriques ne sont pas décoratives : elles alimentent l'affichage
    du temps de réflexion et de la profondeur dans le mode spectateur.
    """

    column: int
    score: float
    depth: int
    nodes: int
    elapsed_ms: float
    agent: str