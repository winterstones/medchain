# Consensus Proof of Work (PoW) & Réseau P2P

## Motivation
Initialement, MedChain était envisagé pour utiliser un consensus de type **Proof of Authority (PoA)** afin de garantir des transactions rapides entre entités certifiées (médecins, pharmaciens). Cependant, pour des raisons de démonstration technique avancée et de sécurité décentralisée "trustless", l'architecture a été basculée sur un véritable **Proof of Work (PoW)**.

## Architecture Multi-Nœuds (P2P)
Le projet MedChain est passé d'un monolythe backend à un réseau P2P comprenant plusieurs instances de `blockchain-engine` :
- `blockchain-node-1`
- `blockchain-node-2`
- `blockchain-node-3`

Ces nœuds communiquent via des WebSockets asynchrones (`/ws/p2p`) pour maintenir une mempool synchronisée et valider les blocs extraits par les mineurs.

## Rôles du Moteur Blockchain
Chaque `blockchain-engine` exécute simultanément :
1. **L'API Rest** : Expose les états, la mempool et les routes de spend.
2. **RabbitMQ Consumer** : Écoute les événements `prescription.scanned.success` pour initier la création d'UTXOs.
3. **Le Mineur (PoW)** : Tourne en tâche de fond (`asyncio`) et tente de trouver un hash avec une difficulté définie (`difficulty=3`, soit 3 zéros au début du hash) pour valider les transactions en attente dans la Mempool.
4. **Le Nœud P2P** : Diffuse (`broadcast`) les nouvelles transactions et les nouveaux blocs trouvés aux autres nœuds du réseau local.

## Avantages du Proof of Work dans cette Démo
- Mise en évidence de l'immuabilité mathématique.
- Visibilité du "temps de minage" dans l'UI du médecin (simulation du temps de confirmation d'un bloc).
- Résilience : si un nœud tombe, les autres continuent de miner et de valider les transactions.
