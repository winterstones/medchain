# MedChain

**Prototype avancé d'authentification d'ordonnances médicales et de lutte contre la fraude pharmaceutique.**

MedChain repose sur le paradigme **Privacy by Design / Zero Clear Data** couplé au **modèle UTXO** (Unspent Transaction Output) et aux **Arbres de Merkle** (Merkle Trees) pour assurer la traçabilité sans compromettre le secret médical.

## 🚀 Architecture Globale

Le projet est conçu avec une approche DevSecOps, Event-Driven (via RabbitMQ) et microservices :

- **Frontend** : UI industrielle "Control Room" (React, Vite, Zustand, TailwindCSS).
- **API Gateway** : Point d'entrée, gère le pont Synchrone/Asynchrone (REST + WebSockets).
- **AI & OCR Service** : Pipeline d'extraction local (Zero Cloud) unifiant OCR (Tesseract/EasyOCR) et LLM (Ollama / Qwen2.5).
- **Blockchain Engine** : Moteur cryptographique gérant les UTXOs, la génération des Arbres de Merkle et les signatures (SHA3-512).
- **Verification Service** : Service d'audit rapide permettant la vérification des preuves de Merkle.
- **RabbitMQ** : Broker de messages pour l'orchestration asynchrone des événements métier.

## 📚 Knowledge Base

Les décisions architecturales majeures sont documentées dans le dossier `/knowledge` :
- `01-architecture-overview.md` : Choix structurels (Hexagonale, Fusion AI/OCR).
- `02-event-driven-rabbitmq.md` : Routage des événements et modèle asynchrone.
- `03-sync-async-bridge.md` : Gestion de l'expérience utilisateur temps réel avec les WebSockets.
- `04-hexagonal-use-cases.md` : Orchestration métier, Ports et Tests via Fake Repositories.
- `05-api-gateway-di.md` : Injection de dépendances, tests asynchrones, CORS et Healthchecks.
- `16-determinism-ocr-short-id-idempotence.md` : Déterminisme de l'IA (Short ID), idempotence stricte, et salage cryptographique anti-rainbow table.

## 🛠️ Stack Technique

- **Backend** : Python 3.12, FastAPI, Pydantic v2
- **IA/OCR** : Ollama (LLM Local), Tesseract, Rapidfuzz
- **Frontend** : Node.js, React 18, Zustand
- **DevOps** : Docker, Docker Compose, Nginx

## 🏁 Démarrage Rapide (Local)

Le projet utilise une stack Docker multi-conteneurs isolée.

1. Copiez le fichier d'environnement :
   ```bash
   cp .env.example .env
   ```

2. Lancez l'infrastructure complète :
   ```bash
   docker compose up --build
   ```

3. Accédez aux services :
   - **Frontend UI** : http://localhost:3000
   - **RabbitMQ Management** : http://localhost:15672 (medchain_admin / secretpassword)

*(Note : L'image Ollama est téléchargée automatiquement, mais le modèle IA spécifique doit être pullé selon les instructions du conteneur).*

---
*MedChain - Secured by Post-Quantum ready architecture.*