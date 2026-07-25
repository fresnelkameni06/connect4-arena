"""Modèles d'échange relatifs à l'état d'une partie."""

from __future__ import annotations

from pydantic import BaseModel, Field

from app.game.board import DEFAULT_COLUMNS, DEFAULT_ROWS


class BoardState(BaseModel):
    """Position transmise par le client.

    L'API étant sans état, la partie est décrite par la suite des coups
    joués plutôt que par une grille brute : toute position reçue est
    ainsi garantie atteignable par une succession de coups légaux.
    """

    moves: list[int] = Field(
        default_factory=list,
        description="Colonnes jouées depuis le début, en alternant les joueurs.",
    )


class GameStateResponse(BaseModel):
    """État complet d'une partie, tel qu'affiché par le client."""

    grid: list[list[int]] = Field(description="Grille de haut en bas.")
    rows: int = DEFAULT_ROWS
    columns: int = DEFAULT_COLUMNS
    current_player: int = Field(description="Joueur au trait : 1 ou 2.")
    status: str = Field(description="in_progress, player_one_wins, player_two_wins, draw")
    winner: int | None = None
    available_columns: list[int]
    move_count: int