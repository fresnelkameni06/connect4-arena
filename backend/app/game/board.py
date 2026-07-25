"""Représentation du plateau de jeu et des opérations élémentaires.

Le plateau est optimisé pour la recherche arborescente : les coups sont
appliqués et annulés en place (`play` / `undo`) plutôt que par copie du
plateau à chaque nœud. Cette contrainte dicte l'ensemble des choix
d'implémentation de ce module.
"""

from __future__ import annotations

from .enums import Cell, Player
from .exceptions import (
    ColumnFullError,
    EmptyHistoryError,
    InvalidColumnError,
)

DEFAULT_ROWS = 6
DEFAULT_COLUMNS = 12


class Board:
    """Grille de jeu à gravité verticale.

    La grille est stockée dans une liste plate indexée par
    `row * columns + column`, la ligne 0 étant le bas du plateau.
    Une liste plate évite l'indirection d'une liste de listes et rend
    le parcours des fenêtres d'évaluation sensiblement plus rapide.

    Un tableau `heights` mémorise, pour chaque colonne, le nombre de
    pions déjà présents. Il donne en temps constant la ligne d'arrivée
    d'un pion et la liste des colonnes jouables, sans parcours.
    """

    __slots__ = ("rows", "columns", "_cells", "_heights", "_history")

    def __init__(self, rows: int = DEFAULT_ROWS, columns: int = DEFAULT_COLUMNS) -> None:
        if rows < 4 or columns < 4:
            raise ValueError("Le plateau doit mesurer au moins 4 lignes et 4 colonnes.")

        self.rows = rows
        self.columns = columns
        self._cells: list[int] = [Cell.EMPTY] * (rows * columns)
        self._heights: list[int] = [0] * columns
        self._history: list[int] = []

    # ------------------------------------------------------------------
    # Accès en lecture
    # ------------------------------------------------------------------

    def cell(self, row: int, column: int) -> int:
        """Retourne le contenu d'une case (ligne 0 = bas du plateau)."""
        return self._cells[row * self.columns + column]

    def height(self, column: int) -> int:
        """Retourne le nombre de pions présents dans une colonne."""
        return self._heights[column]

    def is_playable(self, column: int) -> bool:
        """Indique si un pion peut encore tomber dans cette colonne."""
        return 0 <= column < self.columns and self._heights[column] < self.rows

    def available_columns(self) -> list[int]:
        """Retourne les colonnes jouables, de gauche à droite."""
        rows = self.rows
        return [c for c in range(self.columns) if self._heights[c] < rows]

    @property
    def move_count(self) -> int:
        """Nombre de coups joués depuis le début de la partie."""
        return len(self._history)

    @property
    def is_full(self) -> bool:
        """Indique si le plateau ne comporte plus aucune case libre."""
        return len(self._history) == self.rows * self.columns

    @property
    def history(self) -> tuple[int, ...]:
        """Suite des colonnes jouées, dans l'ordre chronologique."""
        return tuple(self._history)

    @property
    def last_move(self) -> tuple[int, int] | None:
        """Coordonnées `(ligne, colonne)` du dernier pion posé, ou `None`."""
        if not self._history:
            return None
        column = self._history[-1]
        return self._heights[column] - 1, column

    # ------------------------------------------------------------------
    # Modification
    # ------------------------------------------------------------------

    def play(self, column: int, player: Player) -> int:
        """Fait tomber un pion dans une colonne et retourne sa ligne d'arrivée.

        Aucune vérification de fin de partie n'est effectuée ici : cette
        responsabilité appartient au module `rules`, afin que le plateau
        reste une structure de données pure.
        """
        if not 0 <= column < self.columns:
            raise InvalidColumnError(column, self.columns)

        row = self._heights[column]
        if row >= self.rows:
            raise ColumnFullError(column)

        self._cells[row * self.columns + column] = player.value
        self._heights[column] = row + 1
        self._history.append(column)
        return row

    def undo(self) -> int:
        """Annule le dernier coup joué et retourne sa colonne.

        Opération en temps constant : c'est elle qui permet à la recherche
        arborescente d'explorer sans jamais copier le plateau.
        """
        if not self._history:
            raise EmptyHistoryError()

        column = self._history.pop()
        row = self._heights[column] - 1
        self._heights[column] = row
        self._cells[row * self.columns + column] = Cell.EMPTY
        return column

    # ------------------------------------------------------------------
    # Sérialisation et copie
    # ------------------------------------------------------------------

    def copy(self) -> Board:
        """Retourne une copie indépendante du plateau.

        Réservée aux frontières du système (API, tests). La recherche
        arborescente utilise `play` / `undo` et ne copie jamais.
        """
        clone = Board.__new__(Board)
        clone.rows = self.rows
        clone.columns = self.columns
        clone._cells = self._cells.copy()
        clone._heights = self._heights.copy()
        clone._history = self._history.copy()
        return clone

    def to_grid(self) -> list[list[int]]:
        """Exporte la grille en lignes, de haut en bas.

        Format destiné à l'affichage et à l'API : la première sous-liste
        correspond à la ligne haute du plateau.
        """
        columns = self.columns
        return [
            self._cells[row * columns : (row + 1) * columns]
            for row in reversed(range(self.rows))
        ]

    @classmethod
    def from_moves(
        cls,
        moves: list[int],
        first_player: Player = Player.ONE,
        rows: int = DEFAULT_ROWS,
        columns: int = DEFAULT_COLUMNS,
    ) -> Board:
        """Reconstruit un plateau à partir d'une suite de colonnes jouées.

        L'API étant sans état, c'est cette méthode qui restitue une partie
        à partir de l'historique transmis par le client. Reconstruire à
        partir des coups, plutôt que d'accepter une grille brute, garantit
        que tout plateau reçu est atteignable par une suite de coups légaux.
        """
        board = cls(rows=rows, columns=columns)
        player = first_player
        for column in moves:
            board.play(column, player)
            player = player.opponent
        return board

    # ------------------------------------------------------------------
    # Représentation
    # ------------------------------------------------------------------

    def __str__(self) -> str:
        """Rendu texte du plateau, utile au débogage et aux benchmarks."""
        symbols = {Cell.EMPTY: ".", Cell.PLAYER_ONE: "X", Cell.PLAYER_TWO: "O"}
        lines = [
            " ".join(symbols[Cell(value)] for value in row) for row in self.to_grid()
        ]
        footer = " ".join(str(c % 10) for c in range(self.columns))
        return "\n".join(lines + [footer])

    def __repr__(self) -> str:
        return f"Board(rows={self.rows}, columns={self.columns}, moves={self.move_count})"