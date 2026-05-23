# Décision Architecturale : Persistance de la Blockchain (SQLite)

## 1. Contexte
Initialement, le composant `blockchain-engine` utilisait un `MockUTXORepository` qui sauvegardait les blocs (UTXOs) générés dans un simple tableau en mémoire (RAM). À chaque redémarrage du conteneur Docker, l'intégralité du registre distribué était perdue, rendant le système inexploitable en production.

## 2. Décision Technique : SQLite asynchrone
Nous avons migré la persistance vers **SQLite** via la librairie asynchrone `aiosqlite`.

**Pourquoi ce choix ?**
- **Souveraineté et Légèreté** : Contrairement à PostgreSQL qui nécessite un lourd processus serveur, SQLite stocke tout dans un unique fichier binaire (`.sqlite`). C'est le standard pour les Nœuds locaux (Full Nodes / Wallets) dans l'écosystème Blockchain (ex: Bitcoin utilise LevelDB, une logique très similaire).
- **Transactions ACID** : Permet de garantir que les 5 boîtes de médicaments d'une même ordonnance sont sauvegardées simultanément grâce à l'utilisation de `executemany` (si une boîte plante, l'ensemble de l'ordonnance est annulée).
- **Asynchrone** : Essentiel pour ne pas bloquer l'Event Loop de FastAPI et RabbitMQ lors de l'écriture sur le disque.

## 3. Mise en place (Infrastructure)
L'interface `UTXORepository` est désormais implémentée par `SQLiteUTXORepository`. 
La base de données est provisionnée dynamiquement lors du hook `lifespan` de FastAPI (avant de se brancher à RabbitMQ).

Un Index (`CREATE INDEX idx_prescription_id`) a été ajouté d'office pour s'assurer que les temps de recherche ne se dégradent pas avec l'accumulation des transactions.

## 4. Ancrage Docker (Volume)
Pour éviter la destruction du registre, le fichier `/data/blockchain.sqlite` est mappé à un Volume Docker permanent (`blockchain_data`). La donnée survit ainsi à l'effacement du conteneur.
