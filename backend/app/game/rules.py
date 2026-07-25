"""Règles du jeu : détection d'alignement et détermination du statut.

La détection de victoire est le point le plus sollicité du moteur : elle
est évaluée à chaque nœud de la recherche arborescente. Elle est donc
implémentée de façon incrémentale, à partir du dernier pion posé
uniquement, plutôt que par balayage complet de la grille.
"""

from __future__ import annotations

from .board import Board
from .enums import GameStatus, Player

ALIGNMENT_LENGTH = 4

# Directions explorées, exprimées en (delta_ligne, delta_colonne).
# Une seule direction par axe suffit : chaque axe est parcouru dans les
# deux sens depuis le pion de référence.
DIRECTIONS: tuple[tuple[int, int], ...] = (
    (0, 1),   # horizontale
    (1, 0),   # verticale
    (1, 1),   # diagonale montante
    (1, -1),  # diagonale descendante
)


def _count_in_direction(
    board: Board,
    row: int,
    column: int,
    delta_row: int,
    delta_column: int,
    value: int,
) -> int:
    """Compte les pions consécutifs de `value` dans une direction donnée.

    Le pion de départ n'est pas compté. Le parcours s'arrête à la première
    case sortant du plateau ou ne contenant pas `value`.
    """
    count = 0
    r = row + delta_row
    c = column + delta_column

    while 0 <= r < board.rows and 0 <= c < board.columns:
        if board.cell(r, c) != value:
            break
        count += 1
        r += delta_row
        c += delta_column

    return count


def is_winning_move(board: Board, row: int, column: int) -> bool:
    """Indique si le pion situé en `(row, column)` complète un alignement.

    Cette fonction suppose que la case est occupée. Elle n'examine que les
    quatre axes passant par ce pion, ce qui la rend indépendante de la
    taille du plateau — propriété déterminante sur une grille 6x12.
    """
    value = board.cell(row, column)

    for delta_row, delta_column in DIRECTIONS:
        total = 1
        total += _count_in_direction(board, row, column, delta_row, delta_column, value)
        total += _count_in_direction(board, row, column, -delta_row, -delta_column, value)
        if total >= ALIGNMENT_LENGTH:
            return True

    return False


def last_move_wins(board: Board) -> bool:
    """Indique si le dernier coup joué a remporté la partie.

    Point d'entrée privilégié de la recherche arborescente : après
    `board.play(...)`, un seul appel suffit à savoir si la branche est
    terminale.
    """
    last = board.last_move
    if last is None:
        return False
    return is_winning_move(board, last[0], last[1])


def winning_columns(board: Board, player: Player) -> list[int]:
    """Retourne les colonnes offrant une victoire immédiate à `player`.

    Utilisée par les agents pour détecter menaces et opportunités sans
    lancer de recherche profonde, et par les tests de non-régression.
    """
    winners: list[int] = []

    for column in board.available_columns():
        row = board.play(column, player)
        if is_winning_move(board, row, column):
            winners.append(column)
        board.undo()

    return winners


def status(board: Board, last_player: Player | None = None) -> GameStatus:
    """Détermine l'état de la partie.

    `last_player` est le joueur ayant joué le dernier coup. Lorsqu'il est
    omis, il est déduit de l'historique en supposant que le joueur 1 a
    ouvert la partie.
    """
    if board.move_count == 0:
        return GameStatus.IN_PROGRESS

    if last_player is None:
        last_player = Player.ONE if board.move_count % 2 == 1 else Player.TWO

    if last_move_wins(board):
        return GameStatus.victory_for(last_player)

    if board.is_full:
        return GameStatus.DRAW

    return GameStatus.IN_PROGRESS