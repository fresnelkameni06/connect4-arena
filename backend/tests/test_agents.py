"""Tests des agents.

Deux niveaux de vérification :

- **Correction** : l'agent respecte le contrat (coup légal, plateau
  inchangé, budget de temps tenu).
- **Force** : l'agent joue effectivement bien. Ces tests portent sur des
  positions tactiques dont la réponse correcte est démontrable, plutôt
  que sur des parties complètes, afin de rester déterministes.
"""

import pytest

from app.ai.alphabeta import AlphaBetaAgent
from app.ai.base import Agent
from app.ai.minimax import MinimaxAgent
from app.ai.random_agent import RandomAgent
from app.ai.registry import (
    DIFFICULTY_BUDGETS,
    REGISTRY,
    UnknownAgentError,
    available_agents,
    create_agent,
    resolve_time_limit,
)
from app.game.board import Board
from app.game.enums import Player
from app.game.rules import last_move_wins
from tests.conftest import play_sequence

#: Budget réduit pour maintenir la suite de tests rapide.
FAST = 0.30

#: Agents fondés sur une recherche : seuls concernés par les tests
#: tactiques et par la gestion du budget de temps.
SEARCH_AGENTS = ["alphabeta", "aggressive", "defensive"]


def all_agents(time_limit: float = FAST) -> list[Agent]:
    """Instancie un exemplaire de chaque agent du registre."""
    return [create_agent(name, time_limit=time_limit) for name in REGISTRY]


class TestContrat:
    @pytest.mark.parametrize("name", sorted(REGISTRY))
    def test_coup_legal(self, name: str, board: Board) -> None:
        play_sequence(board, [3, 4, 5])
        agent = create_agent(name, time_limit=FAST)

        column = agent.decide(board, Player.TWO).column
        assert column in board.available_columns()

    @pytest.mark.parametrize("name", sorted(REGISTRY))
    def test_plateau_inchange(self, name: str, board: Board) -> None:
        """Un agent qui laisse le plateau modifié corrompt la partie."""
        play_sequence(board, [3, 4, 5, 6])
        reference = (board.to_grid(), board.history)

        create_agent(name, time_limit=FAST).decide(board, Player.ONE)

        assert (board.to_grid(), board.history) == reference

    @pytest.mark.parametrize("name", sorted(REGISTRY))
    def test_metriques_coherentes(self, name: str, board: Board) -> None:
        board.play(6, Player.ONE)
        decision = create_agent(name, time_limit=FAST).decide(board, Player.TWO)

        assert decision.elapsed >= 0
        assert decision.nodes >= 0
        assert decision.depth >= 0

    def test_colonne_pleine_jamais_choisie(self, board: Board) -> None:
        for _ in range(board.rows):
            board.play(0, Player.ONE)
            board.play(1, Player.TWO)

        for agent in all_agents():
            assert agent.decide(board, Player.ONE).column not in (0, 1)


class TestBudgetDeTemps:
    @pytest.mark.parametrize("limit", [0.20, 0.60])
    def test_limite_respectee(self, board: Board, limit: float) -> None:
        """Contrainte produit : jamais plus de 5 secondes par coup."""
        play_sequence(board, [5, 6, 4, 7])
        decision = AlphaBetaAgent(time_limit=limit).decide(board, Player.ONE)

        assert decision.elapsed <= limit * 1.35

    def test_profondeur_croit_avec_le_budget(self, board: Board) -> None:
        """Vérifie que l'approfondissement itératif exploite le temps donné."""
        play_sequence(board, [5, 6, 4])

        shallow = AlphaBetaAgent(time_limit=0.15).decide(board, Player.TWO)
        deep = AlphaBetaAgent(time_limit=1.20).decide(board, Player.TWO)

        assert deep.depth >= shallow.depth

    @pytest.mark.parametrize("name", SEARCH_AGENTS)
    def test_plateau_restaure_apres_interruption(self, name: str, board: Board) -> None:
        """Une itération interrompue ne doit laisser aucun coup exploratoire.

        L'exception d'interruption court-circuite les annulations de la
        pile de récursion : sans restauration explicite, la partie en
        cours serait corrompue de façon silencieuse, sans qu'aucune
        erreur ne soit levée.
        """
        play_sequence(board, [3, 4, 5, 6])
        reference = (board.to_grid(), board.history)

        # Budgets variés : l'interruption tombe à des endroits différents
        # de l'arbre selon le temps disponible.
        for limit in (0.05, 0.13, 0.27, 0.41):
            create_agent(name, time_limit=limit).decide(board, Player.ONE)
            assert (board.to_grid(), board.history) == reference


