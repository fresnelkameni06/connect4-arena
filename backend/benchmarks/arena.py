"""Banc de confrontation des agents.

Les tests unitaires établissent la correction des agents ; ils ne
mesurent pas leur force. Ce module la quantifie en organisant des séries
de parties et en produisant une matrice de confrontation.

Deux précautions garantissent l'équité des résultats :

- **alternance des camps** : chaque appariement est joué deux fois, en
  échangeant le premier joueur, car l'avantage du trait est réel au
  Puissance 4 ;
- **ouvertures imposées** : les premiers coups sont fixés et identiques
  pour les deux sens, ce qui diversifie les positions tout en gardant la
  comparaison symétrique.

Exécution :

    python -m benchmarks.arena --games 20 --time-limit 0.5
"""

from __future__ import annotations

import argparse
import itertools
import json
import random
import statistics
import time
from dataclasses import dataclass, field
from pathlib import Path

from app.ai.base import Agent
from app.ai.registry import REGISTRY, create_agent
from app.game.board import Board
from app.game.enums import Player
from app.game.rules import last_move_wins

RESULTS_DIR = Path(__file__).parent / "results"


# ----------------------------------------------------------------------
# Structures de résultats
# ----------------------------------------------------------------------


@dataclass(slots=True)
class MatchResult:
    """Issue d'une partie et statistiques de recherche associées."""

    winner: str | None
    moves: int
    depths: dict[str, list[int]] = field(default_factory=dict)
    times: dict[str, list[float]] = field(default_factory=dict)
    nodes: dict[str, list[int]] = field(default_factory=dict)


@dataclass(slots=True)
class AgentStats:
    """Cumul des performances d'un agent sur l'ensemble du tournoi."""

    name: str
    wins: int = 0
    losses: int = 0
    draws: int = 0
    depths: list[int] = field(default_factory=list)
    times: list[float] = field(default_factory=list)
    nodes: list[int] = field(default_factory=list)

    @property
    def games(self) -> int:
        return self.wins + self.losses + self.draws

    @property
    def win_rate(self) -> float:
        """Taux de victoire, les nuls comptant pour une demi-victoire."""
        if not self.games:
            return 0.0
        return (self.wins + 0.5 * self.draws) / self.games

    @property
    def mean_depth(self) -> float:
        return statistics.fmean(self.depths) if self.depths else 0.0

    @property
    def mean_time(self) -> float:
        return statistics.fmean(self.times) if self.times else 0.0

    @property
    def nodes_per_second(self) -> float:
        """Débit de recherche, indicateur de performance du moteur.

        Non défini pour un agent qui n'explore aucun nœud : le rapporter
        produirait un chiffre arbitrairement grand, dépendant uniquement
        de la précision de l'horloge et non de la performance du moteur.
        """
        total_nodes = sum(self.nodes)
        total_time = sum(self.times)
        if total_nodes == 0 or total_time <= 0:
            return 0.0
        return total_nodes / total_time


# ----------------------------------------------------------------------
# Déroulement d'une partie
# ----------------------------------------------------------------------


def play_match(
    first: Agent,
    second: Agent,
    opening: list[int] | None = None,
) -> MatchResult:
    """Fait s'affronter deux agents et retourne l'issue de la partie.

    Les agents étant sans état, une même instance peut occuper les deux
    camps : opposer un agent à lui-même est donc pris en charge sans
    traitement particulier.
    """
    board = Board()
    labels = {Player.ONE: first.name, Player.TWO: second.name}
    agents = {Player.ONE: first, Player.TWO: second}

    result = MatchResult(winner=None, moves=0)
    for label in set(labels.values()):
        result.depths[label] = []
        result.times[label] = []
        result.nodes[label] = []

    player = Player.ONE

    # Les coups d'ouverture sont imposés et ne sont pas comptabilisés
    # dans les statistiques de recherche.
    for column in opening or []:
        if not board.is_playable(column):
            continue
        board.play(column, player)
        result.moves += 1
        if last_move_wins(board):
            result.winner = labels[player]
            return result
        player = player.opponent

    while board.available_columns():
        decision = agents[player].decide(board, player)
        label = labels[player]

        result.depths[label].append(decision.depth)
        result.times[label].append(decision.elapsed)
        result.nodes[label].append(decision.nodes)

        board.play(decision.column, player)
        result.moves += 1

        if last_move_wins(board):
            result.winner = label
            return result

        player = player.opponent

    return result


