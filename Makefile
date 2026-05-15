.PHONY: up up-d down logs test-blockchain test clean

# 🚀 Démarrer toute l'infrastructure (avec logs dans le terminal)
up:
	docker compose up --build

# 🚀 Démarrer l'infrastructure en arrière-plan (detached mode)
up-d:
	docker compose up --build -d

# 🛑 Arrêter et nettoyer les conteneurs et réseaux
down:
	docker compose down

# 📜 Voir les logs de tous les services en continu
logs:
	docker compose logs -f

# 🧪 Lancer les tests du blockchain-engine (via Docker pour isoler l'environnement)
test-blockchain:
	docker compose run --rm blockchain-engine pytest tests/ -v

# 🧪 Lancer tous les tests (sera complété avec les futurs services)
test: test-blockchain

# 🧹 Nettoyer les caches Python locaux (pour les environnements Unix/WSL)
clean:
	find . -type d -name "__pycache__" -exec rm -rf {} +
	find . -type d -name ".pytest_cache" -exec rm -rf {} +