"""Évaluation par fenêtres de quatre cases.

Toute position gagnante se réalise dans une fenêtre de quatre cases
alignées. Évaluer une position revient donc à mesurer, pour chaque
fenêtre du plateau, le degré d'avancement de chaque camp vers un
alignement complet.

Cette fonction est appelée à chaque feuille de la recherche : son coût
détermine directement la profondeur atteignable dans le budget imparti.
Trois optimisations en découlent, sans changement de sémantique :

- les fenêtres sont énumérées une fois par géométrie de plateau ;
- le terme positionnel est pré-calculé sous forme d'une table de bonus
  par case, ce qui remplace un second balayage complet du plateau par
  une simple lecture indexée ;
- les fenêtres sont dépliées en quatre lectures explicites plutôt que
  parcourues par une boucle interne, et les barèmes sont résolus en
  amont dans des tuples indexés par le nombre de pions.
"""

from __future__ import annotations

from app.game.board import Board
from app.game.enums import Player

from .base import Heuristic
from .weights import BALANCED, Weights

WINDOW_LENGTH = 4

#: Fenêtres pré-calculées par géométrie de plateau : (rows, columns) ->
#: quadruplets d'indices plats. Le cache porte sur la géométrie, jamais
#: sur une position de jeu : la contrainte du projet interdit de
#: mémoriser des positions, pas la structure immuable du plateau.
_WINDOW_CACHE: dict[tuple[int, int], tuple[tuple[int, int, int, int], ...]] = {}

#: Tables de bonus positionnel, indexées par case. Elles ne dépendent que
#: de la géométrie et des poids, jamais du contenu du plateau.
_POSITION_CACHE: dict[tuple[int, int, int], tuple[float, ...]] = {}


def build_windows(rows: int, columns: int) -> tuple[tuple[int, int, int, int], ...]:
    """Énumère toutes les fenêtres de quatre cases alignées.

    Les indices retournés sont plats (`row * columns + column`), au format
    du stockage interne du plateau, ce qui évite toute conversion pendant
    l'évaluation. La ligne 0 étant le bas du plateau, un indice plat plus
    élevé désigne une ligne plus haute : monter d'une ligne ajoute
    `columns`, descendre la retranche.

    Sur une grille `rows x columns`, le décompte est :
    `rows * (columns - 3)` horizontales, `(rows - 3) * columns`
    verticales, et `(rows - 3) * (columns - 3)` par sens de diagonale.
    """
    cached = _WINDOW_CACHE.get((rows, columns))
    if cached is not None:
        return cached

    windows: list[tuple[int, int, int, int]] = []
    span = WINDOW_LENGTH - 1

    def flat(r: int, c: int) -> int:
        return r * columns + c

    # Horizontales
    for row in range(rows):
        for column in range(columns - span):
            base = flat(row, column)
            windows.append((base, base + 1, base + 2, base + 3))

    # Verticales
    for row in range(rows - span):
        for column in range(columns):
            base = flat(row, column)
            windows.append(
                (base, base + columns, base + 2 * columns, base + 3 * columns)
            )

    # Diagonales montantes vers la droite : la ligne et la colonne
    # augmentent ensemble, soit un pas de `columns + 1`.
    step = columns + 1
    for row in range(rows - span):
        for column in range(columns - span):
            base = flat(row, column)
            windows.append((base, base + step, base + 2 * step, base + 3 * step))

    # Diagonales descendantes vers la droite : la ligne diminue quand la
    # colonne augmente. En indexation plate, cela retranche `columns` et
    # ajoute 1, soit un pas négatif de `columns - 1`.
    step = columns - 1
    for row in range(span, rows):
        for column in range(columns - span):
            base = flat(row, column)
            windows.append((base, base - step, base - 2 * step, base - 3 * step))

    result = tuple(windows)
    _WINDOW_CACHE[(rows, columns)] = result
    return result


