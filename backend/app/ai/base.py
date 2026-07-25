"""Contrat commun à tous les agents de jeu.

Tout agent, quelle que soit sa stratégie, expose la même interface :
il reçoit un plateau et le joueur au trait, et retourne une décision.
Cette uniformité est ce qui permet d'opposer librement deux agents
quelconques, y compris un agent à lui-même, sans que l'appelant
connaisse leur implémentation.
"""

from __future__ import annotations

import time
from abc import ABC, abstractmethod
from dataclasses import dataclass, field

from app.game.board import Board
from app.game.enums import Player


@dataclass(frozen=True, slots=True)
class Decision:
    """Résultat complet d'une prise de décision.

    Au-delà de la colonne choisie, cette structure expose les métriques
    de la recherche. Elles alimentent l'interface (temps de réflexion,
    profondeur atteinte) et les benchmarks, et rendent observable ce qui
    resterait autrement une boîte noire.
    """

    column: int
    score: float = 0.0
    depth: int = 0
    nodes: int = 0
    elapsed: float = 0.0
    principal_variation: tuple[int, ...] = field(default_factory=tuple)

    @property
    def nodes_per_second(self) -> float:
        """Débit de la recherche, indicateur de performance du moteur."""
        return self.nodes / self.elapsed if self.elapsed > 0 else 0.0


class Agent(ABC):
    """Base abstraite de tous les agents.

    Un agent est sans état entre deux coups : `decide` ne doit dépendre
    que du plateau reçu. Cette propriété découle de la contrainte du
    projet — aucun cache, aucune table de transposition — et garantit
    qu'une même instance peut être utilisée pour les deux camps.
    """

    #: Identifiant stable, exposé par l'API et utilisé par le frontend.
    name: str = "agent"

    #: Libellé lisible affiché dans l'interface.
    label: str = "Agent"

    #: Description courte de la stratégie, affichée au spectateur.
    description: str = ""

    def __init__(self, time_limit: float = 5.0) -> None:
        """
        Args:
            time_limit: Budget de réflexion en secondes. Les agents à
                profondeur itérative s'interrompent avant son expiration ;
                les autres l'ignorent.
        """
        self.time_limit = time_limit

    @abstractmethod
    def decide(self, board: Board, player: Player) -> Decision:
        """Choisit un coup pour `player` sur le plateau donné.

        L'implémentation doit laisser le plateau strictement inchangé.

        Args:
            board: Position courante, supposée non terminale et non pleine.
            player: Joueur au trait.

        Returns:
            La décision prise, accompagnée de ses métriques.
        """

    def choose_column(self, board: Board, player: Player) -> int:
        """Raccourci retournant uniquement la colonne choisie."""
        return self.decide(board, player).column

    def __repr__(self) -> str:
        return f"{type(self).__name__}(name={self.name!r}, time_limit={self.time_limit})"


class TimeBudget:
    """Chronomètre de recherche à budget fixe.

    Utilisé par les agents à profondeur itérative pour décider s'il reste
    assez de temps pour explorer un niveau supplémentaire. La marge de
    sécurité évite de dépasser le budget lorsqu'une itération se révèle
    plus coûteuse que la précédente.
    """

    __slots__ = ("limit", "start", "_safety")

    def __init__(self, limit: float, safety: float = 0.90) -> None:
        self.limit = limit
        self._safety = safety
        self.start = time.perf_counter()

    @property
    def elapsed(self) -> float:
        """Temps écoulé depuis le démarrage, en secondes."""
        return time.perf_counter() - self.start

    @property
    def expired(self) -> bool:
        """Indique que le budget est consommé et que la recherche doit cesser."""
        return self.elapsed >= self.limit * self._safety

    def allows_deeper(self, last_iteration: float, branching: float = 4.0) -> bool:
        """Estime si une itération plus profonde tient dans le temps restant.

        Le coût d'un niveau supplémentaire est approché en multipliant la
        durée de l'itération précédente par un facteur de branchement
        effectif. Lancer une itération qui ne pourra pas être achevée est
        du temps perdu : son résultat partiel n'est pas exploitable.
        """
        remaining = self.limit * self._safety - self.elapsed
        return remaining > last_iteration * branching