# React Frontend & WebSockets Temps Réel

## Motivation
L'expérience utilisateur initiale s'appuyait sur un "polling" agressif (le client interrogeait le serveur toutes les secondes pour connaître l'état du traitement IA puis de la blockchain). Cette méthode surchargeait inutilement l'API Gateway et augmentait la latence perçue.

## Architecture Réactive
Le système a été repensé avec une architecture événementielle "Push" grâce aux **WebSockets** et à RabbitMQ.

1. **API Gateway (Routeur WebSocket)** : 
   L'API Gateway expose une route `/ws/status/{correlation_id}`. Le frontend React s'y abonne au moment de l'envoi de l'ordonnance.
   
2. **Propagation RabbitMQ -> WebSockets** : 
   L'API Gateway possède une file RabbitMQ exclusive (`queue.gateway.websocket_events`) qui écoute TOUS les événements métier du système en utilisant la routing key wildcard (`prescription.scanned.*`, `utxo.token.*`).
   
3. **Hook Custom React (`useWebSocket`)** :
   Le frontend gère l'état via un hook personnalisé qui maintient la connexion WebSocket ouverte, intercepte les messages, et met à jour dynamiquement l'interface ("Analyse en cours", "Minage en cours", "Succès").

## Résolution des Coupures de Connexion
Durant le développement, le hook React original coupait la connexion à chaque re-render (à cause du tableau de dépendances de `useEffect`). Le hook a été isolé, stabilisé, et la reconnexion automatique a été gérée pour garantir qu'aucun événement n'est perdu entre le frontend et l'API Gateway.

## Portail Pharmacie (Scan Rapide)
Le portail de délivrance pharmacie bénéficie également de cette logique. Lorsqu'une ordonnance physique est scannée au comptoir, l'IA l'analyse pour dériver son ID cryptographique, et la blockchain vérifie l'idempotence pour afficher instantanément les boîtes "Disponibles" à distribuer.
