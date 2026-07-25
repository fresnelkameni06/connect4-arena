"""Tests du plateau : gravité, limites, annulation, sérialisation."""

import pytest

from app.game.board import Board
from app.game.enums import Cell, Player
from app.game.exceptions import (
    ColumnFullError,
    EmptyHistoryError,
    InvalidColumnError,
)


class TestInitialisation:
    def test_dimensions_par_defaut(self, board: Board) -> None:
        assert (board.rows, board.columns) == (6, 12)

    def test_plateau_initialement_vide(self, board: Board) -> None:
        assert board.move_count == 0
        assert not board.is_full
        assert board.last_move is None
        assert all(
            board.cell(r, c) == Cell.EMPTY
            for r in range(board.rows)
            for c in range(board.columns)
        )

    def test_toutes_les_colonnes_jouables(self, board: Board) -> None:
        assert board.available_columns() == list(range(12))

    @pytest.mark.parametrize("rows,columns", [(3, 12), (6, 3), (0, 0)])
    def test_dimensions_trop_petites_refusees(self, rows: int, columns: int) -> None:
        with pytest.raises(ValueError):
            Board(rows=rows, columns=columns)


class TestGravite:
    def test_premier_pion_tombe_en_bas(self, board: Board) -> None:
        assert board.play(5, Player.ONE) == 0
        assert board.cell(0, 5) == Cell.PLAYER_ONE

    def test_pions_empiles_dans_l_ordre(self, board: Board) -> None:
        assert board.play(3, Player.ONE) == 0
        assert board.play(3, Player.TWO) == 1
        assert board.play(3, Player.ONE) == 2
        assert board.height(3) == 3

    def test_colonnes_independantes(self, board: Board) -> None:
        board.play(0, Player.ONE)
        assert board.height(0) == 1
        assert board.height(1) == 0


class TestLimites:
    def test_colonne_hors_plateau(self, board: Board) -> None:
        for column in (-1, 12, 99):
            with pytest.raises(InvalidColumnError):
                board.play(column, Player.ONE)

    def test_colonne_pleine(self, board: Board) -> None:
        for _ in range(board.rows):
            board.play(0, Player.ONE)

        assert not board.is_playable(0)
        assert 0 not in board.available_columns()
        with pytest.raises(ColumnFullError):
            board.play(0, Player.TWO)

    def test_plateau_plein(self, small_board: Board) -> None:
        for column in range(small_board.columns):
            for _ in range(small_board.rows):
                small_board.play(column, Player.ONE)

        assert small_board.is_full
        assert small_board.available_columns() == []


class TestAnnulation:
    def test_annulation_restaure_l_etat(self, board: Board) -> None:
        board.play(4, Player.ONE)
        board.play(4, Player.TWO)
        board.undo()

        assert board.height(4) == 1
        assert board.cell(1, 4) == Cell.EMPTY
        assert board.move_count == 1

    def test_annulation_retourne_la_colonne(self, board: Board) -> None:
        board.play(7, Player.ONE)
        assert board.undo() == 7

    def test_annulation_sans_historique(self, board: Board) -> None:
        with pytest.raises(EmptyHistoryError):
            board.undo()

    def test_cycle_play_undo_est_neutre(self, board: Board) -> None:
        """Propriété critique pour la recherche arborescente."""
        from tests.conftest import play_sequence

        play_sequence(board, [3, 3, 4, 5, 4, 6])
        reference = (board.to_grid(), board.history, board.move_count)

        for column in board.available_columns():
            board.play(column, Player.ONE)
            board.undo()

        assert (board.to_grid(), board.history, board.move_count) == reference


class TestHistoriqueEtCopie:
    def test_historique_conserve_l_ordre(self, board: Board) -> None:
        from tests.conftest import play_sequence

        play_sequence(board, [3, 4, 3, 5])
        assert board.history == (3, 4, 3, 5)

    def test_dernier_coup(self, board: Board) -> None:
        board.play(2, Player.ONE)
        board.play(2, Player.TWO)
        assert board.last_move == (1, 2)

    def test_copie_est_independante(self, board: Board) -> None:
        board.play(1, Player.ONE)
        clone = board.copy()
        clone.play(1, Player.TWO)

        assert board.height(1) == 1
        assert clone.height(1) == 2

    def test_reconstruction_depuis_les_coups(self, board: Board) -> None:
        from tests.conftest import play_sequence

        play_sequence(board, [3, 3, 4, 5])
        rebuilt = Board.from_moves([3, 3, 4, 5])

        assert rebuilt.to_grid() == board.to_grid()
        assert rebuilt.history == board.history


class TestSerialisation:
    def test_grille_exportee_de_haut_en_bas(self, board: Board) -> None:
        board.play(0, Player.ONE)
        grid = board.to_grid()

        assert len(grid) == 6 and len(grid[0]) == 12
        assert grid[-1][0] == Cell.PLAYER_ONE
        assert grid[0][0] == Cell.EMPTY

    def test_rendu_texte(self, board: Board) -> None:
        board.play(0, Player.ONE)
        lines = str(board).splitlines()

        assert len(lines) == 7  # 6 lignes de jeu + indices de colonnes
        assert lines[5].startswith("X")