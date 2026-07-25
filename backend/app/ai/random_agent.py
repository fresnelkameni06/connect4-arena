"""Agent aléatoire : référence basse des benchmarks.

Son rôle n'est pas de bien jouer mais de fournir un point de comparaison
chiffré. Un agent qui ne bat pas systématiquement celui-ci a un défaut ;
c'est le premier test de non-régression de tout nouvel agent.
"""

from __future__ import annotations

import random
import time

from app.game.board import Board
from app.game.enums import Player

from .base import Agent, Decision


class RandomAgent(Agent):
    """Choisit uniformément une colonne parmi les colonnes jouables."""

    name = "random"
    label = "Aléatoire"
    description = "Joue au hasard parmi les colonnes disponibles."

    def __init__(self, time_limit: float = 5.0, seed: int | None = None) -> None:
        """
        Args:
            seed: Graine du générateur. Fixée, elle rend les parties
                reproductibles, ce qui est indispensable pour comparer
                équitablement deux agents sur les mêmes ouvertures.
        """
        super().__init__(time_limit=time_limit)
        self._random = random.Random(seed)

    def decide(self, board: Board, player: Player) -> Decision:
        start = time.perf_counter()
        column = self._random.choice(board.available_columns())

        # Aucun nœud n'est exploré : cet agent ne recherche pas. Déclarer
        # zéro évite de polluer les métriques agrégées du banc d'essai,
        # où un nombre de nœuds fictif divisé par un temps quasi nul
        # produirait un débit aberrant.
        return Decision(
            column=column,
            score=0.0,
            depth=0,
            nodes=0,
            elapsed=time.perf_counter() - start,
        )