"""Agent Minimax sans élagage.

Cet agent existe à des fins de comparaison : il applique l'algorithme
Minimax dans sa forme brute, sans élagage ni ordonnancement. Confronté à
`AlphaBetaAgent` sur un même budget de temps, il rend mesurable l'apport
réel de l'élagage — écart de nœuds explorés et de profondeur atteinte.

Sa profondeur est fixe et volontairement modeste : sans élagage, le coût
d'un niveau supplémentaire est multiplié par le facteur de branchement
complet, soit 12 sur cette grille.
"""

from __future__ import annotations

import time

from app.game.board import Board
from app.game.enums import Player
from app.game.rules import last_move_wins

from .base import Agent, Decision
from .heuristics.base import Heuristic
from .heuristics.weights import WIN_SCORE
from .heuristics.windows import WindowHeuristic

DEFAULT_DEPTH = 4


class MinimaxAgent(Agent):
    """Recherche Minimax à profondeur fixe.

    L'implémentation est délibérément littérale : elle sert de référence
    lisible face à la version optimisée. Le plateau est modifié puis
    restauré à chaque nœud (`play` / `undo`), sans copie.
    """

    name = "minimax"
    label = "Minimax"
    description = "Recherche exhaustive à profondeur fixe, sans élagage."

    def __init__(
        self,
        time_limit: float = 5.0,
        depth: int = DEFAULT_DEPTH,
        heuristic: Heuristic | None = None,
    ) -> None:
        super().__init__(time_limit=time_limit)
        self.depth = depth
        self.heuristic = heuristic or WindowHeuristic()
        self._nodes = 0

    def decide(self, board: Board, player: Player) -> Decision:
        start = time.perf_counter()
        self._nodes = 0

        best_column = board.available_columns()[0]
        best_score = float("-inf")

        for column in board.available_columns():
            row = board.play(column, player)

            if last_move_wins(board):
                board.undo()
                return Decision(
                    column=column,
                    score=WIN_SCORE,
                    depth=1,
                    nodes=self._nodes,
                    elapsed=time.perf_counter() - start,
                )

            score = self._minimise(board, player, self.depth - 1)
            board.undo()

            if score > best_score:
                best_score = score
                best_column = column

        return Decision(
            column=best_column,
            score=best_score,
            depth=self.depth,
            nodes=self._nodes,
            elapsed=time.perf_counter() - start,
        )

    def _maximise(self, board: Board, player: Player, depth: int) -> float:
        """Nœud où `player` joue et cherche à maximiser son score."""
        self._nodes += 1

        if depth == 0:
            return self.heuristic.evaluate(board, player)

        columns = board.available_columns()
        if not columns:
            return 0.0

        best = float("-inf")
        for column in columns:
            board.play(column, player)

            if last_move_wins(board):
                board.undo()
                # Décote par la profondeur : à victoire égale, la plus
                # rapide est préférée, et l'agent ne diffère pas un gain.
                return WIN_SCORE + depth

            best = max(best, self._minimise(board, player, depth - 1))
            board.undo()

        return best

    def _minimise(self, board: Board, player: Player, depth: int) -> float:
        """Nœud où l'adversaire joue et cherche à minimiser le score de `player`."""
        self._nodes += 1

        if depth == 0:
            return self.heuristic.evaluate(board, player)

        rival = player.opponent
        columns = board.available_columns()
        if not columns:
            return 0.0

        worst = float("inf")
        for column in columns:
            board.play(column, rival)

            if last_move_wins(board):
                board.undo()
                # Symétrique : une défaite lointaine est moins mauvaise
                # qu'une défaite immédiate.
                return -WIN_SCORE - depth

            worst = min(worst, self._maximise(board, player, depth - 1))
            board.undo()

        return worst