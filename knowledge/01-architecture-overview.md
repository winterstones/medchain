# Décision Architecturale : Vue d'Ensemble & Structuration

## 1. Architecture Hexagonale (Ports & Adapters)
Pour garantir la pérennité et la testabilité du code, les microservices backend (notamment `blockchain-engine`, `ai-ocr-service` et `verification-service`) suivent une architecture hexagonale stricte dans leur organisation de dossiers.

- **Domain** (`src/domain/`) : Contient les règles métier pures. Ne dépend d'aucune librairie externe.
- **Application & Ports** (`src/application/`) : Orchestre les cas d'usage et définit les contrats (interfaces/ports) attendus par le domaine.
- **Infrastructure** (`src/infrastructure/`) : Implémente les interfaces de l'application (ex: connexion BD, client RabbitMQ, fournisseurs IA comme Ollama/Tesseract).
- **Interfaces** (`src/interfaces/`) : Couche d'exposition HTTP/WebSocket (ex: FastAPI) qui consomme l'infrastructure et l'application. Cette structure est strictement respectée pour éviter les dépendances circulaires et l'Import Hell.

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

## 4. Smart Routing (OCR-First)
Pour optimiser les performances, l'analyse documentaire utilise un routeur intelligent :
- **Primary (Tesseract + OpenCV)** : L'image est d'abord traitée par un OCR classique. Si c'est une ordonnance typée à l'ordinateur, l'extraction est quasi-instantanée.
- **Fallback (Ollama LLaVA)** : Si l'OCR échoue à extraire du sens (texte très court ou aucun médicament détecté dans le dictionnaire médical), l'image est envoyée à l'IA multimodale de vision, qui est experte pour déchiffrer les écritures manuscrites cursives des médecins.
- **Guardrails** : Dans tous les cas, le résultat final passe par RapidFuzz pour corriger les erreurs de syntaxe de l'IA ou de l'OCR en les comparant à une liste de médicaments connus.