def _center_columns(columns: int) -> tuple[int, ...]:
    """Retourne les colonnes considérées comme centrales.

    Sur une grille large, le centre est une bande et non une colonne
    unique : un pion central appartient à davantage de fenêtres, donc à
    davantage d'alignements potentiels.
    """
    middle = columns // 2
    radius = max(1, columns // 6)
    low = max(0, middle - radius)
    high = min(columns, middle + radius + 1)
    return tuple(range(low, high))


def build_position_table(
    rows: int, columns: int, weights: Weights
) -> tuple[float, ...]:
    """Pré-calcule le bonus positionnel de chaque case du plateau.

    Deux principes y sont combinés :

    - **le contrôle du centre**, qui maximise le nombre de fenêtres
      auxquelles un pion participe ;
    - **la parité des lignes**, qui capture un principe classique du
      Puissance 4 : l'ordre de remplissage par gravité fait que certaines
      lignes sont structurellement réservées à l'un des joueurs, ce qui
      rend les menaces qui s'y trouvent inégalement exploitables.

    Ces deux termes ne dépendant que de la case, les tabuler supprime un
    balayage complet du plateau à chaque évaluation.
    """
    key = (rows, columns, id(weights))
    cached = _POSITION_CACHE.get(key)
    if cached is not None:
        return cached

    center = set(_center_columns(columns))
    table: list[float] = []

    for row in range(rows):
        for column in range(columns):
            bonus = 0.0
            if column in center:
                bonus += weights.center_bonus
            # Ligne 0 étant le bas du plateau, les indices pairs
            # correspondent aux lignes impaires au sens classique.
            if row % 2 == 0:
                bonus += weights.odd_row_bonus
            table.append(bonus)

    result = tuple(table)
    _POSITION_CACHE[key] = result
    return result


class WindowHeuristic(Heuristic):
    """Évaluation par comptage pondéré des fenêtres.

    Pour chaque fenêtre ne contenant qu'un seul camp, un score est
    attribué selon le nombre de pions présents. Les fenêtres mixtes sont
    ignorées : aucun camp ne peut plus y réaliser d'alignement, elles
    n'apportent donc aucune information.

    S'y ajoute un terme positionnel, tabulé par case.
    """

    name = "windows"

    def __init__(self, weights: Weights = BALANCED) -> None:
        self.weights = weights

        # Barèmes résolus une fois pour toutes, indexés par le nombre de
        # pions présents dans la fenêtre. Les résoudre en amont évite un
        # branchement conditionnel par fenêtre.
        self._own_scores: tuple[float, float, float, float, float] = (
            0.0,
            weights.one_open,
            weights.two_open,
            weights.three_open,
            0.0,  # Fenêtre complète : traitée comme position terminale.
        )
        self._rival_scores: tuple[float, float, float, float, float] = (
            0.0,
            -weights.one_open,
            weights.opponent_two,
            weights.opponent_three,
            0.0,
        )

    def evaluate(self, board: Board, player: Player) -> float:
        cells = board._cells
        own = player.value
        rival = 3 - own  # Les valeurs de joueur étant 1 et 2.

        own_scores = self._own_scores
        rival_scores = self._rival_scores

        score = 0.0

        for a, b, c, d in build_windows(board.rows, board.columns):
            va = cells[a]
            vb = cells[b]
            vc = cells[c]
            vd = cells[d]

            # Comptage déplié : quatre lectures directes, sans boucle
            # interne ni appel de fonction.
            own_count = (va == own) + (vb == own) + (vc == own) + (vd == own)
            rival_count = (
                (va == rival) + (vb == rival) + (vc == rival) + (vd == rival)
            )

            if own_count:
                # Fenêtre disputée : plus aucun alignement n'y est
                # réalisable, elle n'apporte aucune information.
                if not rival_count:
                    score += own_scores[own_count]
            elif rival_count:
                score += rival_scores[rival_count]

        return score + self._positional_score(board, own, rival)

    def _positional_score(self, board: Board, own: int, rival: int) -> float:
        """Somme les bonus de position des cases occupées.

        Le parcours est borné par la hauteur de chaque colonne : les cases
        vides, majoritaires en début de partie, ne sont jamais lues.
        """
        cells = board._cells
        columns = board.columns
        table = build_position_table(board.rows, columns, self.weights)

        score = 0.0
        for column in range(columns):
            index = column
            for _ in range(board.height(column)):
                value = cells[index]
                if value == own:
                    score += table[index]
                elif value == rival:
                    score -= table[index]
                index += columns

        return score