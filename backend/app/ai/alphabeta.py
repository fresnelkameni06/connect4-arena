"""Agent Minimax avec élagage Alpha-Beta, ordonnancement et profondeur itérative.

Cet agent est le cœur du projet. Trois mécanismes le séparent d'un
Minimax naïf, dans l'ordre de leur apport :

1. **Élagage Alpha-Beta** — abandonne toute branche dont on sait déjà
   qu'elle ne peut influencer la décision finale.
2. **Ordonnancement des coups** — examine d'abord les coups les plus
   prometteurs. L'élagage n'est efficace que si le meilleur coup est
   rencontré tôt : bien ordonné, Alpha-Beta explore de l'ordre de la
   racine du nombre de nœuds d'un Minimax complet, ce qui double
   approximativement la profondeur atteignable à budget égal.
3. **Approfondissement itératif** — explore successivement les
   profondeurs 1, 2, 3... et conserve le résultat de la dernière
   itération achevée. C'est ce qui permet de respecter strictement un
   budget de temps, et ce qui fournit l'information d'ordonnancement de
   l'itération suivante.

Conformément à la contrainte du projet, aucune table de transposition ni
aucun cache de positions n'est employé : chaque itération recalcule
intégralement l'arbre.
"""

from __future__ import annotations

from app.game.board import Board
from app.game.enums import Player
from app.game.rules import last_move_wins

from .base import Agent, Decision, TimeBudget
from .heuristics.base import Heuristic
from .heuristics.weights import WIN_SCORE
from .heuristics.windows import WindowHeuristic

MAX_DEPTH = 42


class SearchInterrupted(Exception):
    """Signale l'expiration du budget de temps pendant une itération.

    L'exception remonte immédiatement jusqu'à la racine : le résultat
    partiel d'une itération inachevée n'est pas exploitable, seule
    l'itération précédente fait foi.

    Sa propagation court-circuite les annulations de la pile de
    récursion ; la restauration du plateau est donc prise en charge
    explicitement par `decide`.
    """


