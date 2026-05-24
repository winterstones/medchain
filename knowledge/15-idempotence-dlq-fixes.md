# Idempotence & Gestion des Dead Letter Queues (DLQ)

## Problématique de la Duplication
Dans un système distribué, il arrive souvent que le même message soit émis plusieurs fois (ex: un utilisateur qui clique deux fois sur "Uploader", ou un scan redondant côté pharmacie).

## Idempotence Cryptographique
Le microservice `ai-ocr-service` calcule systématiquement le `prescription_id` via un hash SHA-256 déterministe basé sur le nom du patient, le médecin, la date, et les médicaments reconnus.

Lorsque ce résultat est publié sur RabbitMQ vers le `blockchain-engine`, celui-ci exécute le cas d'usage `MintUTXOsUseCase`.
- Il interroge d'abord la base de données (SQLite) pour vérifier si ce `prescription_id` possède déjà des UTXOs.
- Si OUI, le moteur **stoppe la création de transaction**, retourne les UTXOs existants, et *simule* l'événement de réussite (`p2p_node.publish_mint_success(tx)`).
- Cela garantit qu'aucune donnée n'est dupliquée sur la chaîne tout en permettant à l'interface client de réagir instantanément.

## Erreurs de Sérialisation & RabbitMQ
Un cas intéressant a été rencontré où l'objet `datetime` de l'UTXO causait une erreur de sérialisation JSON (`TypeError: Object of type datetime is not JSON serializable`) avant l'envoi au mempool.
En conséquence, la transaction crashait, et RabbitMQ interceptait l'erreur non gérée (via le NACK). 

Plutôt que de perdre le message, l'infrastructure RabbitMQ est configurée avec le pattern **Dead Letter Queue (DLQ)**. Les messages échoués sont routés vers `medchain.dlx.exchange` et conservés en sécurité pour analyse, sans bloquer la file principale. Une fois le code corrigé (`u.model_dump(mode="json")`), les futurs messages passent sans problème.
