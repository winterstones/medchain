# Décision Architecturale : Vue d'Ensemble & Structuration

## 1. Architecture Hexagonale (Ports & Adapters)
Pour garantir la pérennité et la testabilité du code, les microservices backend (notamment `blockchain-engine` et `ai-ocr-service`) suivent une architecture hexagonale stricte.

- **Domain** : Contient les règles métier pures (ex: validation d'un UTXO, création du Merkle Tree). Ne dépend d'aucune librairie externe comme FastAPI ou SQLAlchemy.
- **Application** : Orchestre les cas d'usage (Use Cases) en utilisant les entités du domaine.
- **Infrastructure** : Implémente les interfaces définies par l'application (ex: connexion à la base de données, client RabbitMQ, fournisseurs IA).
- **Interfaces** : Couche d'exposition HTTP/WebSocket (FastAPI).

## 2. Fusion de l'OCR et de l'IA (Document Intelligence)
Initialement prévus comme deux services distincts, l'OCR et l'IA ont été fusionnés dans le `ai-ocr-service`.

**Pourquoi ?**
- Évite le transfert coûteux d'images lourdes sur le réseau interne.
- Le pipeline (Image -> OCR Brut -> LLM -> JSON structuré) est extrêmement cohésif.
- Réduit la complexité de gestion des erreurs asynchrones entre l'extraction et la compréhension du document.

## 3. Privacy by Design (Zero Clear Data)
Le `blockchain-engine` ne stocke jamais de données médicales en clair. 
Dès l'émission d'une ordonnance, les données extraites sont hachées avec `SHA3-512` en y ajoutant un *nonce* cryptographique (pour contrer les attaques par dictionnaire ou Rainbow Tables sur des molécules connues). 
Seul l'empreinte de la molécule et du patient transite dans les événements UTXO.

## 4. Abstraction des Fournisseurs d'IA (Providers)
Le service d'IA utilise un pattern *Strategy/Adapter* :
- Une interface générique de structuration de texte est définie.
- Actuellement, `ollama_provider.py` implémente cette interface pour utiliser des modèles locaux de façon souveraine.
- Permet un basculement instantané vers un autre LLM (ex: Gemini/OpenAI en mode fallback si autorisé, ou un futur modèle multimodal).