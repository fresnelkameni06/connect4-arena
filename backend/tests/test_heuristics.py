"""Tests des fonctions d'évaluation.

L'heuristique conditionne la force de l'IA : ces tests vérifient ses
propriétés structurelles (exhaustivité, cohérence de l'ordre, distinction
des styles) plutôt que des valeurs absolues, qui dépendent des poids et
évolueraient à chaque ajustement.
"""

import pytest

from app.ai.heuristics.weights import (
    AGGRESSIVE,
    BALANCED,
    DEFENSIVE,
    WEIGHT_SETS,
    Weights,
)
from app.ai.heuristics.windows import (
    WindowHeuristic,
    build_position_table,
    build_windows,
)
from app.game.board import Board
from app.game.enums import Player
from tests.conftest import play_sequence

#: Poids strictement symétriques, réservés aux tests : ils permettent de
#: vérifier la structure de l'évaluation indépendamment du style de jeu.
SYMMETRIC = Weights(
    three_open=120.0,
    two_open=18.0,
    one_open=2.0,
    opponent_three=-120.0,
    opponent_two=-18.0,
    center_bonus=8.0,
    odd_row_bonus=0.0,
)


class TestFenetres:
    def test_nombre_de_fenetres_sur_grille_officielle(self) -> None:
        """6x12 : 54 horizontales, 36 verticales, 2 x 27 diagonales."""
        assert len(build_windows(6, 12)) == 54 + 36 + 27 + 27

    def test_decompte_generique(self) -> None:
        """Formule vérifiée sur une seconde géométrie."""
        rows, columns = 7, 9
        expected = (
            rows * (columns - 3)
            + (rows - 3) * columns
            + 2 * (rows - 3) * (columns - 3)
        )
        assert len(build_windows(rows, columns)) == expected

    def test_toutes_les_fenetres_ont_quatre_cases(self) -> None:
        assert all(len(w) == 4 for w in build_windows(6, 12))

    def test_indices_dans_les_limites(self) -> None:
        """Une fenêtre débordant du plateau lèverait une IndexError à l'évaluation."""
        limit = 6 * 12
        assert all(0 <= i < limit for w in build_windows(6, 12) for i in w)

    def test_aucune_fenetre_dupliquee(self) -> None:
        windows = build_windows(6, 12)
        assert len(set(windows)) == len(windows)

    def test_les_quatre_directions_sont_couvertes(self) -> None:
        """Une fenêtre par direction, vérifiée sur des cases connues."""
        windows = set(build_windows(6, 12))

        assert (0, 1, 2, 3) in windows              # horizontale
        assert (0, 12, 24, 36) in windows           # verticale
        assert (0, 13, 26, 39) in windows           # diagonale montante
        assert (36, 25, 14, 3) in windows           # diagonale descendante

    def test_geometrie_mise_en_cache(self) -> None:
        """La structure du plateau est immuable : la recalculer serait inutile."""
        assert build_windows(6, 12) is build_windows(6, 12)


class TestTablePositionnelle:
    def test_taille_de_la_table(self) -> None:
        assert len(build_position_table(6, 12, BALANCED)) == 72

    def test_centre_mieux_dote_que_bord(self) -> None:
        table = build_position_table(6, 12, BALANCED)
        # Ligne basse : indice = colonne.
        assert table[6] > table[0]

    def test_table_mise_en_cache(self) -> None:
        assert build_position_table(6, 12, BALANCED) is build_position_table(
            6, 12, BALANCED
        )

    def test_poids_distincts_donnent_tables_distinctes(self) -> None:
        assert build_position_table(6, 12, AGGRESSIVE) != build_position_table(
            6, 12, DEFENSIVE
        )


