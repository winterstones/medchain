import pytest
from fastapi import FastAPI, Depends
from fastapi.testclient import TestClient
from unittest.mock import AsyncMock

# ---------------------------------------------------------
# 1. SIMULATION DU CODE DE L'ÉTAPE 6 (API Gateway)
# ---------------------------------------------------------
async def get_amqp_channel():
    """Fonction factice représentant notre future dépendance."""
    raise NotImplementedError("Ceci ne doit jamais être appelé pendant les tests !")

app = FastAPI()

@app.post("/test-publish")
async def publish_endpoint(channel = Depends(get_amqp_channel)):
    # Simulation d'une publication dans RabbitMQ
    await channel.default_exchange.publish("dummy_message", routing_key="test.key")
    return {"status": "published"}

# ---------------------------------------------------------
# 2. LE TEST UNITAIRE
# ---------------------------------------------------------
def test_publish_endpoint_mocks_rabbitmq():
    """
    Vérifie que l'endpoint publie bien un message sans avoir besoin 
    d'un vrai serveur RabbitMQ en arrière-plan.
    """
    # A. Création des Mocks Asynchrones
    mock_channel = AsyncMock()
    mock_exchange = AsyncMock()
    mock_channel.default_exchange = mock_exchange

    # B. Création de la fausse dépendance qui retourne notre Mock
    async def override_get_amqp_channel():
        return mock_channel

    # C. Surcharge Magique de FastAPI !
    app.dependency_overrides[get_amqp_channel] = override_get_amqp_channel

    # D. Exécution de la requête avec le client de test
    client = TestClient(app)
    response = client.post("/test-publish")

    # E. Assertions
    assert response.status_code == 200
    # Vérification cruciale : s'assure que RabbitMQ aurait bien reçu le message !
    mock_exchange.publish.assert_called_once_with("dummy_message", routing_key="test.key")

    # F. Nettoyage pour les autres tests
    app.dependency_overrides.clear()