"""Jeux de poids des fonctions d'évaluation.

Isoler les poids de la logique d'évaluation permet de faire varier le
style de jeu d'un agent sans dupliquer une ligne d'algorithme : agressif,
défensif et équilibré partagent le même code et ne diffèrent que par ces
valeurs. C'est aussi ce qui rend les poids ajustables par benchmark.
"""

from __future__ import annotations

from dataclasses import dataclass

#: Score attribué à une position gagnante. Volontairement très supérieur
#: à toute évaluation positionnelle atteignable, afin qu'aucune
#: accumulation d'avantages ne puisse rivaliser avec une victoire.
WIN_SCORE = 1_000_000.0


@dataclass(frozen=True, slots=True)
class Weights:
    """Poids d'une fonction d'évaluation.

    Une « fenêtre » désigne quatre cases alignées consécutives, seule
    unité pouvant former un alignement gagnant.

    Attributs:
        three_open: Fenêtre contenant trois pions et une case vide.
            Menace immédiate : l'adversaire doit répondre.
        two_open: Fenêtre contenant deux pions et deux cases vides.
            Potentiel de développement.
        one_open: Fenêtre contenant un pion et trois cases vides.
            Valeur faible, sert surtout à départager des positions calmes.
        opponent_three: Pénalité pour une menace adverse à trois pions.
        opponent_two: Pénalité pour un développement adverse à deux pions.
        center_bonus: Bonus par pion placé dans la zone centrale.
        odd_row_bonus: Bonus lié à la parité des lignes occupées.
    """

    three_open: float
    two_open: float
    one_open: float
    opponent_three: float
    opponent_two: float
    center_bonus: float
    odd_row_bonus: float = 0.0


#: Équilibre attaque/défense. Les pénalités adverses excèdent légèrement
#: les bonus symétriques : à avantage égal, parer vaut mieux que
#: construire, car une menace non parée est perdante au coup suivant.
BALANCED = Weights(
    three_open=120.0,
    two_open=18.0,
    one_open=2.0,
    opponent_three=-160.0,
    opponent_two=-22.0,
    center_bonus=8.0,
    odd_row_bonus=3.0,
)

#: Style offensif : valorise fortement la construction de menaces et
#: sous-estime celles de l'adversaire. Gagne vite contre un jeu passif,
#: s'effondre contre un adversaire qui exploite les ripostes.
AGGRESSIVE = Weights(
    three_open=220.0,
    two_open=34.0,
    one_open=4.0,
    opponent_three=-90.0,
    opponent_two=-10.0,
    center_bonus=10.0,
    odd_row_bonus=2.0,
)

#: Style défensif : neutralise en priorité. Concède l'initiative mais
#: laisse peu de prise ; performant contre un adversaire agressif.
DEFENSIVE = Weights(
    three_open=70.0,
    two_open=12.0,
    one_open=1.0,
    opponent_three=-280.0,
    opponent_two=-40.0,
    center_bonus=6.0,
    odd_row_bonus=4.0,
)

#: Table des poids exposée par nom, utilisée par le registre d'agents.
WEIGHT_SETS: dict[str, Weights] = {
    "balanced": BALANCED,
    "aggressive": AGGRESSIVE,
    "defensive": DEFENSIVE,
}