class TestStructure:
    """Propriétés indépendantes du style de jeu."""

    def test_poids_symetriques_donnent_evaluation_opposee(self, board: Board) -> None:
        """Sans cette propriété, Minimax comparerait des scores incohérents.

        Elle n'est exigée que des poids symétriques : les styles agressif
        et défensif reposent au contraire sur une asymétrie volontaire
        entre attaque et défense.
        """
        heuristic = WindowHeuristic(SYMMETRIC)
        play_sequence(board, [5, 6, 5, 7, 4, 6, 3])

        own = heuristic.evaluate(board, Player.ONE)
        rival = heuristic.evaluate(board, Player.TWO)

        assert own == pytest.approx(-rival)

    def test_plateau_vide_est_neutre(self, board: Board) -> None:
        heuristic = WindowHeuristic()
        assert heuristic.evaluate(board, Player.ONE) == pytest.approx(0.0)

    @pytest.mark.parametrize("count", [1, 2, 3])
    def test_chaque_camp_est_evalue_exhaustivement(self, count: int) -> None:
        """Aucune configuration adverse ne doit être silencieusement ignorée."""
        heuristic = WindowHeuristic(SYMMETRIC)

        own = Board()
        rival = Board()
        for column in range(count):
            own.play(column, Player.ONE)
            rival.play(column, Player.TWO)

        assert heuristic.evaluate(own, Player.ONE) == pytest.approx(
            -heuristic.evaluate(rival, Player.ONE)
        )


class TestOrdreDesPositions:
    def test_avantage_croissant_avec_l_alignement(self, board: Board) -> None:
        heuristic = WindowHeuristic()
        scores = []

        for column in (0, 1, 2):
            board.play(column, Player.ONE)
            scores.append(heuristic.evaluate(board, Player.ONE))

        assert scores == sorted(scores)

    def test_centre_prefere_au_bord(self) -> None:
        heuristic = WindowHeuristic()

        center = Board()
        center.play(6, Player.ONE)

        edge = Board()
        edge.play(0, Player.ONE)

        assert heuristic.evaluate(center, Player.ONE) > heuristic.evaluate(
            edge, Player.ONE
        )

    def test_menace_adverse_penalisee(self, board: Board) -> None:
        heuristic = WindowHeuristic()
        neutral = heuristic.evaluate(board, Player.ONE)

        for column in (0, 1, 2):
            board.play(column, Player.TWO)

        assert heuristic.evaluate(board, Player.ONE) < neutral

    def test_fenetre_disputee_ignoree(self) -> None:
        """Une fenêtre contenant les deux camps ne peut plus être gagnée."""
        heuristic = WindowHeuristic()

        blocked = Board()
        blocked.play(0, Player.ONE)
        blocked.play(1, Player.ONE)
        blocked.play(2, Player.TWO)

        free = Board()
        free.play(0, Player.ONE)
        free.play(1, Player.ONE)
        free.play(11, Player.TWO)

        assert heuristic.evaluate(free, Player.ONE) > heuristic.evaluate(
            blocked, Player.ONE
        )


class TestStyles:
    """Les poids doivent produire des jugements réellement distincts."""

    def _threat_position(self, owner: Player) -> Board:
        board = Board()
        for column in (3, 4, 5):
            board.play(column, owner)
        return board

    def test_agressif_valorise_ses_menaces(self) -> None:
        board = self._threat_position(Player.ONE)

        assert WindowHeuristic(AGGRESSIVE).evaluate(board, Player.ONE) > WindowHeuristic(
            DEFENSIVE
        ).evaluate(board, Player.ONE)

    def test_defensif_penalise_les_menaces_adverses(self) -> None:
        board = self._threat_position(Player.TWO)

        assert WindowHeuristic(DEFENSIVE).evaluate(board, Player.ONE) < WindowHeuristic(
            AGGRESSIVE
        ).evaluate(board, Player.ONE)

    def test_equilibre_privilegie_la_parade(self) -> None:
        """À menace égale, la défense prime : une menace non parée perd."""
        assert abs(BALANCED.opponent_three) > BALANCED.three_open

    def test_evaluation_ne_modifie_pas_le_plateau(self, board: Board) -> None:
        play_sequence(board, [3, 4, 3, 5, 6])
        reference = board.to_grid()

        for weights in WEIGHT_SETS.values():
            WindowHeuristic(weights).evaluate(board, Player.ONE)

        assert board.to_grid() == reference