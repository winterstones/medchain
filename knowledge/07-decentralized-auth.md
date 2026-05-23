# Décision Architecturale : Authentification Décentralisée (Wallet-Based)

## 1. Contexte : L'Ordonnance comme Base de Données
Dans l'écosystème MedChain, la philosophie principale est la **décentralisation maximale**. "La base de données est l'ordonnance physique". 
Cela signifie qu'il ne doit y avoir aucun serveur d'identité centralisé (Identity Provider), aucune table `users` avec des mots de passe, et aucun point de contrôle central (Single Point of Failure) pour l'identité des médecins, pharmaciens ou patients.

## 2. Décision : Self-Signed JWT (DPoP / Wallet Auth)
Pour sécuriser l'API Gateway tout en respectant ce paradigme, nous avons implémenté une authentification basée sur la cryptographie asymétrique (similaire à "Sign-In with Ethereum").

### Le Flux (Workflow) :
1. **Le Client (Portefeuille / Application)** possède une paire de clés cryptographiques (Clé Privée / Clé Publique) générée localement. L'algorithme privilégié est ECDSA (ex: courbe P-256 / ES256) pour sa légèreté.
2. Pour s'authentifier auprès de l'API Gateway, le client génère un token JWT.
3. Le payload du JWT contient :
   - `sub` : L'identifiant public (ex: hash de la clé publique, adresse du wallet).
   - `pub_key` : La clé publique exacte au format PEM.
   - `exp` : Une date d'expiration très courte (ex: 5 minutes) pour éviter le replay.
4. Le client **signe** ce JWT avec sa propre **Clé Privée**.
5. **L'API Gateway** reçoit le token dans le header `Authorization: Bearer <token>`.
6. L'API extrait la `pub_key` des claims (sans vérification initiale), puis utilise cette clé publique pour **vérifier mathématiquement la signature** du token.
7. Si la signature est valide, l'API a la preuve absolue que l'émetteur possède la clé privée. L'utilisateur est identifié par sa clé publique.

## 3. Avantages
- **Zero Centralization** : Aucun serveur d'identité ne peut être hacké ou mis hors ligne.
- **Privacy** : L'API ne connaît que la clé publique de l'utilisateur. Aucune donnée personnelle n'est requise pour établir une session sécurisée.
- **Stateless** : L'API Gateway n'a pas besoin d'interroger une base de données pour vérifier un token. L'authentification est purement CPU-bound (calcul cryptographique), ce qui est extrêmement rapide et scalable.

## 4. Implémentation
- La logique de vérification est centralisée dans `medchain_shared.crypto.jwt.verify_decentralized_jwt`.
- Elle est injectée dans les routes FastAPI via la dépendance `Depends(get_current_user_pubkey)`.
