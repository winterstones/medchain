# Décision Architecturale : Use Cases & Ports (Architecture Hexagonale)

Afin de garantir une testabilité maximale et une isolation stricte de la logique métier, MedChain implémente une architecture hexagonale pilotée par des **Use Cases** (Cas d'Usage).

## 1. Rôle des Couches

- **Domaine (`src/domain`)** : Contient les règles métiers pures (ex: `UTXOFactory`, `MerkleTree`). Ne dépend de rien.
- **Ports (`src/application/ports`)** : Définissent des interfaces abstraites (contrats) pour communiquer avec l'extérieur (ex: `UTXORepository`).
- **Application (`src/application/use_cases`)** : Les Use Cases orchestrent le Domaine et les Ports pour raconter "l'histoire" d'une action métier (ex: `MintUTXOsUseCase`).
- **Interfaces (`src/interfaces/api.py` ou `main.py`)** : Ce sont les *Adaptateurs Primaires*. Ils traduisent le protocole HTTP (FastAPI) ou les événements RabbitMQ vers des appels aux Use Cases.

## 2. Le `main.py` n'a pas de logique métier
Dans MedChain, le fichier `main.py` est uniquement un point d'assemblage (Composition Root). Il récupère la requête, injecte les dépendances, appelle le Use Case et renvoie une réponse HTTP. **Aucune règle métier (ex: validation d'un statut) ne doit y figurer.**

## 3. Avantage : Le "Fake Repository" pour les Tests
Grâce aux Ports, nous n'avons pas besoin de faire tourner de véritables bases de données (PostgreSQL, MongoDB) pour tester nos Use Cases.

Nous utilisons des **Fake Repositories** en mémoire lors des tests unitaires (`pytest`). 

**Exemple :**
```python
class FakeUTXORepository(UTXORepository):
    def __init__(self):
        self.saved_utxos = []
    async def save_bulk(self, utxos):
        self.saved_utxos.extend(utxos)
```
Cela permet d'exécuter des milliers de tests fonctionnels en quelques millisecondes, garantissant une boucle de feedback immédiate.