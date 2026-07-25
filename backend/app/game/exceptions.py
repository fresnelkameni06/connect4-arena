"""Exceptions métier du moteur de jeu.

Hiérarchie volontairement plate et spécifique : l'API peut ainsi
traduire chaque erreur en code HTTP approprié sans inspecter de message.
"""


class GameError(Exception):
    """Classe de base de toutes les erreurs du moteur de jeu."""


class InvalidColumnError(GameError):
    """La colonne demandée est hors des limites du plateau."""

    def __init__(self, column: int, width: int) -> None:
        super().__init__(
            f"Colonne {column} invalide : attendu un indice entre 0 et {width - 1}."
        )
        self.column = column
        self.width = width


class ColumnFullError(GameError):
    """La colonne demandée ne contient plus de case libre."""

    def __init__(self, column: int) -> None:
        super().__init__(f"La colonne {column} est pleine.")
        self.column = column


class EmptyHistoryError(GameError):
    """Annulation demandée alors qu'aucun coup n'a été joué."""

    def __init__(self) -> None:
        super().__init__("Aucun coup à annuler : l'historique est vide.")


class GameOverError(GameError):
    """Un coup a été demandé sur une partie déjà terminée."""

    def __init__(self) -> None:
        super().__init__("La partie est terminée : aucun coup ne peut être joué.")