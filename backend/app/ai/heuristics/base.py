"""Contrat commun aux fonctions d'évaluation.

Séparer l'évaluation de la recherche permet de combiner librement un
algorithme et une heuristique : c'est ce qui rend possible l'existence
d'agents partageant le même Alpha-Beta mais jouant des styles distincts.
"""

from __future__ import annotations

from abc import ABC, abstractmethod

from app.game.board import Board
from app.game.enums import Player


class Heuristic(ABC):
    """Évalue une position non terminale du point de vue d'un joueur."""

    #: Identifiant stable, exposé dans les métriques et la documentation.
    name: str = "heuristic"

    @abstractmethod
    def evaluate(self, board: Board, player: Player) -> float:
        """Retourne un score positif si la position favorise `player`.

        Le score doit être antisymétrique : évaluer la même position pour
        l'adversaire doit produire l'opposé. Sans cette propriété, la
        recherche Minimax est incohérente d'un niveau à l'autre.

        L'implémentation doit laisser le plateau inchangé.
        """