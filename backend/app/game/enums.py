"""Types énumérés du domaine de jeu.

Ce module ne dépend d'aucun autre : il définit le vocabulaire commun
utilisé par le plateau, les règles, les IA et l'API.
"""

from enum import IntEnum


class Cell(IntEnum):
    """Contenu d'une case du plateau.

    Les valeurs sont des entiers pour permettre une comparaison directe
    avec le contenu de la grille, sans conversion, dans les boucles
    critiques de l'évaluation heuristique.
    """

    EMPTY = 0
    PLAYER_ONE = 1
    PLAYER_TWO = 2


class Player(IntEnum):
    """Joueur actif.

    Les valeurs coïncident volontairement avec celles de `Cell` afin
    qu'un `Player` puisse être écrit directement dans la grille.
    """

    ONE = 1
    TWO = 2

    @property
    def opponent(self) -> "Player":
        """Retourne le joueur adverse."""
        return Player.TWO if self is Player.ONE else Player.ONE

    def to_cell(self) -> Cell:
        """Convertit le joueur en valeur de case."""
        return Cell(self.value)


class GameStatus(IntEnum):
    """État d'avancement d'une partie."""

    IN_PROGRESS = 0
    PLAYER_ONE_WINS = 1
    PLAYER_TWO_WINS = 2
    DRAW = 3

    @property
    def is_over(self) -> bool:
        """Indique si la partie est terminée."""
        return self is not GameStatus.IN_PROGRESS

    @classmethod
    def victory_for(cls, player: Player) -> "GameStatus":
        """Retourne le statut de victoire correspondant à un joueur."""
        return cls.PLAYER_ONE_WINS if player is Player.ONE else cls.PLAYER_TWO_WINS