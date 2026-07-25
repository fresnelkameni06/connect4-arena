"""Endpoints relatifs à l'état d'une partie."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException

from app.api.schemas.game import BoardState, GameStateResponse
from app.game.board import Board
from app.game.enums import GameStatus, Player
from app.game.exceptions import GameError
from app.game.rules import status

router = APIRouter(prefix="/api", tags=["partie"])

#: Correspondance entre statut interne et libellé transmis au client.
_STATUS_LABELS = {
    GameStatus.IN_PROGRESS: "in_progress",
    GameStatus.PLAYER_ONE_WINS: "player_one_wins",
    GameStatus.PLAYER_TWO_WINS: "player_two_wins",
    GameStatus.DRAW: "draw",
}


@router.post("/state", response_model=GameStateResponse)
def game_state(payload: BoardState) -> GameStateResponse:
    """Reconstruit une partie et retourne son état.

    Le client tient sa propre grille pour l'affichage ; cet endpoint
    fait autorité sur les règles, notamment la détection de victoire.
    """
    try:
        board = Board.from_moves(payload.moves)
    except GameError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error

    result = status(board)
    winner = None
    if result is GameStatus.PLAYER_ONE_WINS:
        winner = Player.ONE.value
    elif result is GameStatus.PLAYER_TWO_WINS:
        winner = Player.TWO.value

    return GameStateResponse(
        grid=board.to_grid(),
        rows=board.rows,
        columns=board.columns,
        current_player=Player.ONE.value if board.move_count % 2 == 0 else Player.TWO.value,
        status=_STATUS_LABELS[result],
        winner=winner,
        available_columns=board.available_columns(),
        move_count=board.move_count,
    )