# ----------------------------------------------------------------------
# Tournoi
# ----------------------------------------------------------------------


def build_openings(count: int, columns: int = 12, seed: int = 20260101) -> list[list[int]]:
    """Génère des ouvertures aléatoires mais reproductibles.

    Une graine fixe rend le tournoi rejouable à l'identique : sans elle,
    les chiffres publiés dans la documentation ne seraient pas
    vérifiables.
    """
    rng = random.Random(seed)
    openings: list[list[int]] = [[]]

    while len(openings) < count:
        length = rng.choice((1, 2, 2, 3))
        openings.append([rng.randrange(columns) for _ in range(length)])

    return openings[:count]


def run_tournament(
    names: list[str],
    games: int = 10,
    time_limit: float = 0.5,
    verbose: bool = True,
) -> tuple[dict[str, AgentStats], dict[tuple[str, str], list[int]]]:
    """Oppose tous les agents deux à deux et agrège les résultats.

    Returns:
        Les statistiques par agent, et la matrice de confrontation sous
        la forme `(agent, adversaire) -> [victoires, nuls, défaites]`.
    """
    stats = {name: AgentStats(name=name) for name in names}
    matrix: dict[tuple[str, str], list[int]] = {
        (a, b): [0, 0, 0] for a in names for b in names if a != b
    }

    openings = build_openings(max(1, games // 2))
    pairs = list(itertools.combinations(names, 2))

    for index, (name_a, name_b) in enumerate(pairs, start=1):
        if verbose:
            print(f"[{index}/{len(pairs)}] {name_a} vs {name_b}", flush=True)

        for opening in openings:
            # Chaque ouverture est jouée dans les deux sens : l'avantage
            # du trait est ainsi neutralisé.
            for first_name, second_name in ((name_a, name_b), (name_b, name_a)):
                first = create_agent(first_name, time_limit=time_limit)
                second = create_agent(second_name, time_limit=time_limit)

                result = play_match(first, second, opening)
                _record(stats, matrix, first_name, second_name, result)

    return stats, matrix


def _record(
    stats: dict[str, AgentStats],
    matrix: dict[tuple[str, str], list[int]],
    first: str,
    second: str,
    result: MatchResult,
) -> None:
    """Intègre l'issue d'une partie aux cumuls du tournoi."""
    for name in (first, second):
        stats[name].depths.extend(result.depths.get(name, []))
        stats[name].times.extend(result.times.get(name, []))
        stats[name].nodes.extend(result.nodes.get(name, []))

    if result.winner is None:
        stats[first].draws += 1
        stats[second].draws += 1
        matrix[(first, second)][1] += 1
        matrix[(second, first)][1] += 1
        return

    loser = second if result.winner == first else first
    stats[result.winner].wins += 1
    stats[loser].losses += 1
    matrix[(result.winner, loser)][0] += 1
    matrix[(loser, result.winner)][2] += 1


# ----------------------------------------------------------------------
# Restitution
# ----------------------------------------------------------------------


def format_leaderboard(stats: dict[str, AgentStats]) -> str:
    """Produit le classement au format Markdown, prêt pour le README."""
    ranked = sorted(stats.values(), key=lambda s: s.win_rate, reverse=True)

    lines = [
        "| Agent | Parties | V | N | D | Taux | Prof. moy. | Temps moy. | Nœuds/s |",
        "|---|---|---|---|---|---|---|---|---|",
    ]

    for agent in ranked:
        # Un tiret signale une métrique non applicable, plutôt qu'un zéro
        # qui se lirait comme une mesure.
        throughput = f"{agent.nodes_per_second:,.0f}" if agent.nodes_per_second else "—"
        lines.append(
            f"| {agent.name} | {agent.games} | {agent.wins} | {agent.draws} | "
            f"{agent.losses} | {agent.win_rate:.1%} | {agent.mean_depth:.1f} | "
            f"{agent.mean_time * 1000:.0f} ms | {throughput} |"
        )

    return "\n".join(lines)


def format_matrix(names: list[str], matrix: dict[tuple[str, str], list[int]]) -> str:
    """Produit la matrice de confrontation au format Markdown.

    Chaque cellule se lit « victoires-nuls-défaites » de l'agent en ligne
    face à l'agent en colonne.
    """
    header = "| | " + " | ".join(names) + " |"
    separator = "|---" * (len(names) + 1) + "|"
    lines = [header, separator]

    for row in names:
        cells = []
        for column in names:
            if row == column:
                cells.append("—")
            else:
                wins, draws, losses = matrix[(row, column)]
                cells.append(f"{wins}-{draws}-{losses}")
        lines.append(f"| **{row}** | " + " | ".join(cells) + " |")

    return "\n".join(lines)


def save_results(
    stats: dict[str, AgentStats],
    matrix: dict[tuple[str, str], list[int]],
    time_limit: float,
) -> Path:
    """Enregistre les résultats bruts au format JSON.

    Conserver les données brutes permet de reconstruire les tableaux sans
    relancer un tournoi, et de comparer deux campagnes après ajustement
    des poids.
    """
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    path = RESULTS_DIR / f"tournament_{time.strftime('%Y%m%d_%H%M%S')}.json"

    payload = {
        "time_limit": time_limit,
        "agents": {
            name: {
                "wins": s.wins,
                "draws": s.draws,
                "losses": s.losses,
                "win_rate": round(s.win_rate, 4),
                "mean_depth": round(s.mean_depth, 2),
                "mean_time_ms": round(s.mean_time * 1000, 1),
                "nodes_per_second": round(s.nodes_per_second) or None,
            }
            for name, s in stats.items()
        },
        "matrix": {f"{a}_vs_{b}": v for (a, b), v in matrix.items()},
    }

    path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    return path


# ----------------------------------------------------------------------
# Interface en ligne de commande
# ----------------------------------------------------------------------


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Confronte les agents et publie une matrice de résultats."
    )
    parser.add_argument(
        "--agents",
        nargs="+",
        default=sorted(REGISTRY),
        help="Agents à opposer (par défaut : tous ceux du registre).",
    )
    parser.add_argument(
        "--games",
        type=int,
        default=10,
        help="Nombre de parties par appariement (arrondi au pair inférieur).",
    )
    parser.add_argument(
        "--time-limit",
        type=float,
        default=0.5,
        help="Budget de réflexion par coup, en secondes.",
    )
    parser.add_argument(
        "--quiet",
        action="store_true",
        help="Masque la progression.",
    )
    args = parser.parse_args()

    unknown = [name for name in args.agents if name not in REGISTRY]
    if unknown:
        parser.error(f"Agents inconnus : {', '.join(unknown)}")

    started = time.perf_counter()
    stats, matrix = run_tournament(
        names=args.agents,
        games=args.games,
        time_limit=args.time_limit,
        verbose=not args.quiet,
    )
    duration = time.perf_counter() - started

    print("\n## Classement\n")
    print(format_leaderboard(stats))
    print("\n## Matrice de confrontation\n")
    print("Lecture : victoires-nuls-défaites de la ligne face à la colonne.\n")
    print(format_matrix(args.agents, matrix))

    path = save_results(stats, matrix, args.time_limit)
    print(f"\nTournoi terminé en {duration:.1f} s. Résultats : {path}")


if __name__ == "__main__":
    main()