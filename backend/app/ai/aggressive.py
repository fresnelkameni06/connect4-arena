"""Variante offensive de l'agent Alpha-Beta.

L'algorithme de recherche est strictement identique à celui de
`AlphaBetaAgent` : seuls les poids de l'évaluation changent. Cette
variante privilégie la construction de menaces et sous-pondère celles de
l'adversaire, produisant un jeu direct qui cherche à imposer son plan
plutôt qu'à répondre.

Son intérêt est double : elle rend visible, dans le mode spectateur,
qu'un même algorithme produit des styles distincts selon l'évaluation ;
et elle sert d'adversaire de référence pour éprouver la robustesse des
autres agents.
"""

from __future__ import annotations

from .alphabeta import AlphaBetaAgent
from .heuristics.base import Heuristic
from .heuristics.weights import AGGRESSIVE
from .heuristics.windows import WindowHeuristic


class AggressiveAgent(AlphaBetaAgent):
    """Alpha-Beta évalué avec des poids offensifs."""

    name = "aggressive"
    label = "Agressive"
    description = (
        "Alpha-Beta orienté attaque : maximise ses propres menaces "
        "au prix d'une vigilance défensive réduite."
    )

    def __init__(
        self,
        time_limit: float = 5.0,
        heuristic: Heuristic | None = None,
        max_depth: int = 42,
    ) -> None:
        super().__init__(
            time_limit=time_limit,
            heuristic=heuristic or WindowHeuristic(AGGRESSIVE),
            max_depth=max_depth,
        )