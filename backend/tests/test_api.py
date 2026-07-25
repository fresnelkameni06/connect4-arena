"""Tests des endpoints."""

import pytest
from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)

#: Budget réduit pour garder la suite rapide.
FAST = 0.15


class TestSysteme:
    def test_health(self) -> None:
        assert client.get("/health").json() == {"status": "ok"}


class TestAgents:
    def test_liste_non_vide(self) -> None:
        agents = client.get("/api/agents").json()
        assert {a["name"] for a in agents} >= {"random", "alphabeta"}

    def test_champs_presents(self) -> None:
        agent = client.get("/api/agents").json()[0]
        assert set(agent) == {"name", "label", "description", "honours_time_limit"}


class TestEtatDePartie:
    def test_plateau_vide(self) -> None:
        data = client.post("/api/state", json={"moves": []}).json()
        assert data["status"] == "in_progress"
        assert data["current_player"] == 1
        assert len(data["grid"]) == 6 and len(data["grid"][0]) == 12

    def test_alternance_des_joueurs(self) -> None:
        data = client.post("/api/state", json={"moves": [3]}).json()
        assert data["current_player"] == 2

    def test_victoire_detectee(self) -> None:
        moves = [0, 7, 1, 8, 2, 9, 3]
        data = client.post("/api/state", json={"moves": moves}).json()
        assert data["status"] == "player_one_wins"
        assert data["winner"] == 1

    def test_coup_illegal_refuse(self) -> None:
        assert client.post("/api/state", json={"moves": [99]}).status_code == 422

    def test_colonne_pleine_refusee(self) -> None:
        response = client.post("/api/state", json={"moves": [0] * 7})
        assert response.status_code == 422


class TestCalculDeCoup:
    @pytest.mark.parametrize("agent", ["random", "alphabeta"])
    def test_coup_legal(self, agent: str) -> None:
        response = client.post(
            "/api/move",
            json={"moves": [3, 4], "agent": agent, "time_limit": FAST},
        )
        assert response.status_code == 200
        assert 0 <= response.json()["column"] < 12

    def test_metriques_retournees(self) -> None:
        data = client.post(
            "/api/move",
            json={"moves": [3, 4], "agent": "alphabeta", "time_limit": FAST},
        ).json()
        assert data["depth"] >= 1
        assert data["elapsed_ms"] >= 0

    def test_gain_immediat_saisi(self) -> None:
        """Vérification bout en bout : l'API doit jouer le coup gagnant."""
        data = client.post(
            "/api/move",
            json={"moves": [0, 7, 1, 8, 2, 9], "agent": "alphabeta", "time_limit": FAST},
        ).json()
        assert data["column"] == 3

    def test_agent_inconnu(self) -> None:
        response = client.post(
            "/api/move", json={"moves": [], "agent": "inexistant"}
        )
        assert response.status_code == 404

    def test_partie_terminee_refusee(self) -> None:
        response = client.post(
            "/api/move",
            json={"moves": [0, 7, 1, 8, 2, 9, 3], "agent": "alphabeta"},
        )
        assert response.status_code == 409

    def test_budget_plafonne(self) -> None:
        """La borne de 5 secondes est appliquée par le schéma lui-même."""
        response = client.post(
            "/api/move", json={"moves": [], "agent": "alphabeta", "time_limit": 60}
        )
        assert response.status_code == 422