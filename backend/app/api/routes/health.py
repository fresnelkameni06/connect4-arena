"""Point de contrôle de disponibilité.

Cet endpoint sert au réveil du serveur : les hébergements gratuits
mettent le conteneur en veille après inactivité, et le client l'appelle
dès l'ouverture de la page pour absorber le délai de redémarrage.
"""

from fastapi import APIRouter

router = APIRouter(tags=["système"])


@router.get("/health")
def health() -> dict[str, str]:
    """Confirme que l'API répond."""
    return {"status": "ok"}