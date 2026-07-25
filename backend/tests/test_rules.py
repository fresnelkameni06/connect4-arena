"""Tests des règles : alignements, menaces, statut de partie."""

from app.game.board import Board
from app.game.enums import GameStatus, Player
from app.game.rules import (
    is_winning_move,
    last_move_wins,
    status,
    winning_columns,
)
from tests.conftest import play_sequence


class TestAlignements:
    def test_alignement_horizontal(self, board: Board) -> None:
        for column in (0, 1, 2):
            board.play(column, Player.ONE)
        assert not last_move_wins(board)

        row = board.play(3, Player.ONE)
        assert is_winning_move(board, row, 3)

    def test_alignement_vertical(self, board: Board) -> None:
        for _ in range(3):
            board.play(5, Player.ONE)
        assert not last_move_wins(board)

        board.play(5, Player.ONE)
        assert last_move_wins(board)

    def test_diagonale_montante(self, board: Board) -> None:
        play_sequence(board, [0, 1, 1, 2, 2, 3, 2, 3, 3, 8, 3])
        assert last_move_wins(board)

    def test_diagonale_descendante(self, board: Board) -> None:
        play_sequence(board, [3, 2, 2, 1, 1, 0, 1, 0, 0, 8, 0])
        assert last_move_wins(board)

    def test_alignement_interrompu_par_l_adversaire(self, board: Board) -> None:
        board.play(0, Player.ONE)
        board.play(1, Player.ONE)
        board.play(2, Player.TWO)
        board.play(3, Player.ONE)
        assert not last_move_wins(board)

    def test_alignement_de_cinq_reste_gagnant(self, board: Board) -> None:
        for column in range(5):
            board.play(column, Player.ONE)
        assert last_move_wins(board)

    def test_alignement_en_bord_droit(self, board: Board) -> None:
        """La grille 6x12 rend les bords sensibles : cas explicitement couvert."""
        for column in (8, 9, 10, 11):
            board.play(column, Player.ONE)
        assert last_move_wins(board)

    def test_pas_de_faux_positif_sur_plateau_vide(self, board: Board) -> None:
        assert not last_move_wins(board)


class TestMenaces:
    def test_colonnes_gagnantes_detectees(self, board: Board) -> None:
        for column in (0, 1, 2):
            board.play(column, Player.ONE)
        assert winning_columns(board, Player.ONE) == [3]

    def test_double_menace(self, board: Board) -> None:
        for column in (1, 2, 3):
            board.play(column, Player.ONE)
        assert winning_columns(board, Player.ONE) == [0, 4]

    def test_aucune_menace(self, board: Board) -> None:
        board.play(0, Player.ONE)
        assert winning_columns(board, Player.ONE) == []

    def test_detection_ne_modifie_pas_le_plateau(self, board: Board) -> None:
        play_sequence(board, [1, 5, 2, 6, 3])
        reference = board.to_grid()

        winning_columns(board, Player.ONE)
        winning_columns(board, Player.TWO)

        assert board.to_grid() == reference
        assert board.move_count == 5


class TestStatut:
    def test_partie_non_commencee(self, board: Board) -> None:
        assert status(board) is GameStatus.IN_PROGRESS
        assert not status(board).is_over

    def test_partie_en_cours(self, board: Board) -> None:
        play_sequence(board, [3, 4, 3, 4])
        assert status(board) is GameStatus.IN_PROGRESS

    def test_victoire_joueur_un(self, board: Board) -> None:
        play_sequence(board, [0, 6, 1, 7, 2, 8, 3])
        result = status(board)

        assert result is GameStatus.PLAYER_ONE_WINS
        assert result.is_over

    def test_victoire_joueur_deux(self, board: Board) -> None:
        play_sequence(board, [0, 6, 1, 7, 2, 8, 11, 9])
        assert status(board) is GameStatus.PLAYER_TWO_WINS

    def test_match_nul(self, small_board: Board) -> None:
        """Remplissage 4x4 sans alignement, par paires de colonnes."""
        pattern = [
            (Player.ONE, 0), (Player.ONE, 0), (Player.TWO, 0), (Player.TWO, 0),
            (Player.TWO, 1), (Player.TWO, 1), (Player.ONE, 1), (Player.ONE, 1),
            (Player.ONE, 2), (Player.ONE, 2), (Player.TWO, 2), (Player.TWO, 2),
            (Player.TWO, 3), (Player.TWO, 3), (Player.ONE, 3), (Player.ONE, 3),
        ]
        for player, column in pattern:
            small_board.play(column, player)

        assert small_board.is_full
        assert status(small_board, last_player=Player.ONE) is GameStatus.DRAW

    def test_joueur_deduit_de_l_historique(self, board: Board) -> None:
        play_sequence(board, [0, 6, 1, 7, 2, 8, 3])
        assert status(board) is status(board, last_player=Player.ONE)