"""Variante défensive de l'agent Alpha-Beta.

Même recherche que `AlphaBetaAgent`, poids d'évaluation opposés à ceux de
la variante offensive : les menaces adverses sont fortement pénalisées,
les siennes modérément valorisées. Le jeu qui en résulte concède
l'initiative mais laisse peu de prise, ce qui le rend particulièrement
efficace contre un adversaire agressif.
"""

from __future__ import annotations

from .alphabeta import AlphaBetaAgent
from .heuristics.base import Heuristic
from .heuristics.weights import DEFENSIVE
from .heuristics.windows import WindowHeuristic


class DefensiveAgent(AlphaBetaAgent):
    """Alpha-Beta évalué avec des poids défensifs."""

    name = "defensive"
    label = "Défensive"
    description = (
        "Alpha-Beta orienté défense : neutralise en priorité les menaces "
        "adverses avant de développer les siennes."
    )

    def __init__(
        self,
        time_limit: float = 5.0,
        heuristic: Heuristic | None = None,
        max_depth: int = 42,
    ) -> None:
        super().__init__(
            time_limit=time_limit,
            heuristic=heuristic or WindowHeuristic(DEFENSIVE),
            max_depth=max_depth,
        )