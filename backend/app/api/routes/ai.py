"""Endpoints relatifs aux agents."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException

from app.ai.registry import UnknownAgentError, available_agents, create_agent
from app.api.schemas.ai import AgentInfo, MoveRequest, MoveResponse
from app.game.board import Board
from app.game.exceptions import GameError
from app.game.enums import Player
from app.game.rules import status

router = APIRouter(prefix="/api", tags=["agents"])


@router.get("/agents", response_model=list[AgentInfo])
def list_agents() -> list[AgentInfo]:
    """Liste les agents disponibles.

    Le client construit ses menus à partir de cette réponse : ajouter un
    agent au registre suffit à le rendre sélectionnable, sans modifier
    l'interface.
    """
    return [
        AgentInfo(
            name=spec.name,
            label=spec.label,
            description=spec.description,
            honours_time_limit=spec.honours_time_limit,
        )
        for spec in available_agents()
    ]


@router.post("/move", response_model=MoveResponse)
def compute_move(request: MoveRequest) -> MoveResponse:
    """Calcule le coup d'un agent sur la position transmise."""
    try:
        board = Board.from_moves(request.moves)
    except GameError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error

    if status(board).is_over or not board.available_columns():
        raise HTTPException(status_code=409, detail="La partie est terminée.")

    try:
        agent = create_agent(
            request.agent,
            difficulty=request.difficulty,
            time_limit=request.time_limit,
        )
    except UnknownAgentError as error:
        raise HTTPException(status_code=404, detail=str(error)) from error

    player = Player.ONE if len(request.moves) % 2 == 0 else Player.TWO
    decision = agent.decide(board, player)

    return MoveResponse(
        column=decision.column,
        score=decision.score,
        depth=decision.depth,
        nodes=decision.nodes,
        elapsed_ms=round(decision.elapsed * 1000, 1),
        agent=request.agent,
    )