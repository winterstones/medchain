# Décision Architecturale : Pont Synchrone / Asynchrone (API Gateway & WebSockets)

Dans MedChain, le backend traite les tâches de manière asynchrone (OCR, génération LLM locale, calculs de Merkle Trees) pour garantir la scalabilité. Cependant, l'utilisateur final attend une réponse rapide et un suivi en temps réel sur l'interface "Control Room".

Nous avons résolu ce problème de temporalité grâce au pattern **Synchrone/Asynchrone Bridge**, piloté par l'API Gateway.

## 1. Dépôt de l'Ordonnance (REST Synchrone)
1. L'utilisateur envoie l'image via un appel classique `POST /api/v1/prescriptions/upload`.
2. L'API Gateway effectue des contrôles de sécurité (Anti-virus, MIME, taille).
3. L'API Gateway génère un identifiant unique de transaction : le **`correlation_id`**.
4. Elle pousse le message avec l'image sur RabbitMQ et répond *instantanément* avec un code `202 Accepted` et le `correlation_id`. La requête HTTP est close.

## 2. Le Suivi Temps Réel (WebSockets Asynchrone)
1. Le frontend ouvre immédiatement une connexion WebSocket : `ws://api-gateway/ws/status/{correlation_id}`.
2. L'API Gateway s'abonne (en interne) à tous les événements de RabbitMQ.
3. Lorsque l'API Gateway capte des événements RabbitMQ contenant ce `correlation_id` (ex: `prescription.scanned.success` du service IA, ou `utxo.token.issued` du moteur blockchain), elle les relaie en temps réel sur la socket ouverte.

## 3. Avantages de ce Design
- **Feedback UI ("HUD")** : L'interface utilisateur ne reste pas bloquée sur un "spinner". Elle s'illumine à chaque étape de validation (Validation IA ✓, Génération Merkle Tree ✓, Émission UTXO ✓).
- **Non-blocage** : Les requêtes HTTP ne tombent jamais en timeout, même si le LLM local prend 30 secondes pour analyser l'ordonnance.
- **Résilience réseau** : Si le frontend se déconnecte, le backend poursuit le traitement. L'utilisateur peut récupérer l'état final plus tard.