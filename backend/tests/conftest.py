"""Fixtures partagées par les tests du moteur de jeu."""

import pytest

from app.game.board import Board
from app.game.enums import Player


@pytest.fixture
def board() -> Board:
    """Plateau vide au format officiel du projet : 6 lignes x 12 colonnes."""
    return Board()


@pytest.fixture
def small_board() -> Board:
    """Plateau minimal 4x4, utile pour tester les cas de remplissage complet."""
    return Board(rows=4, columns=4)


def play_sequence(board: Board, columns: list[int], first: Player = Player.ONE) -> Board:
    """Joue une suite de colonnes en alternant les joueurs."""
    player = first
    for column in columns:
        board.play(column, player)
        player = player.opponent
    return board