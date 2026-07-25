"""Registre des agents disponibles.

Point d'entrée unique pour instancier un agent à partir de son
identifiant. Le frontend et les benchmarks ne connaissent que des noms :
l'ajout d'un agent ne requiert donc aucune modification de l'API ni de
l'interface, seulement une entrée dans ce registre.

Les difficultés sont exprimées en budget de temps, et non en profondeur
fixe : grâce à l'approfondissement itératif, un budget plus large se
traduit automatiquement par une recherche plus profonde, en s'adaptant à
la puissance de la machine hôte — propriété indispensable sur un
hébergement gratuit dont les ressources varient.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable

from .aggressive import AggressiveAgent
from .alphabeta import AlphaBetaAgent
from .base import Agent
from .defensive import DefensiveAgent
from .minimax import MinimaxAgent
from .random_agent import RandomAgent

#: Budgets de réflexion, en secondes, associés aux niveaux de difficulté.
#: Le plafond respecte la contrainte de 5 secondes maximum par coup.
DIFFICULTY_BUDGETS: dict[str, float] = {
    "easy": 0.20,
    "medium": 1.00,
    "hard": 2.50,
    "expert": 5.00,
}

DEFAULT_DIFFICULTY = "hard"


@dataclass(frozen=True, slots=True)
class AgentSpec:
    """Description d'un agent exposable par l'API."""

    name: str
    label: str
    description: str
    factory: Callable[..., Agent]
    #: Un agent insensible au budget de temps n'affiche pas de sélecteur
    #: de difficulté dans l'interface.
    honours_time_limit: bool = True


_SPECS: tuple[AgentSpec, ...] = (
    AgentSpec(
        name=RandomAgent.name,
        label=RandomAgent.label,
        description=RandomAgent.description,
        factory=RandomAgent,
        honours_time_limit=False,
    ),
    AgentSpec(
        name=MinimaxAgent.name,
        label=MinimaxAgent.label,
        description=MinimaxAgent.description,
        factory=MinimaxAgent,
        honours_time_limit=False,
    ),
    AgentSpec(
        name=AlphaBetaAgent.name,
        label=AlphaBetaAgent.label,
        description=AlphaBetaAgent.description,
        factory=AlphaBetaAgent,
    ),
    AgentSpec(
        name=AggressiveAgent.name,
        label=AggressiveAgent.label,
        description=AggressiveAgent.description,
        factory=AggressiveAgent,
    ),
    AgentSpec(
        name=DefensiveAgent.name,
        label=DefensiveAgent.label,
        description=DefensiveAgent.description,
        factory=DefensiveAgent,
    ),
)

REGISTRY: dict[str, AgentSpec] = {spec.name: spec for spec in _SPECS}


class UnknownAgentError(KeyError):
    """L'identifiant d'agent demandé n'existe pas dans le registre."""

    def __init__(self, name: str) -> None:
        super().__init__(
            f"Agent inconnu : {name!r}. Disponibles : {', '.join(sorted(REGISTRY))}."
        )
        self.name = name


def available_agents() -> list[AgentSpec]:
    """Retourne la liste des agents, dans l'ordre de force croissante."""
    return list(_SPECS)


def resolve_time_limit(difficulty: str | None, time_limit: float | None) -> float:
    """Détermine le budget de réflexion à partir de la difficulté demandée."""
    if time_limit is not None:
        return max(0.05, min(float(time_limit), 5.0))

    key = (difficulty or DEFAULT_DIFFICULTY).lower()
    return DIFFICULTY_BUDGETS.get(key, DIFFICULTY_BUDGETS[DEFAULT_DIFFICULTY])


def create_agent(
    name: str,
    difficulty: str | None = None,
    time_limit: float | None = None,
    **kwargs,
) -> Agent:
    """Instancie un agent à partir de son identifiant.

    Une nouvelle instance est créée à chaque appel : les agents étant sans
    état, cela n'a aucun coût et garantit qu'aucune information ne
    subsiste d'un coup à l'autre, conformément à la contrainte du projet.
    """
    spec = REGISTRY.get(name)
    if spec is None:
        raise UnknownAgentError(name)

    return spec.factory(
        time_limit=resolve_time_limit(difficulty, time_limit),
        **kwargs,
    )