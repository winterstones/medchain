# Décision Architecturale : Modèle Asynchrone & RabbitMQ

MedChain utilise une architecture **Event-Driven** (orientée événements) pour découpler la logique d'extraction documentaire de la logique cryptographique.

## 1. Le Pattern Topic Exchange
RabbitMQ est configuré avec un **Topic Exchange**. Contrairement au routage direct, cela permet aux microservices de s'abonner de manière sélective à des événements selon une clé de routage hiérarchique : `{domaine}.{entité}.{action}`.

### Routing Keys utilisées :
- `prescription.scanned.success` : L'ordonnance a été lue et formatée par l'IA.
- `utxo.token.issued` : Le Merkle Tree est créé, l'ordonnance est validée.
- `utxo.token.dispensed` : Un médicament a été délivré (UTXO consommé).
- `utxo.token.revoked` : Annulation d'une ordonnance.

## 2. Les Files d'Attente (Queues)
Chaque service gère sa propre file d'attente (Queue) et s'abonne aux patterns d'événements qui le concernent.

- **`queue.blockchain.minting`** : Consomme `prescription.scanned.*`. Déclenche la création des UTXOs.
- **`queue.verification.audit`** : Consomme `utxo.token.*`. Met à jour la base de données de vérification pour lecture rapide.

## 3. Structure de l'Enveloppe (Payload Pydantic)
Pour assurer l'observabilité, chaque événement respecte un standard commun partagé dans le module `shared/`.

- `event_id` : UUID unique pour assurer l'idempotence (éviter de traiter le message 2 fois).
- `correlation_id` : L'identifiant de la requête HTTP initiale de l'utilisateur.
- `event_type` : Le type d'événement.
- `payload` : Les données cryptographiques (Hashs, Merkle Root, UTXO count).

## 4. Tolérance aux pannes
Si un microservice échoue à traiter un événement (ex: plantage de la base de données), l'événement n'est pas acquitté (NACK). Après un certain nombre d'essais, il est déplacé dans une **Dead Letter Queue (DLQ)** pour audit technique, sans bloquer le flux principal.