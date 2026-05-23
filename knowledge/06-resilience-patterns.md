# Décision Architecturale : Résilience et Tolérance aux Pannes

## 1. Contexte : Les points de défaillance externes
MedChain s'appuie sur des microservices et des intégrations externes (comme Ollama pour l'IA locale). Ces services peuvent tomber en panne, ralentir considérablement ou ne pas répondre. 
Si une file d'attente RabbitMQ s'accumule pendant qu'un worker attend un timeout de 2 minutes sur une IA en panne, c'est l'ensemble du système (Thread Starvation) qui s'effondre.

## 2. Implémentation : Pattern Circuit Breaker (Disjoncteur)
Pour protéger le système, nous avons implémenté le pattern **Circuit Breaker** (ex: dans `ResilientDocumentAnalyzer` de `ai-ocr-service`).

### Fonctionnement :
1. **État Fermé (Normal)** : Les requêtes passent normalement vers l'analyseur primaire (Ollama).
2. **Seuil de Tolérance (Max Failures)** : Si l'analyseur échoue consécutivement (ex: 3 fois), le système détecte une panne critique.
3. **État Ouvert (Fast Fail)** : Le circuit "disjoncte" pour une durée déterminée (ex: 5 minutes). Pendant ce temps, toutes les requêtes sont **immédiatement** redirigées vers le Fallback (ex: Tesseract), sans attendre un timeout. Cela préserve les performances de RabbitMQ et des workers.
4. **Auto-Guérison (Self-Healing)** : Une fois le délai passé, le système laisse passer une requête d'essai vers l'IA primaire. En cas de succès, le compteur est remis à zéro et le circuit se referme.

## 3. Décorateur de Stratégie
La résilience est implémentée via un design pattern "Décorateur". Le `ResilientDocumentAnalyzer` englobe l'analyseur primaire et l'analyseur secondaire (Fallback). Il n'altère pas la logique métier de l'OCR, il se contente d'orchestrer la tolérance aux pannes selon le contrat `DocumentAnalyzerPort`.
