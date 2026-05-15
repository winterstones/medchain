# Décision Architecturale : Injection de Dépendances & Sécurité (FastAPI)

Ce document détaille les pratiques mises en place dans les *Driving Adapters* (les fichiers `main.py` de l'API Gateway et des microservices).

## 1. Injection de Dépendances (RabbitMQ)
Pour éviter d'utiliser des variables globales et garder un code testable, la connexion RabbitMQ (`aio-pika`) est gérée par l'état global de l'application FastAPI lors du `Lifespan` (démarrage/arrêt).

Dans les routes, le canal de communication est récupéré via l'injection de dépendances de FastAPI :
`channel: aio_pika.abc.AbstractChannel = Depends(get_amqp_channel)`

**Avantage pour les Tests :**
Grâce à `app.dependency_overrides`, nous pouvons remplacer ce canal par un `AsyncMock` lors des tests, évitant ainsi d'avoir besoin d'un vrai broker RabbitMQ pour valider le comportement de nos routes HTTP.

## 2. Sécurité : CORS & Traçabilité
- **CORS (Cross-Origin Resource Sharing)** : Le backend tourne sur un port différent du frontend (8000 vs 3000). Le middleware `CORSMiddleware` est configuré via les paramètres stricts de `pydantic-settings` pour autoriser le frontend.
- **Traçabilité** : Le header `X-Correlation-ID` est explicitement exposé (`expose_headers`) afin que le client Javascript (React) puisse le lire et l'utiliser pour interroger le statut de sa requête via les WebSockets.

## 3. Observabilité et Orchestration : Healthchecks
Chaque microservice expose un endpoint `/health` retournant un simple statut HTTP 200.

```python
@app.get("/health")
async def health_check(): ...
```

Ce standard permet à Docker Compose (via sa directive `healthcheck`) de vérifier que l'Event Loop de FastAPI est réactive avant de lancer les services qui en dépendent.