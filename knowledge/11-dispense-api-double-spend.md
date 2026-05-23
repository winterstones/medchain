# Décision Architecturale : L'API de Délivrance et l'Anti-Double Dépense

## 1. Contexte
Dans la logique du réseau Medchain, le "Mint" (création) d'un UTXO se fait lorsqu'une ordonnance est numérisée avec succès. Cependant, une blockchain n'a de valeur que si les jetons peuvent être dépensés ("Spent") pour empêcher la fraude, spécifiquement le problème de la Double Dépense (un patient utilisant la même ordonnance dans plusieurs pharmacies).

## 2. Le Flux Cryptographique (Zero Clear Data)
La base de données SQLite ne stocke que le `prescription_id`, un `nonce` (sel cryptographique) et le `molecule_hash`.
Pour délivrer une boîte de "Doliprane", le processus est le suivant :
1. Le nœud de la pharmacie récupère tous les UTXOs via `GET /api/v1/utxos/{prescription_id}`.
2. Le Front-End (ou l'API Gateway) de la pharmacie hache le mot "Doliprane" avec le `nonce` fourni pour retrouver le `molecule_hash` correspondant.
3. Une fois l'UTXO identifié, la pharmacie envoie une requête `POST /api/v1/utxos/spend` avec la liste des `utxo_ids` à brûler.

*Cette séparation stricte garantit que le moteur de la blockchain ne manipule jamais de noms de médicaments en clair.*

## 3. L'Anti-Double Dépense (Double-Spend Protection)
L'interface de la base de données ne permet pas d'écraser aveuglément les lignes.
Le cas d'usage `SpendUTXOsUseCase` agit comme un verrou pessimiste :
- Il charge la liste complète des UTXOs que la pharmacie tente de dépenser.
- Il vérifie mathématiquement que la propriété `is_spent` est strictement égale à `False` pour chacun d'entre eux.
- Si un seul des UTXOs a déjà été dépensé, le cas d'usage annule toute la transaction et lève une `DoubleSpendError`, protégeant le réseau contre la fraude.