class AlphaBetaAgent(Agent):
    """Recherche adversariale à budget de temps fixe."""

    name = "alphabeta"
    label = "Alpha-Beta"
    description = (
        "Minimax avec élagage Alpha-Beta, ordonnancement des coups "
        "et approfondissement itératif."
    )

    def __init__(
        self,
        time_limit: float = 5.0,
        heuristic: Heuristic | None = None,
        max_depth: int = MAX_DEPTH,
    ) -> None:
        super().__init__(time_limit=time_limit)
        self.heuristic = heuristic or WindowHeuristic()
        self.max_depth = max_depth
        self._nodes = 0
        self._budget: TimeBudget | None = None
        self._center_order: tuple[int, ...] = ()

    # ------------------------------------------------------------------
    # Point d'entrée
    # ------------------------------------------------------------------

    def decide(self, board: Board, player: Player) -> Decision:
        self._nodes = 0
        self._budget = TimeBudget(self.time_limit)
        self._center_order = self._build_center_order(board.columns)

        columns = board.available_columns()

        # Deux vérifications immédiates, sans recherche : elles évitent
        # qu'une erreur d'évaluation ne fasse manquer un gain ou ignorer
        # une menace, et coûtent moins d'un millième du budget.
        immediate = self._immediate_move(board, player, columns)
        if immediate is not None:
            column, score = immediate
            return Decision(
                column=column,
                score=score,
                depth=1,
                nodes=self._nodes,
                elapsed=self._budget.elapsed,
            )

        best_column = self._order_moves(columns, None)[0]
        best_score = 0.0
        reached_depth = 0
        previous_iteration = 0.0

        # Profondeur de l'historique au moment de l'appel. Une itération
        # interrompue laisse des coups exploratoires sur le plateau : ce
        # repère permet de le restaurer exactement.
        baseline = board.move_count

        for depth in range(1, self.max_depth + 1):
            if depth > len(board.available_columns()) * board.rows:
                break
            if not self._budget.allows_deeper(previous_iteration):
                break

            iteration_start = self._budget.elapsed

            try:
                column, score = self._search_root(board, player, depth, best_column)
            except SearchInterrupted:
                # L'exception a court-circuité les `undo` de la pile de
                # récursion : le plateau doit être remis dans son état
                # d'origine avant de rendre la main à l'appelant. Sans
                # cette restauration, la partie en cours est corrompue
                # de façon silencieuse.
                while board.move_count > baseline:
                    board.undo()
                break

            best_column = column
            best_score = score
            reached_depth = depth
            previous_iteration = self._budget.elapsed - iteration_start

            # Victoire forcée trouvée : approfondir n'apporterait rien.
            if abs(score) >= WIN_SCORE:
                break

        return Decision(
            column=best_column,
            score=best_score,
            depth=reached_depth,
            nodes=self._nodes,
            elapsed=self._budget.elapsed,
        )

    # ------------------------------------------------------------------
    # Coups immédiats
    # ------------------------------------------------------------------

    def _immediate_move(
        self, board: Board, player: Player, columns: list[int]
    ) -> tuple[int, float] | None:
        """Détecte un gain immédiat, sinon l'unique parade à une menace.

        Une victoire disponible est jouée sans délai. À défaut, si
        l'adversaire menace de gagner au coup suivant, la case concernée
        est occupée. Ce raccourci ne remplace pas la recherche : il la
        sécurise.
        """
        for column in columns:
            board.play(column, player)
            won = last_move_wins(board)
            board.undo()
            if won:
                return column, WIN_SCORE

        rival = player.opponent
        threats = []
        for column in columns:
            board.play(column, rival)
            if last_move_wins(board):
                threats.append(column)
            board.undo()

        if len(threats) == 1:
            return threats[0], -WIN_SCORE / 2

        return None

    # ------------------------------------------------------------------
    # Recherche
    # ------------------------------------------------------------------

    def _search_root(
        self, board: Board, player: Player, depth: int, previous_best: int
    ) -> tuple[int, float]:
        """Explore la racine à profondeur `depth` et retourne le meilleur coup."""
        alpha = float("-inf")
        beta = float("inf")

        best_column = previous_best
        best_score = float("-inf")

        for column in self._order_moves(board.available_columns(), previous_best):
            board.play(column, player)

            if last_move_wins(board):
                board.undo()
                return column, WIN_SCORE + depth

            score = self._search(board, player, depth - 1, alpha, beta, maximising=False)
            board.undo()

            if score > best_score:
                best_score = score
                best_column = column

            alpha = max(alpha, best_score)

        return best_column, best_score

    def _search(
        self,
        board: Board,
        player: Player,
        depth: int,
        alpha: float,
        beta: float,
        maximising: bool,
    ) -> float:
        """Recherche Alpha-Beta récursive.

        `player` est le joueur pour lequel la position est évaluée ; il
        reste fixe sur tout l'arbre. `maximising` indique si le nœud
        courant est un nœud de `player` ou de son adversaire.
        """
        self._nodes += 1

        # Le budget n'est consulté que périodiquement : `perf_counter`
        # coûte plus cher que l'exploration d'un nœud simple.
        if not self._nodes & 0x3FF and self._budget.expired:
            raise SearchInterrupted

        if depth == 0:
            return self.heuristic.evaluate(board, player)

        columns = board.available_columns()
        if not columns:
            return 0.0

        mover = player if maximising else player.opponent
        ordered = self._order_moves(columns, None)

        if maximising:
            best = float("-inf")
            for column in ordered:
                board.play(column, mover)

                if last_move_wins(board):
                    board.undo()
                    return WIN_SCORE + depth

                best = max(
                    best,
                    self._search(board, player, depth - 1, alpha, beta, False),
                )
                board.undo()

                alpha = max(alpha, best)
                if alpha >= beta:
                    break  # Coupure bêta : l'adversaire évitera cette branche.
            return best

        best = float("inf")
        for column in ordered:
            board.play(column, mover)

            if last_move_wins(board):
                board.undo()
                return -WIN_SCORE - depth

            best = min(
                best,
                self._search(board, player, depth - 1, alpha, beta, True),
            )
            board.undo()

            beta = min(beta, best)
            if beta <= alpha:
                break  # Coupure alpha.
        return best

    # ------------------------------------------------------------------
    # Ordonnancement
    # ------------------------------------------------------------------

    @staticmethod
    def _build_center_order(columns: int) -> tuple[int, ...]:
        """Classe les colonnes de la plus centrale à la plus latérale.

        Un pion central appartient à davantage de fenêtres d'alignement,
        donc à davantage de branches gagnantes. Explorer le centre en
        premier fait apparaître tôt les meilleurs coups, ce qui déclenche
        les coupures plus tôt.
        """
        middle = (columns - 1) / 2
        return tuple(sorted(range(columns), key=lambda c: abs(c - middle)))

    def _order_moves(self, columns: list[int], priority: int | None) -> list[int]:
        """Ordonne les coups jouables, en plaçant `priority` en tête.

        `priority` porte le meilleur coup de l'itération précédente : à la
        racine, l'y replacer en premier maximise les coupures, puisqu'il
        s'agit du candidat le plus probable.
        """
        available = set(columns)
        ordered = [c for c in self._center_order if c in available]

        if priority is not None and priority in available:
            ordered.remove(priority)
            ordered.insert(0, priority)

        return ordered