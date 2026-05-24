# Déterminisme, Idempotence Avancée et Salage Cryptographique

Ce document détaille les décisions architecturales prises pour résoudre les problèmes liés aux hallucinations de l'IA (OCR), aux risques de création d'UTXOs redondants (Idempotence) et à la vulnérabilité des hashs simples face aux attaques de type Rainbow Table.

## 1. Déterminisme et Suppression des Hallucinations OCR Côté Pharmacie

### Le Problème Initial
Historiquement, la pharmacie devait re-scanner l'ordonnance papier via l'OCR pour tenter de reconstituer l'identifiant cryptographique (`prescription_id`) initialement généré par le médecin. L'IA étant non-déterministe, le LLM commettait parfois de légères erreurs sur un caractère (ex: un L majuscule lu comme un I). Cela rendait le hash totalement différent de celui du médecin, empêchant la pharmacie de retrouver l'UTXO sur la blockchain.

### La Solution Architecturale : Le "Short ID"
Nous avons retiré la dépendance à l'IA lors de la phase de délivrance à la pharmacie :
1. **Extraction Côté Médecin :** Le service `ai-ocr-service` extrait les données une seule fois. Il génère le hash profond (SHA-256 complet de l'extraction) **et** un identifiant court déterministe, le **Short ID** (ex: `MC-A7F3B2`), généré par une empreinte CRC32 du hash complet.
2. **Annotation Manuelle :** Le frontend (`DoctorPortal`) affiche explicitement ce *Short ID* à l'écran, demandant au médecin de l'inscrire au stylo sur l'ordonnance physique.
3. **Récupération Côté Pharmacie :** Le pharmacien n'a plus qu'à taper ce code (via le `PharmacyPortal`), supprimant 100% de la friction et du non-déterminisme lié au réseau de neurones. L'API retourne directement les UTXOs via une simple requête au noeud P2P.

## 2. Idempotence Forte via le Content Hash

### Le Risque d'Idempotence Faible
Si un médecin glissait par erreur la même image deux fois d'affilée, le frontend renvoyait la même image au backend. L'IA la processait et regénérait le même `Short ID` et le même payload. 
Avant cette évolution, l'idempotence s'appuyait uniquement sur le `prescription_id` (Short ID). Si le backend retournait immédiatement un "Déjà vu" au frontend, cela créait une boucle infinie d'attente (le websocket attendait la confirmation d'un minage qui n'arriverait jamais).

### La Solution
- **Canonicalisation :** Avant de requêter le `MintUTXOsUseCase`, on calcule un `content_hash` déterministe des données brutes extraites de l'ordonnance.
- **Vérification d'Idempotence :** Le `SQLiteUTXORepository` vérifie désormais l'existence d'UTXOs via ce `content_hash`.
- **Réponse Directe (Fast-Fail) :** Si les UTXOs existent déjà, le `blockchain-engine` n'envoie pas la transaction au mempool (évitant un minage inutile) mais **publie instantanément le succès au nœud P2P (WebSocket)**. Le frontend affiche ainsi immédiatement le résultat précédent, sans délai infini.

## 3. Salage des Molécules (Zero Clear Data)

### Vulnérabilité de Sécurité
Dans le modèle `UTXOModel`, la molécule (ex: "Paracetamol") n'était jamais stockée en clair. Nous stockions `SHA3_512("Paracetamol")`.
Or, il n'existe qu'environ 15 000 molécules homologuées. Un attaquant obtenant accès au registre public de la blockchain pouvait pré-calculer les 15 000 hashs possibles (Rainbow Table) en quelques millisecondes, révélant ainsi les traitements médicaux de la population.

### Salage avec Nonce
Dans l'`UTXOFactory`, chaque boîte de médicament se voit attribuer un sel cryptographique aléatoire : le `nonce`.
Le `molecule_hash` est désormais généré comme suit :
`molecule_hash = SHA3_512(f"{molecule_name}{nonce}")`

Ainsi, deux boîtes de "Paracetamol" auront des empreintes `molecule_hash` drastiquement différentes, même si elles sont issues de la même ordonnance. La protection des données de santé (Privacy by Design) est désormais garantie mathématiquement.

## 4. Test Driven Development (TDD)
L'architecture métier critique (le moteur de blockchain) est désormais couverte par des tests automatisés robustes (`pytest` et `pytest-asyncio`) :
- `test_merkle.py` : Validation de l'Arbre de Merkle (arbres pairs/impairs, reproductibilité, falsification).
- `test_utxo_factory.py` : Validation de la création des boîtes (quantité) et du *salage unique* (vérifie que deux boîtes identiques n'ont pas le même hash).
- `test_double_spend.py` : Validation du service de dépense d'UTXOs, et gestion des erreurs (`DoubleSpendError` et `UTXONotFoundError`).

Ce filet de sécurité technique empêche toute régression future sur le protocole de consensus.