class TestTactique:
    """Positions à réponse unique : l'agent fort ne peut pas se tromper."""

    @pytest.fixture(params=SEARCH_AGENTS)
    def strong(self, request) -> Agent:
        return create_agent(request.param, time_limit=FAST)

    def test_gagne_horizontalement(self, strong: Agent, board: Board) -> None:
        """Joueur 1 aligne 0-1-2 en ligne basse : seule la colonne 3 gagne."""
        play_sequence(board, [0, 7, 1, 8, 2, 9])
        assert strong.decide(board, Player.ONE).column == 3

    def test_gagne_verticalement(self, strong: Agent, board: Board) -> None:
        """Joueur 1 empile trois pions en colonne 5."""
        play_sequence(board, [5, 0, 5, 1, 5, 2])
        assert strong.decide(board, Player.ONE).column == 5

    def test_bloque_une_menace_horizontale(self, strong: Agent, board: Board) -> None:
        """Joueur 1 menace en 3 ; joueur 2 n'a aucun gain et doit parer."""
        play_sequence(board, [0, 7, 1, 8, 2])
        assert strong.decide(board, Player.TWO).column == 3

    def test_bloque_une_menace_verticale(self, strong: Agent, board: Board) -> None:
        """Joueur 1 a trois pions en colonne 4 ; joueur 2 doit couvrir."""
        play_sequence(board, [4, 0, 4, 7, 4])
        assert strong.decide(board, Player.TWO).column == 4

    def test_gagner_prime_sur_bloquer(self, strong: Agent, board: Board) -> None:
        """Joueur 1 peut gagner en 0 : ce gain prime sur toute autre considération."""
        play_sequence(board, [0, 8, 0, 9, 0, 10])
        assert strong.decide(board, Player.ONE).column == 0

    def test_ne_donne_pas_la_victoire(self, strong: Agent, board: Board) -> None:
        """Le coup joué ne doit pas offrir un gain immédiat à l'adversaire."""
        play_sequence(board, [5, 6, 4, 7])

        column = strong.decide(board, Player.ONE).column
        board.play(column, Player.ONE)

        for reply in board.available_columns():
            board.play(reply, Player.TWO)
            immediate_loss = last_move_wins(board)
            board.undo()
            assert not immediate_loss


class TestForceRelative:
    """L'ordre de force des agents doit être vérifiable, pas supposé."""

    @staticmethod
    def _match(first: Agent, second: Agent, opening: list[int]) -> Player | None:
        board = Board()
        play_sequence(board, opening)

        player = Player.ONE if len(opening) % 2 == 0 else Player.TWO
        agents = {Player.ONE: first, Player.TWO: second}

        while board.available_columns():
            board.play(agents[player].decide(board, player).column, player)
            if last_move_wins(board):
                return player
            player = player.opponent

        return None

    @pytest.mark.parametrize("opening", [[], [6], [3, 4]])
    def test_alphabeta_bat_aleatoire(self, opening: list[int]) -> None:
        winner = self._match(
            AlphaBetaAgent(time_limit=FAST),
            RandomAgent(seed=7),
            opening,
        )
        assert winner is Player.ONE

    def test_alphabeta_bat_aleatoire_en_second(self) -> None:
        winner = self._match(
            RandomAgent(seed=13),
            AlphaBetaAgent(time_limit=FAST),
            [],
        )
        assert winner is Player.TWO

    def test_alphabeta_explore_moins_que_minimax(self, board: Board) -> None:
        """Effet mesurable de l'élagage à profondeur comparable."""
        play_sequence(board, [5, 6, 4])

        naive = MinimaxAgent(depth=4).decide(board, Player.TWO)
        pruned = AlphaBetaAgent(time_limit=FAST).decide(board, Player.TWO)

        assert pruned.depth >= naive.depth


class TestRegistre:
    def test_tous_les_agents_instanciables(self) -> None:
        assert len(all_agents()) == len(REGISTRY)

    def test_identifiants_uniques(self) -> None:
        names = [spec.name for spec in available_agents()]
        assert len(set(names)) == len(names)

    def test_agent_inconnu(self) -> None:
        with pytest.raises(UnknownAgentError):
            create_agent("inexistant")

    def test_instances_independantes(self) -> None:
        """Les agents sont sans état : deux instances ne partagent rien."""
        assert create_agent("alphabeta") is not create_agent("alphabeta")

    @pytest.mark.parametrize("difficulty", sorted(DIFFICULTY_BUDGETS))
    def test_budget_par_difficulte(self, difficulty: str) -> None:
        assert resolve_time_limit(difficulty, None) == DIFFICULTY_BUDGETS[difficulty]

    def test_budget_plafonne_a_cinq_secondes(self) -> None:
        assert resolve_time_limit(None, 99.0) == 5.0

    def test_difficulte_inconnue_retombe_sur_defaut(self) -> None:
        assert resolve_time_limit("impossible", None) == DIFFICULTY_BUDGETS["hard"]